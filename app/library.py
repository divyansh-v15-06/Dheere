"""A student's own book. Nothing is prepared before it is needed:

  upload   -> find the chapters (bookmarks, then the contents page, else the whole file)
  chapter  -> read only its pages, set the exercises apart, cut the lesson into sections
  section  -> write the five levels for about 14 lines

Every book lives in its own folder, .library/<secret id>/, with its own cache, and is deleted after KEEP_DAYS.
"""
import base64, hashlib, io, json, logging, re, secrets, shutil, threading, time, zipfile
from collections import Counter
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path

from . import checks, dress, pipeline, prompts, sarvam, shared, space, store

ROOT = space.DATA / ".library"
KEEP_DAYS = 7
MAX_PAGES, MAX_CHAPTER, MAX_FILES, MAX_BYTES = 800, 45, 40, space.MAX_UPLOAD
_pool, _jobs, _lock = ThreadPoolExecutor(6), {}, threading.RLock()
_seen = {}  # when each page was last asked for by the reader that has it open
_reading, _written = {}, {}  # one lock for each page; how many lines of a part are written
_same = {}  # a page of an official book -> its place in the warehouse, so two students who open it wait for one writing
FRONT = re.compile(r"^(?:cover|title page|contents|table of contents|index|preface|foreword|copyright|acknowledge?ments?|answers?.*|appendi.*|bibliography|"
                   r"glossary|विषय[- ]?सूची|आमुख|प्राक्कथन|प्रस्तावना|आवरण|आभार|उत्तर.*|उत्तरमाला|परिशिष्ट.*|अनुक्रमणिका|भारत का संविधान)$", re.I)


class Problem(Exception):
    """A message the student can act on."""


# ---------- files and jobs ----------
def write(path: Path, data) -> None:
    tmp = path.with_name(f"{path.name}.{secrets.token_hex(4)}")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)  # a reader never sees half a file


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def folder(id: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{32}", id) or not (ROOT / id / "book.json").exists():
        raise KeyError(id)
    return ROOT / id


def same(key: tuple) -> tuple:
    return _same.get(key, key)


def start(key: tuple, fn, *args) -> None:
    """Run in the background. Asking twice for the same thing does it once, also when two students ask from their own copies."""
    if len(key) == 3 and (mark := read(ROOT / key[0] / key[1] / "chapter.json").get("same")):
        _same[key] = (mark, key[2])

    def job():
        if len(key) == 3:  # one page: it goes first only while somebody is looking at it
            sarvam.join(None, lambda: time.monotonic() - _seen.get(same(key), -99) > 8)
        try:
            fn(*args)
        except Problem:
            raise
        except Exception:
            logging.exception("%s failed", key[1:])
            raise
        finally:
            sarvam.join(None)
    with _lock:
        if key in _jobs and not _jobs[key].done():
            return
        first = _jobs.get(same(key))
        if first and not first.done():  # another student's copy is being written: take it when it is ready
            mine = _jobs[key] = Future()

            def finish(f):
                mine.set_exception(e) if (e := f.exception()) else mine.set_result(None)
            first.add_done_callback(lambda _: _pool.submit(job).add_done_callback(finish))
            return
        _jobs[key] = _jobs[same(key)] = _pool.submit(job)


def state(key: tuple, made: Path) -> dict:
    if made.exists():
        return {"state": "ready"}
    job = _jobs.get(key)
    if not job:
        return {"state": "none"}
    if not job.done():
        return {"state": "making"}
    e = job.exception()
    if e is None:
        return {"state": "none"}
    return {"state": "failed", "message": str(e) if isinstance(e, Problem) else "यह अभी नहीं बन पाया। थोड़ी देर में फिर कोशिश करो।"}


def sweep() -> None:
    """Old books go. Only folders this file named are touched."""
    for f in ROOT.glob("*/book.json"):
        if re.fullmatch(r"[0-9a-f]{32}", f.parent.name) and time.time() - read(f)["made"] > KEEP_DAYS * 86400:
            shutil.rmtree(f.parent, ignore_errors=True)


# ---------- a new book ----------
def photos_to_pdf(photos: list[bytes]) -> bytes:
    """Each JPEG becomes one page, so photos and PDFs take the same road."""
    objs, kids = [], []
    for jpg in photos:
        i, size = 2, None
        while jpg[:2] == b"\xff\xd8" and i + 9 < len(jpg) and jpg[i] == 0xFF:
            if jpg[i + 1] in (0xC0, 0xC1, 0xC2):
                size = int.from_bytes(jpg[i + 7:i + 9]), int.from_bytes(jpg[i + 5:i + 7]), jpg[i + 9]
                break
            i += 2 + int.from_bytes(jpg[i + 2:i + 4])
        if not size or not size[0] or not size[1]:
            raise Problem("एक photo खुली नहीं। उसे फिर से खींचकर डालो।")
        w, h, n = size
        pw, ph, at = 595, round(595 * h / w), 3 + len(objs)
        draw = f"q {pw} 0 0 {ph} 0 0 cm /I Do Q".encode()
        kids.append(f"{at} 0 R")
        objs += [f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 {pw} {ph}]/Resources<</XObject<</I {at + 1} 0 R>>>>/Contents {at + 2} 0 R>>".encode(),
                 f"<</Type/XObject/Subtype/Image/Width {w}/Height {h}/ColorSpace/Device{'Gray' if n == 1 else 'RGB'}/BitsPerComponent 8"
                 f"/Filter/DCTDecode/Length {len(jpg)}>>stream\n".encode() + jpg + b"\nendstream",
                 f"<</Length {len(draw)}>>stream\n".encode() + draw + b"\nendstream"]
    objs = [b"<</Type/Catalog/Pages 2 0 R>>", f"<</Type/Pages/Count {len(kids)}/Kids[{' '.join(kids)}]>>".encode(), *objs]
    out, places = io.BytesIO(b"%PDF-1.4\n"), []
    out.seek(0, 2)
    for n, o in enumerate(objs, 1):
        places.append(out.tell())
        out.write(f"{n} 0 obj".encode() + o + b"endobj\n")
    xref = out.tell()
    out.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{p:010} 00000 n \n".encode() for p in places)
              + f"trailer<</Size {len(objs) + 1}/Root 1 0 R>>\nstartxref\n{xref}\n%%EOF".encode())
    return out.getvalue()


def unzip(data: bytes) -> list[tuple[str, bytes]]:
    """The PDFs in a zip, such as NCERT's "download complete book". Only their contents are used, never their paths."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            found = [i for i in z.infolist() if i.filename.lower().endswith(".pdf") and not Path(i.filename).name.startswith(".")]
            if len(found) > MAX_FILES or sum(i.file_size for i in found) > MAX_BYTES:
                raise Problem(f"Zip में {MAX_FILES} से कम PDF और कुल {MAX_BYTES // 1_000_000} MB तक रखो।")
            return [(Path(i.filename).name, z.read(i)) for i in found]
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError):
        raise Problem("यह zip खुली नहीं। उसे खोलकर अंदर की PDF डालो।")


def role(name: str) -> str:
    """NCERT names its files like jesc101 (chapter 1), jesc1ps (the first pages) and jesc1an (answers)."""
    stem = name.rsplit(".", 1)[0].lower()
    if re.fullmatch(r"[a-z]{4}\d(?:ps|cc|fm)", stem) or re.search(r"prelim|contents|front[ -]?page", stem):
        return "front"
    return "back" if re.fullmatch(r"[a-z]{4}\d(?:an|a\d|gl|in|bm)", stem) or re.search(r"answer|appendi|glossary|uttarmala|parishisht|poorak|supplementary|उत्तर|परिशिष्ट", stem) else "chapter"


def add(files: list[tuple[str, bytes]], title: str, lang: str, names: list[str] | None = None) -> str:
    """One PDF, or one book that comes as many PDFs. They are kept apart, so reading a chapter never loads the whole book.
    names: the chapters are already known, one for each file, so nothing has to look for them."""
    from pypdf import PdfReader
    sweep()
    if not space.fits(ROOT, sum(len(f[1]) for f in files), .75):
        raise Problem("अभी shelf पूरी भरी है। कल फिर कोशिश करो, या कोई sample chapter पढ़ो।")
    called = dict(zip((f[0] for f in files), names or []))
    order = {"front": 0, "chapter": 1, "back": 2}
    natural = lambda name: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", name.lower())]
    files = sorted(files, key=lambda f: (order[role(f[0])], natural(f[0]))) if len(files) > 1 else files
    parts, at = [], 0
    for name, pdf in files:
        if b"%PDF-" not in pdf[:1024]:
            raise Problem("यह PDF नहीं है। PDF या पन्नों की photo डालो।")
        try:
            book = PdfReader(io.BytesIO(pdf))
            if book.is_encrypted and not book.decrypt(""):
                raise Problem("इस PDF पर password है। बिना password वाली PDF डालो।")
            pages = len(book.pages)
        except Problem:
            raise
        except Exception:
            raise Problem(f"{name[:60]} खुली नहीं। शायद file अधूरी है या locked है।")
        if pages:
            parts.append({"file": f"{len(parts)}.pdf", "from": at + 1, "to": at + pages, "role": role(name) if len(files) > 1 else "chapter", "data": pdf, "name": called.get(name, "")})
            at += pages
    if not 0 < at <= MAX_PAGES:
        raise Problem(f"{MAX_PAGES} पन्नों तक की किताब डालो।")
    id = secrets.token_hex(16)
    (ROOT / id).mkdir(parents=True)
    for p in parts:
        (ROOT / id / p["file"]).write_bytes(p.pop("data"))
    known = [{"title": p["name"], "from": p["from"], "to": p["to"]} for p in parts if p["role"] == "chapter"] if names else None
    write(ROOT / id / "book.json", {"id": id, "title": title, "lang": lang, "pages": at, "files": parts, "made": time.time(), "chapters": known} | ({"how": "files", "sure": True} if known else {}))
    if not known:
        start((id, "look"), look, id)
    return id


def look(id: str) -> None:
    from pypdf import PdfReader
    here = folder(id)
    sarvam.use(here / "cache")
    try:
        book = read(here / "book.json")
        many = [p for p in book["files"] if p["role"] == "chapter"]
        if len(many) > 1:
            found, how, sure = from_files(here, book, many), "files", True
        elif len(book["files"]) == 1 and shared.mark(hashlib.sha256((here / book["files"][0]["file"]).read_bytes()).hexdigest(), book["lang"]):
            found, how, sure = [], "", True  # an official file is one chapter, so there is nothing to search
        else:
            pdf = PdfReader(here / (many or book["files"])[0]["file"])
            if pdf.is_encrypted:
                pdf.decrypt("")
            found, how, sure = from_bookmarks(pdf), "bookmarks", True
        if not found and how:
            how = "contents"
            try:
                found, sure = from_contents(pdf, here, book["lang"])
            except Exception:  # the book can still be opened; the student can type the chapters
                logging.exception("contents page failed")
        if not found:
            found, how, sure = [{"title": book["title"], "from": 1, "to": book["pages"]}], "whole", not how or book["pages"] <= MAX_CHAPTER
        with _lock:
            write(here / "book.json", read(here / "book.json") | {"chapters": found, "how": how, "sure": sure})
    finally:
        sarvam.use(None)


# ---------- where each chapter starts ----------
def ranges(starts: list[tuple[str, int]], pages: int) -> list[dict]:
    """(title, first page) in order -> chapters. Contents, answers and the like end a chapter but are not one."""
    out = []
    for i, (title, first) in enumerate(starts):
        last = starts[i + 1][1] - 1 if i + 1 < len(starts) else pages
        if not FRONT.match(title.strip()):
            out.append({"title": title[:120], "from": first, "to": max(first, last)})
    return out if len(out) > 1 else []


def from_bookmarks(pdf) -> list[dict]:
    try:
        level = pdf.outline
        while level and sum(not isinstance(x, list) for x in level) == 1:  # one bookmark for the book, the chapters inside it
            level = next((x for x in level if isinstance(x, list)), [])
        starts = []
        for x in level:
            if not isinstance(x, list) and (page := pdf.get_destination_page_number(x)) is not None and page >= 0:
                title = re.sub(r"\s+", " ", str(x.title)).strip()
                if title and (not starts or page + 1 > starts[-1][1]):
                    starts.append((title, page + 1))
    except Exception:
        return []
    found, pages = ranges(starts, len(pdf.pages)) if len(starts) <= 80 else [], len(pdf.pages)
    if pages > MAX_CHAPTER and any(c["to"] - c["from"] + 1 > pages / 2 for c in found):
        return []  # the printer's own parts, such as "COVER" and "TEXT", with every chapter inside one of them
    return found


def weight(page) -> int:
    """How many bytes of drawing a page holds. A contents page has a few thousand; a detailed picture has millions."""
    c = page.get("/Contents")
    c = c.get_object() if c is not None else []
    return sum(len(x.get_object().get_data()) for x in (c if isinstance(c, list) else [c]))


def page_texts(pdf, last: int) -> list[str]:
    """The PDF's own text, page by page. A page that is too heavy to read counts as empty: on a small host it takes half a minute."""
    out = []
    for p in pdf.pages[:last]:
        try:
            out.append((p.extract_text() or "") if weight(p) < 400_000 else "")
        except Exception:
            out.append("")
    return out


def from_files(here: Path, book: dict, many: list[dict]) -> list[dict]:
    """A book of many PDFs: each file is a chapter, and the contents page in the first file names them."""
    from pypdf import PdfReader
    names = []
    try:
        for front in (p for p in book["files"] if p["role"] == "front"):
            texts = page_texts(PdfReader(here / front["file"]), 30)
            spots = [i for i, t in enumerate(texts) if looks_like_contents(t)][:4]
            if spots:
                names = [t for t, _ in chapters_in(contents_text(here, texts, spots, front["from"] - 1, book["lang"]))]
    except Exception:  # the names also appear when a chapter is read
        logging.exception("contents page failed")
    if len(names) != len(many):
        names = [f"Chapter {i}" for i in range(1, len(many) + 1)]
    return [{"title": n, "from": p["from"], "to": p["to"]} for n, p in zip(names, many)]


def contents_text(here: Path, texts: list[str], spots: list[int], before: int, lang: str) -> str:
    """The PDF's own text is enough in English. Old Hindi fonts are unreadable, so those pages go to Document AI."""
    if lang == "en" and all(len(texts[i]) > 40 for i in spots):
        return "\n".join(texts[i] for i in spots)
    spots = [i for i in spots if numbered_chapters(texts[i])] or spots  # pages of sums can look like contents; a clear list of chapters settles it
    return "\n".join(sarvam.read_pdf(cut(here, before + i + 1, before + i + 1), f"{lang}-IN") for i in spots)


def looks_like_contents(text: str) -> bool:
    """Many lines that end in a number, and the numbers go up. True even when an old Hindi font makes the words unreadable."""
    n = [int(m[1]) for l in text.splitlines() if (m := re.search(r"\D\s*(\d{1,3})\s*$", l.strip()))]
    return len(n) >= 4 and sum(a <= b for a, b in zip(n, n[1:])) >= .8 * (len(n) - 1)


def printed_offset(texts: list[str], least: int = 3) -> int | None:
    """PDF page minus the page number printed on it. Every page votes."""
    votes = Counter()
    for page, text in enumerate(texts, 1):
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        near = {int(m[0]) for l in lines[:2] + lines[-2:] for m in re.finditer(r"^\d{1,3}(?!\S)|(?<!\S)\d{1,3}$", l)}
        votes.update({page - n for n in near})
    best = votes.most_common(1)
    return best[0][0] if best and best[0][1] >= least else None


def numbered_chapters(text: str) -> list[tuple[str, int]]:
    """Lines such as "Chapter 9 Light 134" or "9. प्रकाश 134". Trusted only if the chapters count up without a gap."""
    for start in (r"(?:chapter|अध्याय|unit|पाठ)\s*", ""):
        rows = [m.groups() for l in text.splitlines() if (m := re.fullmatch(rf"[|#*\s]*{start}(\d{{1,2}})(?!\.\d)[\s.:|)–-]+(\D.*?)[\s.…_|]+(\d{{1,3}})[|*\s]*", l, re.I))]
        numbers, pages = [int(n) for n, _, _ in rows], [int(p) for _, _, p in rows]
        if len(rows) > 2 and numbers == list(range(numbers[0], numbers[0] + len(rows))) and pages == sorted(set(pages)):
            return [(t.strip(" .|*"), int(p)) for _, t, p in rows]
    return []


def chapters_in(text: str) -> list[tuple[str, int]]:
    """The chapters on a contents page. If plain code cannot read it, Sarvam does; its words and numbers must be on the page."""
    text = text.translate(str.maketrans("०१२३४५६७८९", "0123456789"))
    if out := numbered_chapters(text):
        return out
    for c in sarvam.chat_json(prompts.CONTENTS, "Contents page:\n" + text[:12000]).get("chapters") or []:
        try:
            title, page = re.sub(r"\s+", " ", str(c["title"])).strip(), int(c["page"])
        except (KeyError, TypeError, ValueError):
            continue
        words = re.findall(r"[^\s.,:;()\-–।\d]{2,}", title)
        if words and all(w.lower() in text.lower() for w in words) and re.search(rf"(?<!\d){page}(?!\d)", text) and (not out or page > out[-1][1]):
            out.append((title, page))
    return out


def from_contents(pdf, here: Path, lang: str) -> tuple[list[dict], bool]:
    pages = len(pdf.pages)
    front = page_texts(pdf, 30 if pages > MAX_CHAPTER else 5)  # a short PDF has its contents page, if any, right at the front
    typed = sum(map(len, front)) > 40 * len(front)
    spots = [i for i, t in enumerate(front) if looks_like_contents(t)][:4]
    if not typed and pages > MAX_CHAPTER:
        spots = list(range(min(10, pages)))  # a scanned book: its contents page is near the front
    if not spots:
        return [], True
    text = contents_text(here, front, spots, 0, lang) if len(spots) < 5 else sarvam.read_pdf(cut(here, 1, len(spots)), f"{lang}-IN")
    offset = printed_offset(front, 8)  # enough pages agree, so a slow host need not read further
    if offset is None:
        offset = printed_offset(page_texts(pdf, 80))
    guess = offset if offset is not None else spots[-1] + 1
    starts = [(t, p + guess) for t, p in chapters_in(text) if 0 < p + guess <= pages]
    return ranges(starts, pages), offset is not None


def set_chapters(id: str, chapters: list[dict]) -> None:
    """The student's own list always wins."""
    here = folder(id)
    with _lock:
        book, out = read(here / "book.json"), []
        for c in sorted(chapters, key=lambda c: c["from"]):
            title = re.sub(r"\s+", " ", c["title"]).strip()[:120]
            if not title or not 1 <= c["from"] <= c["to"] <= book["pages"]:
                raise Problem(f"हर chapter का नाम और पन्ने देखो। पन्ने 1 से {book['pages']} के बीच हों।")
            out.append({"title": title, "from": c["from"], "to": c["to"]})
        if not 0 < len(out) <= 80 or len({(c["from"], c["to"]) for c in out}) < len(out):
            raise Problem("दो chapters के पन्ने एक जैसे नहीं हो सकते।")
        write(here / "book.json", book | {"chapters": out, "how": "you", "sure": True})


def find(id: str, key: str) -> tuple[Path, dict, dict]:
    """key is the page range, "41-58", so changing one chapter never mixes up another."""
    here = folder(id)
    book = read(here / "book.json")
    for c in book["chapters"] or []:
        if key == f"{c['from']}-{c['to']}":
            return here, book, c
    raise KeyError(key)


# ---------- one chapter ----------
def cut(here: Path, first: int, last: int) -> bytes:
    """Pages of the book as a small PDF. Only the files that hold them are opened."""
    from pypdf import PdfReader, PdfWriter
    w, buf = PdfWriter(), io.BytesIO()
    for f in read(here / "book.json")["files"]:
        if f["to"] < first or f["from"] > last:
            continue
        pdf = PdfReader(here / f["file"])
        if pdf.is_encrypted:
            pdf.decrypt("")
        for p in pdf.pages[max(first - f["from"], 0):last - f["from"] + 1]:
            w.add_page(p)
    w.write(buf)
    return buf.getvalue()


END = re.compile(r"(?:end[- ]of[- ]chapter |review |additional |practice )?exercises?|(?:review|practice) questions|अभ्यास(?: कार्य)?|अभ्यास (?:के )?प्रश्न|प्रश्नावली|अतिरिक्त अभ्यास", re.I)
MAYBE_END = re.compile(r"questions?|problems|प्रश्न", re.I)
NUMBER = re.compile(r"^[*_#\s]*(?:(?:Q|प्रश्न|प्र)\s*\.?\s*)?(\d{1,2}(?:\.\d{1,2})?)(?:\s*[.):]+|(?<=\.\d)|(?<=\.\d\d))[*_]*\s+(?=\S)")


LABEL = re.compile(r"(?:उदाहरण|अभ्यास|अध्याय|चरण|चित्र|सारणी|प्रश्न|example|exercise|chapter|step|fig(?:ure)?|table|unit|question|activity|क्रियाकलाप)\W*", re.I)


JUNK = re.compile(r"question mark|\bQR\b|bar ?code|प्रश्न ?चिह्न|\b(?:logo|banner|decorative|(?:blank|empty|solid) (?:image|page|box|background|rectangle))\b", re.I)
NOT_CAPTION = re.compile(r"^\W*\d*$|#|^(?:similarly|now|next|let|plug)\b", re.I)
CAPTION = re.compile(r"^\W*((?:Figure|Fig\.?|चित्र)\s*\d+\.\d+)[\s*:.–-]*(.*?)[\s*]*$", re.M)


BARE_CAPTION = re.compile(r"(?m)^[ \t]*\*(\d+\.\d+ [^*\n]{3,90})\*[ \t]*$")  # "*1.4 An orbit*": some books leave out the word Figure


def jpeg_size(data: bytes) -> tuple[int, int] | None:
    at = 2
    while at + 9 < len(data) and data[at] == 0xFF:
        if data[at + 1] in (0xC0, 0xC1, 0xC2):
            return int.from_bytes(data[at + 7:at + 9], "big"), int.from_bytes(data[at + 5:at + 7], "big")
        at += 2 + int.from_bytes(data[at + 2:at + 4], "big")


def take_figures(text: str, at: Path, page: int = 0) -> str:
    """Save the book's drawings and leave a mark where each one was. QR codes and decorations are left out."""
    found, meta = list(re.finditer(r"!\[[^\]]*\]\(data:image/(\w+);base64,([^)]*)\)", text)), {}
    out, last = [], 0
    for i, m in enumerate(found):
        about = text[m.end():found[i + 1].start() if i + 1 < len(found) else m.end() + 9000][:9000]
        out.append(text[last:m.start()])
        last = m.end()
        data = base64.b64decode(m[2])
        size = jpeg_size(data)
        cap = CAPTION.search(about)
        opening = not cap and i == 0 and len(re.sub(r"(?m)^\s*#.*$|\W", "", text[:m.start()])) < 40 and (size[0] > size[1] * 2 or re.search(r"(?im)^#+\s*(?:chapter|अध्याय)\s*\d+\W*$", text[:m.start()]))  # the coloured band over a chapter's first page
        if opening or JUNK.search(about[:500]) or not size or min(size) < 60:
            out.append("![Image]()")
            continue
        n = page * 100 + len(meta) + 1
        (at / f"fig{n}.jpg").write_bytes(data)
        meta[n] = {"w": size[0], "h": size[1], "caption": " ".join(filter(None, (cap[1], "" if NOT_CAPTION.search(cap[2]) else pipeline.plain_math(cap[2])))) if cap and len(cap[2]) < 200 else ""}
        out.append(f"![fig]({n})")
    bare = [c for c in BARE_CAPTION.findall(text) if len(c) < 90]
    if len(bare) == len(meta) and not any(f["caption"] for f in meta.values()):  # one each, so they can only belong in order
        for f, c in zip(meta.values(), bare):
            f["caption"] = c
    write(at / (f"figures{page}.json" if page else "figures.json"), meta)
    return "".join(out) + text[last:]


def without_pictures(text: str) -> str:
    """Document AI describes each picture in its own words, in *italics* that can run over many blocks. That is not the book."""
    text = re.sub(r"[ \t]*\b\d{4,5}CH\d{2}\b", "", text)  # the code NCERT prints beside a chapter's name
    text = BARE_CAPTION.sub("", text) if "![fig]" in text else text
    out, state = [], ""
    for block in re.split(r"\n\s*\n", text):
        b = block.strip()
        if b.startswith("!["):
            state = "next"
            if m := re.match(r"!\[fig\]\((\d+)\)", b):
                out.append(f"⟦{m[1]}⟧")
        elif state and re.match(r"#+ \d+\.\d", b):  # a numbered heading is always the book again
            state = ""
            out.append(block)
        elif state == "next" and re.match(r"\*[^*\s]", b) or state == "open":
            state = "" if re.search(r"[^*\s]\*$", b) else "open"
        else:
            state = ""
            out.append(block)
    return "\n\n".join(out)


def clean(text: str) -> str:
    """Take away what is printed around the lesson: page headers, reprint notes, and the chapter's own list of topics."""
    head = lambda l: re.fullmatch(r"[#*\s]*(?:(\d{1,3})\s+(\D{3,50}?)|(\D{3,50}?)\s+(\d{1,3}))[*\s]*", l)
    text = without_pictures(text)
    text = re.sub(r"(?m)^\*+\s*([^*।\n]{0,60}=[^*।\n]{1,90}?)\s*\*+$", r"\n\1\n", text)  # "* W = VQ *" is a worked line of its own

    def boxed(m):  # a box of questions that was read as a table
        rows = [" ".join(re.sub(r"<[^>]+>", " ", c).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)) for r in re.findall(r"<tr.*?</tr>", m[0], re.S)]
        return "## " + "\n\n".join(rows) if rows and MAYBE_END.fullmatch(rows[0].strip()) else m[0]
    text = re.sub(r"<table.*?</table>", boxed, re.sub(r"<no_text>|\[(?:[¹²³*]|\^\w+)\]:?|~(?=\S)", " ", text), flags=re.S)
    alone = Counter(l.strip() for l in text.splitlines() if 0 < len(l.split()) < 10 and not re.search(r"[#=|।?.:<!*]|\d", l))
    seen = {}
    for m in filter(None, map(head, text.splitlines())):
        seen.setdefault((m[2] or m[3]).strip(), set()).add(m[1] or m[4])
    out, blocks = [], re.split(r"\n\s*\n", text.strip("\n"))
    if len(blocks) > 1 and re.fullmatch(r"\d{1,2}\.\s+[\u0900-\u097F][\u0900-\u097F\s,–-]{2,60}", blocks[0].strip()) and not re.search(r"[।?]|(?:है|हैं|करो|कीजिए)$", blocks[0].strip()):
        blocks[0] = "## " + blocks[0].strip()  # "6. प्रकाश का अपवर्तन" at the top of a page is the chapter's name, not a sentence
    for i, block in enumerate(blocks):
        if i < 3 and re.match(r"\s*[-•*Ø➢]\s", block) and len(block) < 400 and re.search(r"[\u0900-\u097F]", block) and not re.search(r"[।?!=:|]|(?:है|हैं|था|थे|करो|कीजिए)(?![\u0900-\u0963])", block):
            continue  # the chapter's own list of topics, run together
        lines = [l for l in block.splitlines() if alone[l.strip()] < 3 and not re.fullmatch(r"[#*\s]*(?:chapter|unit|अध्याय|इकाई)\s*[\d०-९]+\W*", l, re.I) and not re.match(r"\W*Reprint \d{4}|\W*This image contains", l) and not (
            (m := head(l)) and len(seen[name := (m[2] or m[3]).strip()]) > 1 and not LABEL.fullmatch(name) and not re.search(r"[=।?]", name))]
        if len(lines) > 3 and "।" not in block and sum(bool(re.match(r"\W*\d{1,2}\.\s?\d{1,2}\s*[^\W\d]", l)) for l in lines) > .6 * len(lines):
            continue
        out.append("\n".join(lines))
    text = "\n\n".join(out)
    first, _, rest = text.lstrip().partition("\n\n")
    if rest and len(first.split()) < 6 and not re.search(r"[#.।?=⟦<|]", first):
        text = rest  # a label in the corner of the first page
    return text


def bare_heading(l: str) -> str:
    l = re.sub(r"^[#*\s\d.]+|[*:\s]+$", "", l)
    return l.replace(" ", "") if re.fullmatch(r"(?:\w ){4,}\w", l) else l  # Q U E S T I O N S


def middle_questions(text: str) -> tuple[str, list[str]]:
    """Many books stop to ask "Questions" inside a chapter. They join the exercises, so the lesson reads on."""
    left, asked, inside = [], [], False
    text = re.sub(r"(?m)^(#+ .*)$", r"\n\1\n", text)
    for block in re.split(r"\n\s*\n", text):
        if MAYBE_END.fullmatch(bare_heading(block)):
            inside = True
        elif inside and block.strip().startswith("⟦"):
            continue
        elif inside and NUMBER.match(block) and not re.match(r"#+ \d+\.\d", block):  # "## 11.7 Heating" is a topic, not question 11.7
            asked += [b for b in re.split(r"\n(?=\s*\d{1,2}[.)]\s)", block) if b.strip()]
        elif block.strip():
            inside = False
            left.append(block.strip("\n"))
    return "\n\n".join(left), [" ".join(NUMBER.sub("", q).split()) for q in asked]


def split_exercises(text: str, page: bool = False) -> tuple[str, list[str]]:
    """The lesson, and every question the chapter asks: those inside it, then those at its end. page: the text is one page, so its end is not the chapter's end."""
    lines, at = text.splitlines(), None
    for i, l in enumerate(lines):
        bare, far = bare_heading(l), i / len(lines)
        if (page or far > .3) and END.fullmatch(bare):
            at = i
            break
        if at is None and not page and far > .75 and MAYBE_END.fullmatch(bare):
            at = i  # only if no clearer heading follows: some books ask "Questions" in the middle too
    lesson, asked = middle_questions("\n".join(lines if at is None else lines[:at]))
    out, skip = [], False
    for l in lines[at + 1:] if at is not None else []:
        l = l.strip()
        if not l or l.startswith(("![", "|", "<", "---")) or re.fullmatch(r"[\d\W]+", l):  # the last one is a page number
            skip = l.startswith("![") or skip and not l
            continue
        if skip and l.startswith("*"):
            continue  # Document AI's own words about a picture
        skip = False
        if (m := re.match(r"\W*\d{1,2}\.\s(\d{1,2})\s+(?=\S)", l)) and int(m[1]) == len(out) + 1:
            out.append(l[m.end():])  # "4.2" that was read as "1. 2"
        elif m := NUMBER.match(l):
            out.append(l[m.end():])
        elif out and not l.startswith("#"):
            out[-1] += " " + l
    clean = [re.sub(r"\*\*|__", "", pipeline.plain_math(q)).strip() for q in asked + out]
    return lesson, [q for q in clean if 12 < len(q) < 900][:60]


TOPIC = re.compile(r"\d+\.\d+\s|(?:सारांश|विचारणीय विषय|आपने क्या सीखा|summary|points to ponder|what you have learnt)\W*$", re.I)


SMALL = re.compile(r"(?:detailed description|activity|example|solution|step|answer|note|क्रियाकलाप|उदाहरण|हल|चरण|प्रश्न|q ?u ?e ?s ?t ?i ?o ?n)\b", re.I)


def split_sections(paras: list[list[str]], size: int = 14) -> list[dict]:
    """About one sitting each. A new heading is the best place to stop."""
    lines = lambda ps: sum(not pipeline.fixed(s) for p in ps for s in p)
    out, now = [], []
    for p in paras:
        n, head = lines(now), p[0].startswith("# ")
        if n >= size * .6 and head or n >= size and now and not now[-1][0].startswith("# ") and not p[0].startswith("⟦"):
            out.append(now)
            now = []
        for i in range(0, len(p), size):  # a very long paragraph
            if i:
                out.append(now)
                now = []
            now.append(p[i:i + size])
    if out and lines(now) < size * .35:
        out[-1] += now
    elif now:
        out.append(now)
    made, topic, title = [], "", ""
    for ps in out:
        here = lines(ps) and ps[0][0].startswith("# ")  # does it open with a heading, or carry on from the last part?
        heads = [h for p in ps if p[0].startswith("# ") and not pipeline.OPENING.match((h := p[0][2:]) + " x") and len(h) < 90 and not SMALL.match(h)]
        big = [h for h in heads if TOPIC.match(h)]
        if big and (here and heads[0] == big[0] or not topic) or here and heads and not topic:
            topic = title = big[0] if big else heads[0]
        elif here and heads:
            title = heads[0]
        if lines(ps):
            made.append({"title": (title or topic or (heads or [""])[0])[:90], "topic": topic[:90], "lines": lines(ps), "paras": ps})
        topic, title = big[-1] if big else topic, heads[-1] if heads else title
    return made


def name_in(text: str) -> str | None:
    """A chapter's name is the first real heading near its start, before any numbered topic."""
    number = r"(?:chapter|unit|अध्याय|इकाई)\s*(?:[\d०-९]+|[IVX]+)"
    joins = r"एवं|तथा|और|उसके|उनके|के|का|की|and|of|the|in|to|its"
    for m in re.finditer(rf"(?im)^[#*\s]*{number}[^\w\n]*\n(?=[#*\s]*([^\n#*<|।?!\[\]]{{4,60}}?)[*\s]*\n(?:[#*\s]*([^\n#*<|।?!\[\]]{{3,40}}?)[*\s]*\n)?)", text[:1500]):  # "CHAPTER 5", then its name on the next line
        name, more = m[1].strip(), (m[2] or "").strip()
        if re.search(r"\d{4}|[.:]$|!\[|⟦", name) or re.match(number + r"\W*$", name, re.I):
            continue
        cut = re.search(rf"(?:^|\s)(?:{joins})$|[,–-]$", name, re.I) or re.match(rf"(?:{joins})\s", more, re.I)
        return f"{name} {more}" if cut and more and not re.search(r"\d{3}|[.:]$|!\[|⟦", more) else name
    for h in re.findall(r"(?m)^#+ +(.+)$", text[:len(text) // 3 + 400]):
        h = re.sub(r"^(?:chapter|अध्याय)\s*[\d०-९]+[\s:.–-]*", "", h.strip(" *#"), flags=re.I)
        if TOPIC.match(h):
            return None
        if re.fullmatch(number + r"\W*", h, re.I):
            continue
        if 3 < len(h) < 62 and not re.match(r"[\d!\[]", h) and not SMALL.match(h) and not LABEL.match(h) and not MAYBE_END.fullmatch(h) and not END.fullmatch(h):
            return h


def rename(here: Path, c: dict, name: str) -> None:
    with _lock:
        now = read(here / "book.json")
        write(here / "book.json", now | {"chapters": [x | {"title": name} if x == c else x for x in now["chapters"]]})


def read_chapter(id: str, key: str) -> None:
    """Open a chapter. Its pages are read one at a time, when the student reaches them, so nothing unread is paid for."""
    here, book, c = find(id, key)
    if name := store.fill(here, book, c):
        if book.get("how") == "whole" and c["title"] == book["title"]:
            rename(here, c, name)
        return
    (here / key).mkdir(exist_ok=True)
    mark = shared.mark(store.fingerprint(here, book, c), book["lang"])
    ch = {"lang": None, "pages": True, "same": mark, "exercises": [], "sections": [{"title": "", "topic": "", "lines": 0, "paras": []} for _ in range(c["from"], c["to"] + 1)]}
    for k in range(len(ch["sections"]) if mark else 0):  # pages that somebody has already opened are ready now
        if (kept := ROOT / "shared" / mark / f"s{k}.json").exists():
            c = take(kept, here, book, c, k, ch)
    write(here / key / "chapter.json", ch)  # last, because this file means "open"
    if not (here / key / "s0.json").exists():
        start((id, key, 0), make_section, id, key, 0)


def trim(text: str) -> str:
    """Take away the page number, and the book's or chapter's name printed next to it, at the top and bottom of a page."""
    blocks = [b for b in re.split(r"\n\s*\n", re.sub(r"<no_text>|^\[\^\d+\]:.*$", "", text, flags=re.M)) if b.strip()]
    number = lambda b: re.fullmatch(r"[#*\s]*[\d०-९]{1,4}[*\s]*|\W*Reprint \d{4}.*", b.strip())
    label = lambda b: number(b) or len(b.split()) < 6 and not re.search(r"[.।?!:=⟦|<!]\s*$|^\s*(?:!\[|#+ +\d+\.\d|⟦)", b)
    for edge in (slice(0, 3), slice(-3, None)):
        if len(blocks) > 3 and any(map(number, blocks[edge])):
            blocks[edge] = [b for b in blocks[edge] if not label(b)]
    return "\n\n".join(blocks)


def page_text(here: Path, book: dict, c: dict, key: str, k: int) -> str:
    """One page as the book prints it, read by Document AI once."""
    kept = here / key / f"p{k}.md"
    mark = read(here / key / "chapter.json").get("same") if (here / key / "chapter.json").exists() else None
    with _lock:
        turn = _reading.setdefault((mark, "text", k) if mark else (here.name, key, k), threading.Lock())
    with turn:
        box = ROOT / "shared" / mark if mark else None
        if not kept.exists() and box and (box / kept.name).exists():
            shared.copy(shared.page_files(box, k), here / key)
        if not kept.exists():
            sarvam.use(here / "cache")
            n = c["from"] + k
            text = take_figures(sarvam.read_pdf(cut(here, n, n), f"{book['lang']}-IN"), here / key, k + 1)
            kept.with_suffix(".new").write_text(text, encoding="utf-8")
            kept.with_suffix(".new").replace(kept)
            if box:
                shared.lend(ROOT, shared.page_files(here / key, k), box)
        return kept.read_text(encoding="utf-8")


def joined(before: list, now: list, after: list) -> list[list[str]]:
    """A sentence cut by the end of a page belongs to the page where it began."""
    def cut_off(paras):
        s = paras[-1][-1] if paras and paras[-1] else ""
        return bool(s) and not pipeline.fixed(s) and not re.search(r"[.।?!:;][\"'”’)*\]]*$", s)

    def goes_on(paras):
        s = paras[0][0] if paras and paras[0] else ""
        return bool(s) and not pipeline.fixed(s) and not re.match(r"[A-Z\d(•*-]", s)
    now = [list(p) for p in now]
    open_end = cut_off(now) and goes_on(after)
    if cut_off(before) and goes_on(now):
        alone = len(now) == 1 and len(now[0]) == 1
        now[0].pop(0)
        open_end = open_end and not alone
        now = [p for p in now if p]
    if open_end and now:
        now[-1][-1] += " " + after[0][0]
    return now


def read_page(id: str, key: str, k: int) -> tuple[dict, dict]:
    """Page k of the chapter: its lines and its questions. The pages beside it are read too, for sentences that cross over."""
    here, book, c = find(id, key)
    last = c["to"] - c["from"]
    near = [n for n in (k, k + 1, k - 1) if 0 <= n <= last]
    with ThreadPoolExecutor(3) as pool:
        raw = dict(zip(near, pool.map(lambda n: page_text(here, book, c, key, n), near)))
    body = {n: clean(trim(t)) for n, t in raw.items()}
    seen = " ".join(body.values())
    hindi, latin = len(re.findall(r"[\u0900-\u097F]", seen)), len(re.findall(r"[A-Za-z]", seen))
    # once the chapter's exercises have begun, every later page holds questions
    is_end = lambda text: any(END.fullmatch(bare_heading(l)) for l in text.splitlines())
    ended = lambda n: any(is_end(clean(trim((here / key / f"p{j}.md").read_text("utf-8")))) for j in range((last + 1) // 3, n) if (here / key / f"p{j}.md").exists())
    lines = {n: [] if ended(n) else pipeline.split_paragraphs(split_exercises(t, True)[0]) for n, t in body.items()}
    paras = joined(lines.get(k - 1, []), lines[k], lines.get(k + 1, []))
    text = ("## Exercises\n\n" if ended(k) else "") + body[k]
    if k + 1 in body and is_end(text):  # the last question may finish on the next page
        rest = []
        for l in body[k + 1].splitlines():
            if NUMBER.match(l) or l.startswith("#"):
                break
            rest.append(l)
        text += "\n" + "\n".join(rest)
    asked = split_exercises(text, True)[1]
    if k == 0 and unnamed(book, c) and (name := name_in(without_pictures(raw[0]))):
        rename(here, c, name)  # a one-chapter PDF: its first heading is the chapter's name
    heads = [p[0][2:] for p in paras if p and p[0].startswith("# ") and not SMALL.match(p[0][2:])]
    part = {"title": (heads or [""])[0][:90], "topic": "", "lines": sum(not pipeline.fixed(s) for p in paras for s in p), "paras": paras, "asked": asked, "read": True}
    with _lock:
        ch = read(here / key / "chapter.json")
        ch["sections"][k] = part
        ch["lang"] = ch["lang"] or ("hi" if hindi > .4 * (hindi + latin) else "en") if hindi + latin > 200 else ch["lang"]
        write(here / key / "chapter.json", ch)
    return ch, part


def unnamed(book: dict, c: dict) -> bool:
    """The chapter still has the file's or the book's name."""
    return bool(book.get("how") == "whole" and c["title"] == book["title"] or re.fullmatch(r"Chapter \d+", c["title"]) or book["lang"] == "hi" and book.get("how") == "files" and not re.search(r"[\u0900-\u097F]", c["title"]))


def borrow(id: str, key: str, k: int | str) -> bool:
    """Take a finished page, or a page's questions ("e3"), from the warehouse. True when it is now in this student's book."""
    here, book, c = find(id, key)
    at = here / key
    name = f"s{k}.json" if isinstance(k, int) else f"{k}.json"
    if (at / name).exists():
        return True
    if not (at / "chapter.json").exists() or not (mark := read(at / "chapter.json").get("same")) or not (kept := ROOT / "shared" / mark / name).exists():
        return False
    if not isinstance(k, int):
        shared.copy([kept], at)
        return True
    with _lock:
        ch = read(at / "chapter.json")
        take(kept, here, book, c, k, ch)
        write(at / "chapter.json", ch)
    return True


def take(kept: Path, here: Path, book: dict, c: dict, k: int, ch: dict) -> dict:
    """Copy one finished page into this student's book and note it in ch. Returns the chapter, which page 1 may have named."""
    page, key = read(kept), f"{c['from']}-{c['to']}"
    shared.copy(shared.page_files(kept.parent, k), here / key)
    if k == 0 and page["name"] and unnamed(book, c):
        rename(here, c, page["name"])
        c = c | {"title": page["name"]}
    ch["sections"][k], ch["lang"] = page["part"], ch["lang"] or page["lang"]
    write(here / key / f"s{k}.json", page["page"] | {"id": f"b/{book['id']}/{key}/{k}", "title": c["title"], "book": book["title"]})
    return c


def lend(id: str, key: str, k: int | str, was: str) -> None:
    """Put a finished page in the warehouse, without the names this student gave. A page where much went wrong is not kept for others."""
    here, _, c = find(id, key)
    at = here / key
    ch = read(at / "chapter.json")
    if not (mark := ch.get("same")):
        return
    box = ROOT / "shared" / mark
    if not isinstance(k, int):
        shared.lend(ROOT, [at / f"{k}.json"], box)
        return
    page = read(at / f"s{k}.json")
    lines = [s for p in page["paragraphs"] for s in p if "levels" in s]
    if sum(bool(s.get("flags")) for s in lines) * 3 > len(lines):
        return
    if shared.lend(ROOT, shared.page_files(at, k), box):
        write(box / f"s{k}.json", {"part": ch["sections"][k], "lang": ch["lang"], "name": c["title"] if c["title"] != was else "", "page": {x: v for x, v in page.items() if x not in ("id", "title", "book")}})


def once(id: str, key: str, k: int | str, make) -> None:
    """Take it from the warehouse, or make it and leave it there. One at a time for the same page of the same book."""
    mark = read(ROOT / id / key / "chapter.json").get("same")
    if not mark:
        return make()
    with _lock:
        turn = _reading.setdefault((mark, k), threading.Lock())
    with turn:
        if not borrow(id, key, k):
            was = find(id, key)[2]["title"]
            make()
            lend(id, key, k, was)


def make_section(id: str, key: str, k: int) -> None:
    once(id, key, k, lambda: write_section(id, key, k))


def write_section(id: str, key: str, k: int) -> None:
    here, book, c = find(id, key)
    ch = read(here / key / "chapter.json")
    if ch.get("pages"):
        ch, _ = read_page(id, key, k)
        here, book, c = find(id, key)  # the first page may have named the chapter
    paras, hindi, at = ch["sections"][k]["paras"], (ch["lang"] or book["lang"]) == "hi", here / key
    figures = captions(at)
    if not ch["sections"][k]["lines"]:  # only pictures, or only questions
        page = {"id": f"b/{id}/{key}/{k}", "title": c["title"], "source": "hi" if hindi else "en", "paragraphs": [[f for s in p if (f := pipeline.fixed(s))] for p in paras], "glossary": {}, "terms": [], "check": [], "recall": [], "question": None}
        write(at / f"s{k}.json", with_figures(page, at) | {"book": book["title"]})
        return
    used = {s["drawing"] for f in at.glob("s*.json") for p in read(f)["paragraphs"] for s in p if "drawing" in s}
    with ThreadPoolExecutor(1, initializer=sarvam.join, initargs=sarvam.using()) as beside:  # the cards and the drawing are chosen while the levels are written
        todo = beside.submit(dress.plan, paras, hindi, {n: f["caption"] for n, f in figures.items()}, used, here / "cache")
        out = with_figures(pipeline.build(paras, f"b/{id}/{key}/{k}", c["title"], hindi, cache=here / "cache", tell=lambda n, of: _written.update({same((id, key, k)): (n, of)})), at)
        dress.put_on(out, todo.result())
    write(at / f"s{k}.json", out | {"book": book["title"]})


def captions(at: Path) -> dict:
    """The size and caption of every drawing found so far."""
    return {n: f for part in sorted(at.glob("figures*.json")) for n, f in read(part).items()}


def with_figures(page: dict, at: Path) -> dict:
    """Each drawing's size and caption, for the reader."""
    meta = captions(at)
    page["paragraphs"] = [[s | meta.get(str(s["figure"]), {}) if "figure" in s else s for s in p] for p in page["paragraphs"]]
    return page


def make_exercises(id: str, key: str, k: int | None = None) -> None:
    if k is None:
        write_exercises(id, key)
    else:
        once(id, key, f"e{k}", lambda: write_exercises(id, key, k))


def write_exercises(id: str, key: str, k: int | None = None) -> None:
    """Every question in both languages. A version that lost a number is not shown."""
    here, book, _ = find(id, key)
    ch = read(here / key / "chapter.json")
    own, other = ("hi", "en") if (ch["lang"] or book["lang"]) == "hi" else ("en", "hi")
    qs = ch["exercises"] if k is None else ch["sections"][k]["asked"]

    def ask(at: int, size: int = 4) -> list[dict]:
        part = qs[at:at + size]
        try:
            r = sarvam.chat_json(prompts.EXERCISES[other], "\n".join(f"{i}. {q}" for i, q in enumerate(part, 1)))
        except ValueError:
            r = {}
        out = []
        for i, q in enumerate(part, 1):
            v = r.get(str(i))
            ok = isinstance(v, str) and v.strip() and not checks.problems(q, v) + checks.language_problems(v, other == "en") + (checks.wrong_names(q, v) if own == "hi" else [])
            out.append({own: q, other: v.strip() if ok else ""} if ok or size == 1 else ask(at + i - 1, 1)[0])  # long ones work better alone
        return out
    with ThreadPoolExecutor(4, initializer=sarvam.join, initargs=(here / "cache", sarvam.using()[1])) as pool:
        write(here / key / ("exercises.json" if k is None else f"e{k}.json"), [q for part in pool.map(ask, range(0, len(qs), 4)) for q in part])


def passage_for(id: str, key: str, question: str, size: int = 5000) -> str:
    """The paragraphs that share most words with the question, in the book's order."""
    here, _, _ = find(id, key)
    paras = [" ".join(s.removeprefix("# ") for s in p if not s.startswith("⟦")) for sec in read(here / key / "chapter.json")["sections"] for p in sec["paras"]]
    words = lambda t: {w[:6] for w in re.findall(r"[\w\u0900-\u097F]{4,}", t.lower())}
    q, total, keep = words(question), 0, set()
    for i in sorted(range(len(paras)), key=lambda i: -len(q & words(paras[i]))):
        if total + len(paras[i]) > size:
            break
        keep.add(i)
        total += len(paras[i])
    return " ".join(paras[i] for i in sorted(keep))


def view(id: str) -> dict:
    """Everything the book page shows."""
    here = folder(id)
    book = read(here / "book.json")
    out = {k: book[k] for k in ("id", "title", "lang", "pages")} | {"files": len(book["files"])} | {"sure": book.get("sure", True), "how": book.get("how"), "days": max(1, round(KEEP_DAYS - (time.time() - book["made"]) / 86400))}
    if book["chapters"] is None:
        s = state((id, "look"), here / "none")
        if s["state"] in ("none", "failed"):  # the server restarted in the middle
            start((id, "look"), look, id)
        return out | {"state": "looking", "chapters": []}
    out |= {"state": "ready", "chapters": []}
    for c in book["chapters"]:
        key = f"{c['from']}-{c['to']}"
        row = c | {"key": key} | state((id, key), here / key / "chapter.json")
        if row["state"] == "ready":
            ch = read(here / key / "chapter.json")
            row |= {"sections": [{"title": s["title"], "topic": s.get("topic", ""), "lines": s["lines"], "asked": len(s.get("asked", []))} | state((id, key, k), here / key / f"s{k}.json") for k, s in enumerate(ch["sections"])],
                    "exercises": len(ch["exercises"]), "paged": bool(ch.get("pages"))}
        out["chapters"].append(row)
    return out

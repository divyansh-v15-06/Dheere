"""A student's own book. Nothing is prepared before it is needed:

  upload   -> find the chapters (bookmarks, then the contents page, else the whole file)
  chapter  -> read only its pages, set the exercises apart, cut the lesson into sections
  section  -> write the five levels for about 14 lines

Every book lives in its own folder, .library/<secret id>/, with its own cache, and is deleted after KEEP_DAYS.
"""
import io, json, logging, re, secrets, shutil, threading, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import checks, pipeline, prompts, sarvam

ROOT = Path(".library")
KEEP_DAYS = 7
MAX_PAGES, MAX_CHAPTER = 800, 45
_pool, _jobs, _lock = ThreadPoolExecutor(3), {}, threading.RLock()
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


def start(key: tuple, fn, *args) -> None:
    """Run in the background. Asking twice for the same thing does it once."""
    def job():
        try:
            fn(*args)
        except Problem:
            raise
        except Exception:
            logging.exception("%s failed", key[1:])
            raise
    with _lock:
        if key not in _jobs or _jobs[key].done():
            _jobs[key] = _pool.submit(job)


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


def add(pdf: bytes, title: str, lang: str) -> str:
    from pypdf import PdfReader
    sweep()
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
        raise Problem("यह PDF खुली नहीं। शायद file अधूरी है या locked है।")
    if not 0 < pages <= MAX_PAGES:
        raise Problem(f"{MAX_PAGES} पन्नों तक की किताब डालो।")
    id = secrets.token_hex(16)
    (ROOT / id).mkdir(parents=True)
    (ROOT / id / "book.pdf").write_bytes(pdf)
    write(ROOT / id / "book.json", {"id": id, "title": title, "lang": lang, "pages": pages, "made": time.time(), "chapters": None})
    start((id, "look"), look, id)
    return id


def look(id: str) -> None:
    from pypdf import PdfReader
    here = folder(id)
    sarvam.use(here / "cache")
    try:
        book, pdf = read(here / "book.json"), PdfReader(here / "book.pdf")
        if pdf.is_encrypted:
            pdf.decrypt("")
        found, how, sure = from_bookmarks(pdf), "bookmarks", True
        if not found:
            how = "contents"
            try:
                found, sure = from_contents(pdf, here / "book.pdf", book["lang"])
            except Exception:  # the book can still be opened; the student can type the chapters
                logging.exception("contents page failed")
        if not found:
            found, how, sure = [{"title": book["title"], "from": 1, "to": book["pages"]}], "whole", book["pages"] <= MAX_CHAPTER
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
    return ranges(starts, len(pdf.pages)) if len(starts) <= 80 else []


def looks_like_contents(text: str) -> bool:
    """Many lines that end in a number, and the numbers go up. True even when an old Hindi font makes the words unreadable."""
    n = [int(m[1]) for l in text.splitlines() if (m := re.search(r"\D\s*(\d{1,3})\s*$", l.strip()))]
    return len(n) >= 4 and sum(a <= b for a, b in zip(n, n[1:])) >= .8 * (len(n) - 1)


def printed_offset(texts: list[str]) -> int | None:
    """PDF page minus the page number printed on it. Every page votes."""
    votes = Counter()
    for page, text in enumerate(texts, 1):
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        near = {int(m[0]) for l in lines[:2] + lines[-2:] for m in re.finditer(r"^\d{1,3}(?!\S)|(?<!\S)\d{1,3}$", l)}
        votes.update({page - n for n in near})
    best = votes.most_common(1)
    return best[0][0] if best and best[0][1] >= 3 else None


def chapters_in(text: str) -> list[tuple[str, int]]:
    """Sarvam picks the chapters out of a contents page. Kept only if the words and numbers really are on that page."""
    text = text.translate(str.maketrans("०१२३४५६७८९", "0123456789"))
    out = []
    for c in sarvam.chat_json(prompts.CONTENTS, "Contents page:\n" + text[:12000]).get("chapters") or []:
        try:
            title, page = re.sub(r"\s+", " ", str(c["title"])).strip(), int(c["page"])
        except (KeyError, TypeError, ValueError):
            continue
        words = re.findall(r"[^\s.,:;()\-–।\d]{2,}", title)
        if words and all(w.lower() in text.lower() for w in words) and re.search(rf"(?<!\d){page}(?!\d)", text) and (not out or page > out[-1][1]):
            out.append((title, page))
    return out


def from_contents(pdf, path: Path, lang: str) -> tuple[list[dict], bool]:
    pages = len(pdf.pages)
    texts = [p.extract_text() or "" for p in pdf.pages[:80]]
    typed = sum(map(len, texts)) > 40 * len(texts)
    spots = [i for i, t in enumerate(texts[:30]) if looks_like_contents(t)][:4]
    if not typed and pages > MAX_CHAPTER:
        spots = list(range(min(10, pages)))  # a scanned book: its contents page is near the front
    if not spots:
        return [], True
    text = "\n".join(texts[i] for i in spots)
    if lang == "hi" or not typed:
        text = "\n".join(sarvam.read_pdf(cut(path, i + 1, i + 1), f"{lang}-IN") for i in spots) if len(spots) < 5 else sarvam.read_pdf(cut(path, 1, len(spots)), f"{lang}-IN")
    offset = printed_offset(texts)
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
def cut(path: Path, first: int, last: int) -> bytes:
    from pypdf import PdfReader, PdfWriter
    pdf, w, buf = PdfReader(path), PdfWriter(), io.BytesIO()
    if pdf.is_encrypted:
        pdf.decrypt("")
    for p in pdf.pages[first - 1:last]:
        w.add_page(p)
    w.write(buf)
    return buf.getvalue()


END = re.compile(r"(?:end[- ]of[- ]chapter |review |additional |practice )?exercises?|(?:review|practice) questions|अभ्यास(?: कार्य)?|अभ्यास (?:के )?प्रश्न|प्रश्नावली|अतिरिक्त अभ्यास", re.I)
MAYBE_END = re.compile(r"questions|problems|प्रश्न", re.I)
NUMBER = re.compile(r"^[*_#\s]*(?:(?:Q|प्रश्न|प्र)\s*\.?\s*)?(\d{1,2}(?:\.\d{1,2})?)(?:\s*[.):]+|(?<=\.\d)|(?<=\.\d\d))[*_]*\s+(?=\S)")


LABEL = re.compile(r"(?:उदाहरण|अभ्यास|अध्याय|चरण|चित्र|सारणी|प्रश्न|example|exercise|chapter|step|fig(?:ure)?|table|unit|question|activity|क्रियाकलाप)\W*", re.I)


def clean(text: str) -> str:
    """Take away what is printed around the lesson: page headers, reprint notes, and the chapter's own list of topics."""
    head = lambda l: re.fullmatch(r"[#*\s]*(?:(\d{1,3})\s+(\D{3,50}?)|(\D{3,50}?)\s+(\d{1,3}))[*\s]*", l)
    seen = {}
    for m in filter(None, map(head, text.splitlines())):
        seen.setdefault((m[2] or m[3]).strip(), set()).add(m[1] or m[4])
    out = []
    for block in re.split(r"\n\s*\n", text):
        lines = [l for l in block.splitlines() if not re.match(r"\W*Reprint \d{4}|\W*This image contains", l) and not (
            (m := head(l)) and len(seen[name := (m[2] or m[3]).strip()]) > 1 and not LABEL.fullmatch(name) and not re.search(r"[=।?]", name))]
        if len(lines) > 3 and "।" not in block and sum(bool(re.match(r"\W*\d{1,2}\.\s?\d{1,2}\s*[^\W\d]", l)) for l in lines) > .6 * len(lines):
            continue
        out.append("\n".join(lines))
    return "\n\n".join(out)


def split_exercises(text: str) -> tuple[str, list[str]]:
    """The lesson, and the questions at the end of the chapter."""
    lines, at = text.splitlines(), None
    for i, l in enumerate(lines):
        bare, far = re.sub(r"^[\W\d_]+|[\W_]+$", "", l, flags=re.A) if l.isascii() else re.sub(r"^[#*\s\d.]+|[*:\s]+$", "", l), i / len(lines)
        if far > .3 and END.fullmatch(bare) or far > .6 and MAYBE_END.fullmatch(bare):
            at = i
            break
    if at is None:
        return text, []
    out, skip = [], False
    for l in lines[at + 1:]:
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
    clean = [re.sub(r"\*\*|__", "", pipeline.plain_math(q)).strip() for q in out]
    return "\n".join(lines[:at]), [q for q in clean if 12 < len(q) < 900][:40]


TOPIC = re.compile(r"\d+\.\d+\s|(?:सारांश|विचारणीय विषय|आपने क्या सीखा|summary|points to ponder|what you have learnt)\W*$", re.I)


def split_sections(paras: list[list[str]], size: int = 14) -> list[dict]:
    """About one sitting each. A new heading is the best place to stop."""
    lines = lambda ps: sum(not pipeline.fixed(s) for p in ps for s in p)
    out, now = [], []
    for p in paras:
        n, head = lines(now), p[0].startswith("# ")
        if n >= size * .6 and head or n >= size and now and not now[-1][0].startswith("# "):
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
        heads = [h for p in ps if p[0].startswith("# ") and not pipeline.OPENING.match((h := p[0][2:]) + " x") and len(h) < 70]
        big = [h for h in heads if TOPIC.match(h)]
        if big and (here and heads[0] == big[0] or not topic) or here and heads and not topic:
            topic = title = big[0] if big else heads[0]
        elif here and heads:
            title = heads[0]
        if lines(ps):
            made.append({"title": (title or topic)[:90], "topic": topic[:90], "lines": lines(ps), "paras": ps})
        topic, title = big[-1] if big else topic, heads[-1] if heads else title
    return made


def read_chapter(id: str, key: str) -> None:
    here, book, c = find(id, key)
    if c["to"] - c["from"] >= MAX_CHAPTER:
        raise Problem(f"यह chapter {MAX_CHAPTER} पन्नों से बड़ा है। \"Chapters ठीक करो\" से इसे छोटे हिस्सों में बाँटो।")
    spans = [(a, min(a + 4, c["to"])) for a in range(c["from"], c["to"] + 1, 5)]
    with ThreadPoolExecutor(4, initializer=sarvam.use, initargs=(here / "cache",)) as pool:
        text = "\n\n".join(pool.map(lambda s: sarvam.read_pdf(cut(here / "book.pdf", *s), f"{book['lang']}-IN"), spans))
    text = re.sub(r"\(data:image/[^)]*\)", "()", text)
    hindi, latin = len(re.findall(r"[\u0900-\u097F]", text)), len(re.findall(r"[A-Za-z]", text))
    if hindi + latin < 200:
        raise Problem("इन पन्नों पर पढ़ने लायक text नहीं मिला। साफ़ PDF या photo डालो।")
    lesson, exercises = split_exercises(clean(text))
    sections = split_sections(pipeline.split_paragraphs(lesson))
    if not sections and not exercises:
        raise Problem("इन पन्नों में पाठ नहीं मिला। \"Chapters ठीक करो\" से पन्ने जाँचो।")
    (here / key).mkdir(exist_ok=True)
    write(here / key / "chapter.json", {"lang": "hi" if hindi > .4 * (hindi + latin) else "en", "sections": sections, "exercises": exercises})
    if book.get("how") == "whole" and c["title"] == book["title"] and (name := re.search(r"^#+ +(\S.{2,60})$", text, re.M)):
        with _lock:  # a one-chapter PDF: its first heading is the chapter's name
            now = read(here / "book.json")
            write(here / "book.json", now | {"chapters": [x | {"title": name[1].strip(" *#")} if x == c else x for x in now["chapters"]]})
    if sections:
        start((id, key, 0), make_section, id, key, 0)


def make_section(id: str, key: str, k: int) -> None:
    here, book, c = find(id, key)
    ch = read(here / key / "chapter.json")
    out = pipeline.build(ch["sections"][k]["paras"], f"b/{id}/{key}/{k}", c["title"], ch["lang"] == "hi", cache=here / "cache")
    write(here / key / f"s{k}.json", out | {"book": book["title"]})


def make_exercises(id: str, key: str) -> None:
    """Every question in both languages. A version that lost a number is not shown."""
    here, _, _ = find(id, key)
    ch = read(here / key / "chapter.json")
    own, other = ("hi", "en") if ch["lang"] == "hi" else ("en", "hi")
    qs = ch["exercises"]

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
    with ThreadPoolExecutor(4, initializer=sarvam.use, initargs=(here / "cache",)) as pool:
        write(here / key / "exercises.json", [q for part in pool.map(ask, range(0, len(qs), 4)) for q in part])


def passage_for(id: str, key: str, question: str, size: int = 5000) -> str:
    """The paragraphs that share most words with the question, in the book's order."""
    here, _, _ = find(id, key)
    paras = [" ".join(s.removeprefix("# ") for s in p) for sec in read(here / key / "chapter.json")["sections"] for p in sec["paras"]]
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
    out = {k: book[k] for k in ("id", "title", "lang", "pages")} | {"sure": book.get("sure", True), "how": book.get("how"), "days": max(1, round(KEEP_DAYS - (time.time() - book["made"]) / 86400))}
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
            row |= {"sections": [{"title": s["title"], "topic": s.get("topic", ""), "lines": s["lines"]} | state((id, key, k), here / key / f"s{k}.json") for k, s in enumerate(ch["sections"])],
                    "exercises": len(ch["exercises"])}
        out["chapters"].append(row)
    return out

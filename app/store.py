"""Books that were prepared earlier, in one SQLite file. It stays private: it is not in the repo and no page lists it.

A student who adds a PDF we already prepared is recognised by the file's fingerprint, and those parts open at once.
Parts that are not prepared yet are written by Sarvam, as for any other book.
"""
import base64, gzip, hashlib, io, json, logging, os, re, sqlite3, tarfile
from pathlib import Path

from . import space

PATH = Path(os.getenv("DHEERE_DB") or space.DATA / "private/dheere.db")
PACK = Path(os.getenv("DHEERE_PACK") or "/etc/secrets/prepared.txt")  # the same chapters as one text file, for a host that only takes small private files
INSIDE = re.compile(r"[0-9a-f]{20}-(?:hi|en)/(?:[se]\d{1,3}\.json|fig\d{3,5}\.jpg)")  # the only names a pack may bring into the warehouse
TABLES = """
CREATE TABLE IF NOT EXISTS chapter(id INTEGER PRIMARY KEY, sha TEXT UNIQUE NOT NULL, book TEXT NOT NULL, title TEXT NOT NULL, data TEXT NOT NULL, figures TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS part(chapter INTEGER NOT NULL REFERENCES chapter ON DELETE CASCADE, name TEXT NOT NULL, author TEXT NOT NULL, data TEXT NOT NULL, PRIMARY KEY(chapter, name));
CREATE TABLE IF NOT EXISTS figure(chapter INTEGER NOT NULL REFERENCES chapter ON DELETE CASCADE, n INTEGER NOT NULL, jpeg BLOB NOT NULL, PRIMARY KEY(chapter, n));
CREATE TABLE IF NOT EXISTS copy(shelf TEXT PRIMARY KEY, book TEXT NOT NULL);
"""


def connect() -> sqlite3.Connection:
    PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(PATH, timeout=20)
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(TABLES)
    return db


def copy_of(shelf: str) -> str | None:
    """Which reading copy a library book opened as."""
    db = connect()
    try:
        row = db.execute("SELECT book FROM copy WHERE shelf=?", (shelf,)).fetchone()
        return row and row[0]
    finally:
        db.close()


def remember_copy(shelf: str, book: str) -> None:
    db = connect()
    try:
        with db:
            db.execute("INSERT OR REPLACE INTO copy VALUES(?,?)", (shelf, book))
    finally:
        db.close()


def fingerprint(here: Path, book: dict, c: dict) -> str | None:
    """Only when the chapter is one whole file, as NCERT gives them."""
    for f in book["files"]:
        if (f["from"], f["to"]) == (c["from"], c["to"]):
            return hashlib.sha256((here / f["file"]).read_bytes()).hexdigest()


def save(here: Path, book: dict, c: dict, author: str, parts: list[str]) -> None:
    """Keep a chapter that is open on this computer. parts are file names such as "s0" and "exercises"."""
    at, sha = here / f"{c['from']}-{c['to']}", fingerprint(here, book, c)
    if not sha:
        raise ValueError("this chapter is not one whole file")
    text = lambda name: (at / f"{name}.json").read_text(encoding="utf-8")
    figures = text("figures") if (at / "figures.json").exists() else "{}"
    db = connect()
    try:
        with db:
            db.execute("INSERT INTO chapter(sha, book, title, data, figures) VALUES(?,?,?,?,?) ON CONFLICT(sha) DO UPDATE SET data=excluded.data, figures=excluded.figures, title=excluded.title",
                       (sha, book["title"], c["title"], text("chapter"), figures))
            id = db.execute("SELECT id FROM chapter WHERE sha=?", (sha,)).fetchone()[0]
            db.execute("DELETE FROM figure WHERE chapter=?", (id,))
            db.executemany("INSERT INTO figure VALUES(?,?,?)", [(id, int(n), (at / f"fig{n}.jpg").read_bytes()) for n in json.loads(figures)])
            db.executemany("INSERT OR REPLACE INTO part VALUES(?,?,?,?)", [(id, p, author, text(p)) for p in parts])
    finally:
        db.close()


def ready() -> dict[str, list[str]]:
    """The names of the prepared chapters of each book."""
    out = {}
    if PATH.exists():
        db = connect()
        try:
            for book, title in db.execute("SELECT book, title FROM chapter ORDER BY id"):
                out.setdefault(book, []).append(title)
        finally:
            db.close()
    return out


def pack(shelf: Path | None = None, room: int = 0, small=None, only=None, chapters: bool = True) -> str:
    """Every prepared chapter as text, and the warehouse pages in shelf (see shared.py). room: how long the text may be.
    small(file) gives a picture's bytes in a small size; a picture that finds no room is taken out of its page.
    only: the shelf folders to take, and chapters=False leaves the chapters out, so that several files can share the load."""
    db = connect()
    try:
        out = []
        for id, sha, book, title, data in db.execute("SELECT id, sha, book, title, data FROM chapter").fetchall() if chapters else []:
            parts = db.execute("SELECT name, author, data FROM part WHERE chapter=?", (id,)).fetchall()
            if any('"figure"' in p[2] for p in parts):
                raise ValueError(f"{title} still shows the book's own pictures")
            out.append({"sha": sha, "book": book, "title": title, "data": data, "parts": parts})
    finally:
        db.close()
    files, pages, pictures = {"chapters.json": json.dumps(out, ensure_ascii=False).encode()}, {}, {}
    for f in sorted(shelf.glob("*/*.json")) if shelf else []:
        name = f"{f.parent.name}/{f.name}"
        if not INSIDE.fullmatch(name) or only is not None and f.parent.name not in only:
            continue
        pages[name] = json.loads(f.read_text(encoding="utf-8"))
        for s in (s for p in pages[name]["page"]["paragraphs"] for s in p) if isinstance(pages[name], dict) else []:
            s.pop("scores", None)  # nothing shows them
        for s in figures_in(pages[name]):
            pic = f.parent / f"fig{s['figure']}.jpg"
            if small and pic.exists():
                pictures[f"{f.parent.name}/{pic.name}"] = small(pic)

    def text(keep: dict) -> str:
        for name, page in pages.items():
            if isinstance(page, dict):  # a list holds questions
                has = lambda s: "figure" not in s or f"{name.split('/')[0]}/fig{s['figure']}.jpg" in keep
                paras = [[s for s in p if has(s)] for p in page["page"]["paragraphs"]]
                page = page | {"page": page["page"] | {"paragraphs": [p for p in paras if p]}}
            files[name] = json.dumps(page, ensure_ascii=False).encode()
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:xz", preset=9) as tar:
            for name, data in (files | keep).items():
                info = tarfile.TarInfo(name)
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
        return base64.b64encode(buf.getvalue()).decode()
    made = text({})
    keep, left = {}, room * .97 - len(made)
    for name, data in sorted(pictures.items(), key=lambda x: len(x[1])):
        if (left := left - len(data) * 1.4 - 300) < 0:
            break
        keep[name] = data
    return text(keep) if keep else made


def figures_in(page) -> list[dict]:
    return [s for p in page["page"]["paragraphs"] for s in p if "figure" in s] if isinstance(page, dict) else []


def unpack(shelf: Path | None = None) -> int:
    """Make the database, and fill the warehouse in shelf, from PACK and its neighbours (prepared-2.txt) when the host starts.
    Returns how many chapters came in; a bad file never stops the site or the other files."""
    if PATH.exists():
        return 0
    return sum(_unpack(f, shelf) for f in sorted(PACK.parent.glob(f"{PACK.stem}*{PACK.suffix}")))


def _unpack(file: Path, shelf: Path | None) -> int:
    try:
        raw, pages = base64.b64decode("".join(file.read_text().split()), validate=True), {}
        if raw[:2] == b"\x1f\x8b":  # a file made before the warehouse
            chapters = json.loads(gzip.decompress(raw))
        else:
            with tarfile.open(fileobj=io.BytesIO(raw), mode="r:xz") as tar:
                pages = {m.name: tar.extractfile(m).read() for m in tar if m.isfile()}
            chapters = json.loads(pages.pop("chapters.json"))
        db = connect()
        try:
            with db:
                for c in chapters:
                    id = db.execute("INSERT INTO chapter(sha, book, title, data, figures) VALUES(?,?,?,?,'{}')", (c["sha"], c["book"], c["title"], c["data"])).lastrowid
                    db.executemany("INSERT INTO part VALUES(?,?,?,?)", [(id, *p) for p in c["parts"]])
        finally:
            db.close()
        for name in sorted(pages, key=lambda n: n.endswith(".json")):  # pictures first
            if shelf and INSIDE.fullmatch(name) and not (shelf / name).exists():
                (shelf / name).parent.mkdir(parents=True, exist_ok=True)
                (shelf / name).write_bytes(pages[name])
        logging.getLogger("uvicorn.error").info("%d prepared chapters and %d pages are ready", len(chapters), sum("/s" in n for n in pages))
        return len(chapters)
    except Exception:
        logging.exception("the prepared chapters could not be read")
        return 0


def fill(here: Path, book: dict, c: dict) -> str | None:
    """Put a prepared chapter into this student's book, and give its name. None when we do not have it."""
    if not PATH.exists() or not (sha := fingerprint(here, book, c)):
        return None
    db = connect()
    try:
        row = db.execute("SELECT id, data, figures, title FROM chapter WHERE sha=?", (sha,)).fetchone()
        if not row:
            return None
        at = here / f"{c['from']}-{c['to']}"
        at.mkdir(exist_ok=True)
        for n, jpeg in db.execute("SELECT n, jpeg FROM figure WHERE chapter=?", (row[0],)):
            (at / f"fig{n}.jpg").write_bytes(jpeg)
        (at / "figures.json").write_text(row[2], encoding="utf-8")
        for name, data in db.execute("SELECT name, data FROM part WHERE chapter=?", (row[0],)):
            page = json.loads(data)
            if name != "exercises":
                page |= {"id": f"b/{book['id']}/{at.name}/{name[1:]}", "book": book["title"]}
            (at / f"{name}.json").write_text(json.dumps(page, ensure_ascii=False), encoding="utf-8")
        tmp = at / "chapter.tmp"
        tmp.write_text(row[1], encoding="utf-8")
        tmp.replace(at / "chapter.json")  # last, because this file means "ready"
        return row[3]
    finally:
        db.close()

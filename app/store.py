"""Books that were prepared earlier, in one SQLite file. It stays private: it is not in the repo and no page lists it.

A student who adds a PDF we already prepared is recognised by the file's fingerprint, and those parts open at once.
Parts that are not prepared yet are written by Sarvam, as for any other book.
"""
import hashlib, json, os, sqlite3
from pathlib import Path

from . import space

PATH = Path(os.getenv("DHEERE_DB") or space.DATA / "private/dheere.db")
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


def fill(here: Path, book: dict, c: dict) -> bool:
    """Put a prepared chapter into this student's book. False when we do not have it."""
    if not PATH.exists() or not (sha := fingerprint(here, book, c)):
        return False
    db = connect()
    try:
        row = db.execute("SELECT id, data, figures FROM chapter WHERE sha=?", (sha,)).fetchone()
        if not row:
            return False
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
        return True
    finally:
        db.close()

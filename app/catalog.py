"""The digital library: books kept in book/Class 11/Physics/Physics Part-1 [English]/04 Laws Of Motion.pdf

A computer that has that folder opens a book at once. The folder is not in the repo, so a public site shows only the names, from
data/library.json, and asks the student for their own PDF.
"""
import hashlib, json, re, time
from pathlib import Path

from . import library, store

ROOT = Path("book")
LIST = Path("data/library.json")  # names of the books, and nothing from inside them
LANGS = {"English": "en", "Hindi": "hi"}  # Dheere works between these two
LANGUAGE_SUBJECTS = re.compile(r"^(?:hindi|english|sanskrit|urdu|footprints)", re.I)  # poems and stories are not what the levels are for
FIRST = ["Science", "Physics", "Chemistry", "Biology", "Mathematics"]
HINDI_NAMES = [("Rasayan Vigyan", "रसायन विज्ञान"), ("Jeev Vigyan", "जीव विज्ञान"), ("Vigyan", "विज्ञान"), ("Ganit", "गणित"), ("Bhautiki", "भौतिकी")]
_seen = {"at": 0.0, "books": {}}


def hindi_name(s: str) -> str:
    """"Rasayan Vigyan Bhag-1" -> "रसायन विज्ञान भाग 1"."""
    for a, b in HINDI_NAMES:
        if s.startswith(a):
            rest = re.sub(r"[\s-]*(?:Bhag)?[\s-]*", "", s[len(a):])
            return b + (f" भाग {rest.replace('II', '2').replace('I', '1')}" if rest else "")
    return s


def books() -> dict[str, dict]:
    if time.time() - _seen["at"] > 30:
        found = {}
        for at in ROOT.glob("Class */*/* [[]*[]]"):
            m = re.fullmatch(r"(.+) \[(\w+)\]", at.name)
            files = sorted(at.glob("*.pdf"))
            if m and m[2] in LANGS and files and not LANGUAGE_SUBJECTS.match(at.parent.name):
                found[hashlib.sha256(str(at.relative_to(ROOT)).encode()).hexdigest()[:12]] = {
                    "class": int(at.parts[-3].split()[-1]), "subject": at.parent.name, "title": hindi_name(m[1]) if m[2] == "Hindi" else m[1], "lang": LANGS[m[2]], "files": files,
                    "chapters": sum(library.role(f.name) == "chapter" for f in files)}
        rank = lambda b: (b["class"], FIRST.index(b["subject"]) if b["subject"] in FIRST else 9, b["subject"], b["title"])
        _seen.update(at=time.time(), books=dict(sorted(found.items(), key=lambda x: rank(x[1]))))
    return _seen["books"]


def shelf() -> list[dict]:
    named, here, ready = {b["id"]: b for b in json.loads(LIST.read_text(encoding="utf-8"))}, books(), store.ready()
    full = lambda b: f"{b['title']}, {'कक्षा' if b['lang'] == 'hi' else 'Class'} {b['class']}"
    rows = [{"id": id} | {k: v for k, v in b.items() if k != "files"} for id, b in here.items()] if here else list(named.values())
    return [b | {k: named[b["id"]][k] for k in ("title", "name") if b["id"] in named} | {"here": bool(here), "ready": ready.get(full(b), [])} for b in rows]


def name(file: Path) -> str:
    """"04 LAWS OF MOTION" -> "Laws of Motion"."""
    s = re.sub(r"^\d+\s+", "", file.stem).strip()
    dev = " ".join(re.findall(r"[\u0900-\u097F]+(?:[ ,-]+[\u0900-\u097F]+)*", s))
    if len(dev) > 3:
        return dev  # "Dhatu evam Adhatu धातु और अधातु"
    if m := re.fullmatch(r"chapter[\s-]*(\d+)", s, re.I):
        return f"Chapter {int(m[1])}"
    s = s.title() if s.isupper() else s
    return re.sub(r"(?<=\s)(?:Of|And|In|The|A|To|For|With|On|Its|An)\b", lambda w: w[0].lower(), s)


def open_book(id: str) -> str:
    """The reading copy of a library book. Made once, and made again if it was cleaned away."""
    b = books()[id]
    if (copy := store.copy_of(id)) and (library.ROOT / copy / "book.json").exists():
        return copy
    title = f"{b['title']}, {'कक्षा' if b['lang'] == 'hi' else 'Class'} {b['class']}"
    copy = library.add([(f.name, f.read_bytes()) for f in b["files"]], title, b["lang"], names=[name(f) for f in b["files"]])
    store.remember_copy(id, copy)
    return copy

"""Fill the warehouse in advance: the first pages of official books, written by Sarvam exactly as for a student.

  python -m tools.stock --pages 2 --reads 110 "book/Class 10/Science/Vigyan [Hindi]" ...

Pages that are already there are skipped, so it can be stopped and started again. It stops after --reads paid page reads.
"""
import argparse, shutil, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app import library, shared, store

ap = argparse.ArgumentParser()
ap.add_argument("folders", nargs="+", type=Path)
ap.add_argument("--pages", type=int, default=2)
ap.add_argument("--reads", type=int, default=110)
ap.add_argument("--only", type=int, help="only this many chapters")


def one(pdf: Path, pages: int, limit: int) -> str:
    lang = "hi" if "[Hindi]" in str(pdf) else "en"
    id = library.add([(pdf.name, pdf.read_bytes())], "stock", lang, names=["Chapter 1"])  # page 1 then gives the chapter its real name
    here, t = library.ROOT / id, time.time()
    try:
        book = library.read(here / "book.json")
        c = book["chapters"][0]
        key, sha = f"{c['from']}-{c['to']}", store.fingerprint(here, book, c)
        mark = shared.mark(sha, lang)
        if not mark or sha in ready:
            return "skipped: " + ("already prepared by hand" if mark else "not an official file")
        library.read_chapter(id, key)
        said = []
        for k in range(min(pages, c["to"])):
            had = (library.ROOT / "shared" / mark / f"s{k}.json").exists()
            if not had and reads() >= limit:
                return " ".join(said) + " stopped: read limit"
            if not had:
                library.start((id, key, k), library.make_section, id, key, k)
                library._jobs[(id, key, k)].result()
            if library.read(here / key / "chapter.json")["sections"][k].get("asked"):
                library.start((id, key, f"e{k}"), library.make_exercises, id, key, k)
                library._jobs[(id, key, f"e{k}")].result()
            lines = [s for p in library.read(here / key / f"s{k}.json")["paragraphs"] for s in p if "levels" in s]
            kept = (library.ROOT / "shared" / mark / f"s{k}.json").exists()
            said.append(f"p{k + 1}: {len(lines)} lines, {sum('flags' in s for s in lines)} replaced{'' if kept else ', NOT KEPT'};")
        return f"{library.find(id, key)[2]['title']} | {' '.join(said)} {time.time() - t:.0f}s"
    except Exception as e:
        return f"FAILED {type(e).__name__}: {str(e)[:150]}"
    finally:
        shutil.rmtree(here, ignore_errors=True)


def reads() -> int:
    return len(list((library.ROOT / "shared").glob("*/p*.md"))) - before


if __name__ == "__main__":
    a = ap.parse_args()
    before = 0
    before = reads()
    db = store.connect()
    ready = {r[0] for r in db.execute("SELECT sha FROM chapter")}
    db.close()
    todo = [f for d in a.folders for f in sorted(d.glob("*.pdf")) if not any(w in f.stem.lower() for w in ("answer", "uttar", "append", "parishisht"))]
    with ThreadPoolExecutor(2) as pool:
        for f, said in zip(todo[:a.only], pool.map(lambda f: one(f, a.pages, a.reads), todo[:a.only])):
            print(f"{f.stem[:45]} -> {said} [{reads()} pages read]", flush=True)

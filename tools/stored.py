"""Put a chapter that was written by hand (or by another assistant) into the private database.

  python -m tools.stored <book id> <pages, e.g. 183-206> <folder with 0.txt, 1.txt ...>

A file holds one block for each line of the book, in order, with an empty line between blocks:
  Hindi with science terms in English
  the same with more of the book's English words
  simple English with {word|मतलब}
For a Hindi book the three are: the book's Hindi with science words in English, then half English, then simple English with
{word|मतलब}. The book's own line comes first and needs no writing.
A fourth line that starts with "=" corrects a line the scanner misread. A block that is only "-" drops the line.
Last come "W: word=मतलब; ...", "Q: question | सवाल", and "F: 3 | caption | हिंदी caption" for drawings.

Cards and drawings: a line that starts with "::" above a block opens a card there. It stays open until the next one, or the
next heading. ":: ask", ":: idea", ":: steps" (an activity), ":: how" (a working, step by step), ":: points", ":: example" (a solved problem), ":: eg" and ":: text" (no card). ":: draw ohm" puts in one of our own
drawings from static/drawings*.js. "X: 1,3" leaves out the book's pictures that they replace. "I: I=current,ampere; ..." gives
a quantity its colour. "H: 11.4 OHM'S LAW | हिंदी | mixed | English" names a heading, or a formula line with words in it, at each level.
"E: 2 | V = IR" repairs the second formula of the part (or gives it three wordings); "E: 2 | -" leaves it out.
exercises.txt, if there is one, has the Hindi of each exercise, one a line. For a Hindi book it has the book's question and its
English below it, with an empty line between questions.
Every line must pass the checks that Sarvam's lines must pass.
"""
import re, sys
from pathlib import Path

from app import checks, library, pipeline, store


CARDS = {"ask", "idea", "steps", "how", "points", "example", "eg", "text"}


def build(section: dict, text: str, figures: dict, hindi: bool = False) -> tuple[dict, list[str]]:
    blocks, words, question, wrong = [], {}, None, []
    skip, heads, ink, formulas = set(), {}, {}, {}
    for b in re.split(r"\n\s*\n", text.strip()):
        rows = [l.strip() for l in b.splitlines() if l.strip()]
        if rows and re.match(r"[WQFXHIE]: ", rows[0]):
            for r in rows:
                kind, rest = r[0], r[3:]
                if kind == "W":
                    words |= {w.strip(): hi.strip() for w, hi in (x.split("=") for x in rest.split(";") if "=" in x)}
                elif kind == "Q":
                    question = dict(zip(("en", "hi"), (x.strip() for x in rest.split("|"))))
                elif kind == "X":
                    skip |= {int(n) for n in rest.split(",")}
                elif kind == "I":
                    ink |= {q.strip(): [w.strip() for w in ws.split(",")] for q, ws in (x.split("=") for x in rest.split(";") if "=" in x)}
                elif kind == "E":
                    n, *t = (x.strip() for x in rest.split("|"))
                    formulas[int(n)] = t
                elif kind == "H":
                    name, *t = (x.strip() for x in rest.split("|"))
                    heads[name] = t
                else:
                    n, cap, hi = (x.strip() for x in rest.split("|"))
                    figures[n] |= {"caption": cap, "caption_hi": hi}
        elif rows:
            blocks.append(([r[2:].strip() for r in rows if r.startswith("::")], [r for r in rows if not r.startswith("::")]))
    after = blocks.pop()[0] if blocks and not blocks[-1][1] else []
    todo = [s for p in section["paras"] for s in p if not pipeline.fixed(s)]
    if len(todo) != len(blocks):
        return {}, [f"{len(todo)} lines in the book, {len(blocks)} blocks written"]
    known = set(re.findall(r"^    (\w+): (?:\{$|change\(|balance\(|pick\()", "\n".join(f.read_text("utf-8") for f in sorted(Path("static").glob("drawings*.js"))), re.M))
    paras, out, card, given, seen = [], [], None, iter(blocks), 0

    def close():
        nonlocal out
        if any("block" not in s for s in out):
            paras.append(out)
        out = [{"block": card}] if card else []

    def direct(rows):
        nonlocal card
        for d in rows:
            if d.startswith("draw "):
                name = d[5:].strip()
                if name not in known:
                    wrong.append(f"no such drawing: {name}")
                close()
                paras.append([{"drawing": name}])
            elif d in CARDS:
                card = None if d == "text" else d
                close()
            else:
                wrong.append(f"no such card: {d}")

    for p in section["paras"]:
        if not card:
            close()
        for s in p:
            if f := pipeline.fixed(s):
                if "heading" in f:
                    if (name := heads.get(f["heading"])) == ["-"]:
                        continue
                    if not name and hindi and re.match("हल", f["heading"]):
                        name = [f["heading"], f["heading"], "Solution"]
                    if name:
                        f["names"] = name
                    if not re.match(r"solution|हल", f["heading"], re.I):
                        card = None
                        close()
                        paras.append([f])
                        continue
                if "formula" in f:
                    seen += 1
                    new = formulas.get(seen)
                    if new == ["-"]:
                        continue
                    if new and len(new) == 1:
                        f["formula"] = new[0]
                    elif new:
                        f |= {"formula": new[2], "names": new}
                    elif name := heads.get(f["formula"]):
                        f["names"] = name
                if f.get("figure") not in skip:
                    out.append(f)
                continue
            rows, b = next(given)
            direct(rows)
            if b == ["-"]:
                continue
            if len(b) > 3 and b[3].startswith("="):
                s = b[3][1:].strip()
            l1, l2, l3 = b[:3]
            for name, v, english in (("1", l1, False), ("2", l2, False), ("3", l3, True)):
                if bad := checks.problems(s, v) + checks.language_problems(v, english):
                    wrong.append(f"{s[:60]} | level {name}: {'; '.join(bad)}")
            out.append({"levels": [s, l1, l2, l3, checks.strip_gloss(l3)] if hindi else [l1, l2, l3, checks.strip_gloss(l3), s]})
    direct(after)
    card = None
    close()
    lines = [s for p in paras for s in p if "levels" in s]
    glossary = {w: hi for w, hi in words.items()}
    for s in lines:
        glossary |= {w: hi for w, hi in checks.GLOSS.findall(s["levels"][3 if hindi else 2]) if w not in glossary}
    book = " ".join(s["levels"][4] + " " + s["levels"][3] for s in lines).lower()
    wrong += [f"word not in this part: {w}" for w in words if w.lower() not in book]
    check, recall = pipeline.practice(lines, glossary)
    return {"source": "hi" if hindi else "en", "paragraphs": paras, "glossary": glossary, "terms": [], "check": check, "recall": recall, "question": question, "ink": ink, "author": "claude"}, wrong


def main(id: str, key: str, folder: str) -> None:
    here, book, c = library.find(id, key)
    at, done = here / key, []
    sections, figures = library.read(at / "chapter.json")["sections"], library.read(at / "figures.json")
    for f in sorted(Path(folder).glob("[0-9]*.txt"), key=lambda f: int(f.stem)):
        page, wrong = build(sections[int(f.stem)], f.read_text(encoding="utf-8"), figures, book["lang"] == "hi")
        for w in wrong:
            print(f"part {f.stem}: {w}")
        if not wrong:
            done.append((f"s{f.stem}", page))
    library.write(at / "figures.json", figures)
    if book["lang"] == "hi" and (f := Path(folder) / "exercises.txt").exists():
        pairs = [[l.strip() for l in b.splitlines() if l.strip()] for b in re.split(r"\n\s*\n", f.read_text(encoding="utf-8").strip())]
        wrong = [f"exercise {i}: {'; '.join(bad)}" for i, (hi, en) in enumerate(pairs, 1) if (bad := checks.problems(hi, en) + checks.language_problems(en, True))]
        print("\n".join(wrong) or f"{len(pairs)} exercises stored")
        if not wrong:
            library.write(at / "chapter.json", library.read(at / "chapter.json") | {"exercises": [hi for hi, _ in pairs]})
            library.write(at / "exercises.json", [{"en": en, "hi": hi} for hi, en in pairs])
            done.append(("exercises", None))
    elif (f := Path(folder) / "exercises.txt").exists():
        book_q, hindi = library.read(at / "chapter.json")["exercises"], [l.strip() for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
        wrong = [f"{len(book_q)} exercises in the book, {len(hindi)} written"] if len(book_q) != len(hindi) else [f"exercise {i}: {'; '.join(bad)}" for i, (q, hi) in enumerate(zip(book_q, hindi), 1) if (bad := checks.problems(q, hi) + checks.language_problems(hi, False))]
        print("\n".join(wrong) or "exercises stored")
        if not wrong:
            library.write(at / "exercises.json", [{"en": q, "hi": hi} for q, hi in zip(book_q, hindi)])
            done.append(("exercises", None))
    for name, page in done:
        if not page:
            continue
        library.write(at / f"{name}.json", library.with_figures({"id": f"b/{id}/{key}/{name[1:]}", "title": c["title"], "book": book["title"]} | page, at))
    store.save(here, book, c, "claude", [n for n, _ in done])
    for other in library.ROOT.glob("*/book.json"):  # copies of the same chapter that are already open on this computer
        b = library.read(other)
        for ch in b.get("chapters") or []:
            if b["id"] != id and (other.parent / f"{ch['from']}-{ch['to']}" / "chapter.json").exists():
                store.fill(other.parent, b, ch)
    print(f"{sum(bool(p) for _, p in done)} of {len(sections)} parts stored")


if __name__ == "__main__":
    main(*sys.argv[1:4])

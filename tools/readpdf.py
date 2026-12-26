"""Read a chapter's PDF on this computer, without Sarvam: words and positions -> the text form that library.py splits.

  python -m tools.readpdf "book/.../01 Chapter.pdf"            prints the parts, numbered line by line
  python -m tools.readpdf "book/.../01 Chapter.pdf" <book id> <pages>   also saves chapter.json for tools.stored

It works for NCERT's English books, and for the Hindi ones through oldhindi.py. A file next to the written parts, fix.py, may hold
FIX = [(regular expression, "put instead"), ...] for places where the page's layout confuses the reader.
"""
import html, itertools, re, subprocess, sys
from collections import Counter
from pathlib import Path

from app import library, pipeline
from tools import oldhindi

LINE = re.compile(r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</line>', re.S)
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', re.S)
FURNITURE = re.compile(r"Reprint 20\d\d|^\W*(?:Science|\d{1,3})\W*$|^\W*$|^[A-Z?]$")
HEAD = re.compile(r"^(?:\d{1,2}\.\d{1,2}(?:\.\d{1,2})?\s+[A-Z]|Activity\s+\d+\.\d+$|What you have learnt|E ?X ?E ?R ?C ?I ?S ?E ?S|Q ?U ?E ?S ?T ?I ?O ?N ?S|Do You Know|Group Activity|Example \d+\.\d+$|Solution$|More to Know|Think it over)", re.I)
OWN = re.compile(r"^(?:\(?(?:[ivx]+|[a-h])\)|\d{1,2}\.\s|[•■n]\s|Step\s[IVX]+|CAUTION|Note[:\s])")


DOWN, UP = str.maketrans("0123456789+-–()", "₀₁₂₃₄₅₆₇₈₉₊₋₋₍₎"), str.maketrans("0123456789+-–n", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻ⁿ")


def join(words: list[tuple]) -> str:
    """Small low numbers become H₂O, small high ones 10³. Letters that touch are one word."""
    size = max((float(w[3]) - float(w[1]) for w in words), default=0)
    big = [w for w in words if float(w[3]) - float(w[1]) > size * .8]
    middle = sum(float(w[1]) + float(w[3]) for w in big) / 2 / max(1, len(big))
    out, end, small = "", None, False
    for x, y, x2, y2, t in words:
        x, y, x2, y2, t = float(x), float(y), float(x2), float(y2), html.unescape(t)
        tiny = y2 - y < size * .8 and re.fullmatch(r"[\d+\-–n]{1,3}", t)
        if tiny:
            t = t.translate(DOWN if (y + y2) / 2 > middle else UP)
        if t in "₊₋⁺⁻" and end is not None and x - end > 1.2:
            t, tiny = "+" if t in "₊⁺" else "−", False  # a small plus between two formulas, not a charge
        gap = "" if end is None or tiny or x - end < 1.2 else " "
        out, end, small = out + gap + t, x2, tiny
    return out


def lines(pdf: str) -> list[dict]:
    """Every line of every page in reading order, with bullets and equation numbers joined to the line they belong to."""
    out = []
    page_text = subprocess.run(["pdftotext", "-bbox-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout
    for n, page in enumerate(page_text.split("<page ")[1:]):
        here = []
        for b, block in enumerate(re.findall(r"<block .*?</block>", page, re.S)):
            for x, y, x2, y2, body in LINE.findall(block):
                here.append({"page": n, "block": b, "x": float(x), "y": float(y), "x2": float(x2), "h": float(y2) - float(y), "t": join(WORD.findall(body))})
        for i, l in enumerate(here):  # the word QUESTIONS, set one letter to a line
            if l["t"] == "Q" and "".join(m["t"] for m in here[i:i + 9]) == "QUESTIONS":
                l["t"] = "QUESTIONS"
        for l in here:
            mark = re.fullmatch(r"[n•■]|\(?(?:[ivx]+|[a-h])\)|\d{1,2}\.", l["t"])
            number = re.fullmatch(r"\((\d+\.\d+)\)", l["t"])
            near = [m for m in here if m is not l and abs((m["y"] + m["h"] / 2) - (l["y"] + l["h"] / 2)) < 7 and "gone" not in m]
            if mark and (after := [m for m in near if 0 < m["x"] - l["x"] < 45]):
                m = min(after, key=lambda m: m["x"])
                m["t"], m["x"], l["gone"] = l["t"] + " " + m["t"], l["x"], 1
            elif number and (before := [m for m in near if m["x2"] <= l["x"] + 2]):
                m = max(before, key=lambda m: m["x2"])
                m["t"], l["gone"] = m["t"] + "   " + l["t"], 1
        rest = [l for l in here if "gone" not in l and not FURNITURE.search(l["t"]) and l["y"] < 745]
        out += rest
    return out


TEXT = re.compile(r'<text top="(-?\d+)" left="(-?\d+)" width="(-?\d+)" height="(\d+)" font="(\d+)">(.*?)</text>')


def hindi_lines(pdf: str) -> list[dict]:
    """The same for a Hindi book in the old font. Each piece of a line comes with its font, so its English and maths are left alone."""
    page_text = subprocess.run(["pdftohtml", "-xml", "-i", "-stdout", "-fontfullname", pdf], capture_output=True, text=True, check=True).stdout
    fonts = dict(re.findall(r'<fontspec id="(\d+)" size="[^"]*" family="([^"]*)"', page_text))
    out = []
    for n, page in enumerate(re.split(r"<page ", page_text)[1:]):
        wide = int(re.search(r'width="(\d+)"', page)[1])
        bits = []
        for y, x, w, h, font, body in TEXT.findall(page):
            old = "hanakya" in fonts[font]
            s = html.unescape(re.sub(r"<[^>]+>", "", body))
            bold = "Bold" in fonts[font] or "<b>" in body
            if s.strip() and int(h) < 60:
                bits.append({"x": int(x), "y": int(y) + int(h) * (.62 if old else .5), "x2": int(x) + int(w), "h": int(h), "t": s, "old": old, "bold": bold})
        middle, rows = wide / 2, []
        if n:  # the running head
            bits = [b for b in bits if b["y"] > 140]
        elif bits:  # the first page has the chapter's contents in its margin
            edge = Counter(b["x"] for b in bits if b["old"]).most_common(1)[0][0]
            bits = [b for b in bits if edge < wide * .35 or b["x"] > edge - 12]
        if sum(b["x"] < middle - 20 and b["x2"] > middle + 20 for b in bits) > len(bits) * .4:
            middle = wide  # one column
        for b in sorted(bits, key=lambda b: (b["y"], b["x"])):
            side = 0 if b["x"] < middle - 8 else 1
            row = next((r for r in reversed(rows[-12:]) if r["side"] == side and abs(r["y"] - b["y"]) < 7 and b["x"] - max(m["x2"] for m in r["bits"]) < 60), None)
            if row:
                row["bits"].append(b)
            else:
                rows.append({"side": side, "y": b["y"], "bits": [b]})
        for r in sorted(rows, key=lambda r: (r["side"], r["y"])):
            s, end = "", None
            for old, group in itertools.groupby(sorted(r["bits"], key=lambda b: b["x"]), key=lambda b: b["old"]):
                group = list(group)
                piece = "".join((" " if i and g["x"] - group[i - 1]["x2"] > 2 else "") + g["t"] for i, g in enumerate(group))
                s += (" " if end is not None and group[0]["x"] - end > 2 else "") + (oldhindi.unicode(piece) if old else piece)
                end = group[-1]["x2"]
            s = re.sub(r"\s+([,।;)])", r"\1", re.sub(r"\s+", " ", s)).replace("( ", "(").strip()
            if not FURNITURE.search(s):
                out.append({"page": n, "block": r["side"], "x": r["bits"][0]["x"], "y": r["y"], "x2": end, "h": max(b["h"] for b in r["bits"]), "t": s, "bold": all(b["bold"] for b in r["bits"])})
    return out


def hindi_markdown(pdf: str, fix=()) -> str:
    out, last, edges, asking, asked = [], None, {}, False, 0
    all_lines = hindi_lines(pdf)
    for l in all_lines:  # where each column's text begins
        edges.setdefault((l["page"], l["block"]), Counter())[l["x"]] += 1
    for l in all_lines:
        t, edge = l["t"], edges[l["page"], l["block"]].most_common(1)[0][0]
        if asking:
            if (m := re.match(r"\d{1,2}\s?\.?\s?(\d{1,2})[\s.]+", t)) and int(m[1]) == asked + 1:
                asked += 1
                out.append(f"{asked}. {t[m.end():]}")
            elif out[-1].startswith("# "):
                pass  # a note under the heading
            else:
                out[-1] += " " + t
        elif l["page"] > 0 and re.match(r"अभ्यास(?:\s*\(|$)", t):
            asking = True
            out.append("# अभ्यास")
        elif re.match(r"\d{1,2}\s?\.\s?\d{1,2}(?:\.\d)?\s*[\u0900-\u097F]", t) and l["x"] - edge < 14 and len(t) < 60 and not re.search(r"[।:?,]", t) or re.match(r"(?:सारांश|अभ्यास|विचारणीय विषय|आपने क्या सीखा)$", t):
            out.append("# " + re.sub(r"\s?\.\s?", ".", t, count=1))
        elif not out or out[-1].startswith("# ") or l["x"] - edge > 8 and last and re.search(r"[।?!:.”’)]\s*$", last["t"]) or re.match(r"(?:\([a-z]+\)|\d{1,2}\.\s|उदाहरण|हल|चित्र\s*\d)", t):
            out.append(t)
        elif not re.search(r"[\u0900-\u097F]", t) and re.search(r"[=≤≥∝]", t):
            out.append(t)
        elif last and not re.search(r"[\u0900-\u097F]", last["t"]):
            out.append(t)
        else:
            out[-1] += " " + t
        last = l
    return repair("\n\n".join(out), fix)


def markdown(pdf: str, title: str = "", fix=()) -> str:
    if b"hanakya" in subprocess.run(["pdffonts", pdf], capture_output=True).stdout:
        return hindi_markdown(pdf, fix)
    all_lines = lines(pdf)
    sizes = [round(l["h"], 1) for l in all_lines for _ in range(len(l["t"]) // 20)]
    body = max(set(sizes), key=sizes.count)
    out, last, caption = [], None, False
    for l in all_lines:
        t = re.sub(r"\s+", " ", l["t"]).strip() if "   (" not in l["t"] else l["t"].strip()
        if title and re.sub(r"\W", "", t).lower() == re.sub(r"\W", "", title).lower():
            continue
        same = last and last["block"] == l["block"] and last["page"] == l["page"]
        if re.match(r"(?:Figure|Fig\.)\s*\d+\.\d+", t) and len(t) < 90 and not (same and re.search(r"[a-z,]$", last["t"])):
            caption, edge = True, l["x"]
        elif caption and l["x"] - edge > 15:
            caption = False
        elif not same:
            caption = False
        if caption or l["h"] < body * .82 and not re.search(r"[=→]", t):
            last = l
            continue
        if HEAD.match(t):
            t = re.sub(r"^((?:[A-Z] ?){6,})$", lambda m: m[0].replace(" ", ""), t)
            out.append("# " + t)
        elif OWN.match(t) or not out or out[-1].startswith("# "):
            out.append(re.sub(r"^[n•■]\s+", "* ", t))
        elif re.search(r"→|⟶", t) or re.search(r"→|⟶", out[-1].split("\n")[-1]) and not out[-1].count("\n"):
            out.append(t)
        elif last and (same and l["x"] - last["x"] > 8 and re.search(r"[.?!:–]\W*$", last["t"]) or not same and re.search(r"[.?!:–]\W*$", last["t"])):
            out.append(t)
        else:
            out[-1] += " " + t
        last = l
    return repair("\n\n".join(out), fix)


def repair(text: str, fix) -> str:
    for a, b in fix:
        text, n = re.subn(a, lambda m: m.expand(b) if "\\" in b else b, text, flags=re.S)
        if n != 1:
            print(f"fix: {n} places for {a[:60]!r}")
    # a question's (i), (ii) and wrapped lines stay with it
    return re.sub(r"(# QUESTIONS\n\n)(.*?)(?=\n\n# |\Z)", lambda m: m[1] + re.sub(r"\n\n(?!\d{1,2}\. )", " ", m[2]) + "\n\n", text, flags=re.S)


def chapter(text: str) -> dict:
    lesson, exercises = library.split_exercises(text)
    return {"lang": "hi" if len(re.findall(r"[\u0900-\u097F]", text)) > .4 * len(re.findall(r"\w", text)) else "en", "sections": library.split_sections(pipeline.split_paragraphs(lesson)), "exercises": exercises}


def main(pdf: str, folder: str, id: str = "", key: str = "") -> None:
    fix = {}
    if (f := Path(folder) / "fix.py").exists():
        exec(f.read_text(encoding="utf-8"), fix)
    ch = chapter(markdown(pdf, re.sub(r"^\d+\s+", "", Path(pdf).stem), fix.get("FIX", ())))
    for k, s in enumerate(ch["sections"]):
        print(f"=== {k} | {s['title']} | {s['lines']}")
        i = f = 0
        for p in s["paras"]:
            for x in p:
                fx = pipeline.fixed(x)
                i, f = i + (not fx), f + bool(fx and "formula" in fx)
                print("H " + x if x.startswith("# ") else f"F{f} {x}" if fx else f"{i:2} {x}")
    print("=== exercises")
    for i, q in enumerate(ch["exercises"], 1):
        print(i, q)
    if id:
        at = library.folder(id) / key
        at.mkdir(exist_ok=True)
        library.write(at / "figures.json", {})
        library.write(at / "chapter.json", ch)


if __name__ == "__main__":
    main(*sys.argv[1:5])

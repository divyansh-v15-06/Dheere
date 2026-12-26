"""Make a public chapter from a lesson in our own words: python -m tools.open_lesson data/lessons/electricity.txt

The lesson starts with "key: value" lines. Then come blocks with an empty line between them:
  "# English | हिंदी | mixed | simple English"   a heading
  "$ V = IR"                                      a formula
  four lines: textbook English, Hindi with science terms in English, half English, simple English with {word|मतलब}
Cards and drawings (":: idea", ":: draw ohm") and the W, Q and I lines work as in tools/stored.py. S, A and G are the sample
spoken answer, the same answer in exam English, and what it got right. Every line must pass the checks Sarvam's lines pass.
"""
import json, re, sys
from pathlib import Path

from tools.stored import build


def lesson(text: str) -> tuple[dict, list[str]]:
    head, body = text.strip().split("\n\n", 1)
    about, paras, blocks, last, sample = dict(l.split(": ", 1) for l in head.splitlines()), [], [], [], {}
    for b in re.split(r"\n\s*\n", body):
        rows = [r.strip() for r in b.splitlines() if r.strip()]
        if re.match(r"[WQISAG]: ", rows[0]):
            sample = {r[0]: r[3:] for r in rows if r[0] in "SAG"}
            last += [r for r in rows if r[0] not in "SAG"]
            continue
        cards = [r for r in rows if r.startswith("::")]
        for r in (r for r in rows if r not in cards):
            if r.startswith("# "):
                name, *three = (x.strip() for x in r[2:].split("|"))
                paras.append(["# " + name])
                last.append(f"H: {name} | {' | '.join(three)}")
        own = [r for r in rows if r not in cards and not r.startswith("# ")]
        if own and own[0].startswith("$ "):
            paras.append([own[0][2:]])
        elif own:
            paras.append([own[0]])
            blocks.append("\n".join(cards + own[1:]))
            continue
        if cards and cards != [":: text"]:
            blocks.append("\n".join(cards) + "\n")
    merged = []  # cards that stood alone belong to the next line
    for b in blocks:
        if merged and all(r.startswith("::") for r in merged[-1].split("\n") if r):
            merged[-1] = merged[-1].strip() + "\n" + b
        else:
            merged.append(b)
    page, wrong = build({"paras": paras}, "\n\n".join(m.strip() for m in merged) + "\n\n" + "\n".join(last), {})
    if page:
        page = about | {k: v for k, v in page.items() if k != "author"} | {"dressed": True}
        page.pop("terms")
        page.pop("source")
        if sample:
            page["question"]["sample"] = {"said": sample["S"], "exam_english": sample["A"], "got": [g.strip() for g in sample["G"].split(";")], "missed": [], "fix": ""}
    return page, wrong


if __name__ == "__main__":
    page, wrong = lesson(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print("\n".join(wrong) or f"{sum('levels' in s for p in page['paragraphs'] for s in p)} lines, no faults")
    if not wrong:
        Path(f"data/chapters/{page['id']}.json").write_text(json.dumps(page, ensure_ascii=False, indent=1), encoding="utf-8")

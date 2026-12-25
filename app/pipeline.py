"""PDF or text -> a chapter file with five levels for every sentence.

  python -m app.pipeline page.txt  --id heat --title "Heat"
  python -m app.pipeline book.pdf  --id heat --title "Heat" --pages 3-6
"""
import argparse, io, json, re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import checks, prompts, sarvam

OUT = Path("data/chapters")
THRESHOLD = 0.8  # tune this on sentences you have marked by hand


def split_paragraphs(text: str) -> list[list[str]]:
    paras = []
    for block in re.split(r"\n\s*\n", text):
        block = " ".join(l.strip() for l in block.splitlines() if l.strip())
        if len(block.split()) < 3 or block.startswith(("#", "|", "!", "<")):
            continue  # headings, tables and images are skipped in this version
        block = re.sub(r"\b(e\.g|i\.e|Fig|Eq|Dr|vs|etc)\.", lambda m: m[0].replace(".", "\u0001"), block)
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])", block)
        paras.append([p.replace("\u0001", ".") for p in parts])
    return paras


def is_formula(s: str) -> bool:
    return "=" in s and len(re.findall(r"[A-Za-z]{3,}", s)) <= 2


def rewrite(original: str) -> dict:
    """Five levels for one sentence. A level that fails its checks falls back to the original."""
    if is_formula(original):
        return {"formula": original}
    ask, best = f"Sentence:\n{original}", None
    for attempt in range(2):
        try:
            r = sarvam.chat_json(prompts.REWRITE, ask)
            v = {k: str(r[k]) for k in ("l1", "l2", "l3")}
        except (KeyError, ValueError):
            ask += "\n\nReply with valid JSON containing l1, l2, l3 and words."
            continue
        bad = {k: p for k, t in v.items() if (p := checks.problems(original, t))}
        scores = sarvam.same_meaning(original, {k: checks.strip_gloss(t) for k, t in v.items()})
        for k, s in scores.items():
            if s < THRESHOLD:
                bad.setdefault(k, []).append(f"meaning may differ ({s:.2f})")
        if best is None or len(bad) < len(best[1]):
            best = (v, bad, scores, r.get("words", []))
        if not bad:
            break
        ask = f"Sentence:\n{original}\n\nYour last try had problems, fix them: {json.dumps(bad, ensure_ascii=False)}"
    if best is None:
        return {"levels": [original] * 5, "words": [], "flags": {"all": ["no usable reply"]}}
    v, bad, scores, words = best
    l1, l2, l3 = (original if k in bad else v[k] for k in ("l1", "l2", "l3"))
    words = [w for w in words if isinstance(w, dict) and w.get("hi") and str(w.get("word", "")) in original]
    return {"levels": [l1, l2, l3, checks.strip_gloss(l3), original],
            "words": words, "scores": scores, **({"flags": bad} if bad else {})}


def read(path: Path, pages: str | None) -> str:
    if path.suffix.lower() != ".pdf":
        return path.read_text(encoding="utf-8")
    from pypdf import PdfReader, PdfWriter
    pdf = PdfReader(path)
    first, last = (map(int, pages.split("-")) if pages else (1, len(pdf.pages)))
    out = []
    for start in range(first - 1, last, 10):  # ten pages per job stays inside every documented limit
        w, buf = PdfWriter(), io.BytesIO()
        for p in pdf.pages[start:min(start + 10, last)]:
            w.add_page(p)
        w.write(buf)
        out.append(sarvam.read_pdf(buf.getvalue()))
    return "\n\n".join(out)


def build(text: str, id: str, title: str) -> dict:
    paras = split_paragraphs(text)
    flat = [s for p in paras for s in p]
    with ThreadPoolExecutor(4) as pool:
        done = iter(list(pool.map(rewrite, flat)))
    out, glossary = [], {}
    for p in paras:
        out.append([next(done) for _ in p])
        for s in out[-1]:
            for w in s.pop("words", []):
                glossary[w["word"]] = w["hi"]
            for word, hi in checks.GLOSS.findall((s.get("levels") or [""] * 3)[2]):
                glossary.setdefault(word, hi)
    return {"id": id, "title": title, "paragraphs": out, "glossary": glossary, "recall": [], "question": None}


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("path", type=Path); a.add_argument("--id", required=True)
    a.add_argument("--title", required=True); a.add_argument("--pages")
    a = a.parse_args()
    if not re.fullmatch(r"[a-z0-9-]+", a.id):
        raise SystemExit("--id may use only a-z, 0-9 and -")
    if not sarvam.live():
        raise SystemExit("Add SARVAM_API_KEY to .env first")
    chapter = build(read(a.path, a.pages), a.id, a.title)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{a.id}.json").write_text(json.dumps(chapter, ensure_ascii=False, indent=1), encoding="utf-8")
    sents = [s for p in chapter["paragraphs"] for s in p]
    flagged = [s for s in sents if "flags" in s]
    print(f"{len(sents)} sentences, {len(flagged)} with a level replaced by the original")
    for s in flagged:
        print("-", s["levels"][4][:80], json.dumps(s["flags"], ensure_ascii=False))

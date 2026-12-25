"""PDF or text -> a chapter file with five levels for every sentence.

  python -m app.pipeline page.txt  --id heat --title "Heat"
  python -m app.pipeline book.pdf  --id heat --title "Heat" --pages 3-6
  python -m app.pipeline page.txt  --id gharshan --title "Friction" --title-hi "घर्षण" --hindi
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
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])|(?<=।)\s+", block)
        paras.append([p.replace("\u0001", ".") for p in parts])
    return paras


def is_formula(s: str) -> bool:
    return "=" in s and len(re.findall(r"[A-Za-z]{3,}", s)) <= 2


def rewrite(original: str, hindi: bool = False) -> dict:
    """Five levels for one sentence. Each level must pass its checks or it is replaced.

    English book: l1, l2, l3, l3 without meanings, the book's sentence.
    Hindi book:   the book's sentence, l1, l2, l3, the same sentence in textbook English.
    """
    if is_formula(original):
        return {"formula": original}
    keys = ("l1", "l2", "l3", "en") if hindi else ("l1", "l2", "l3")
    first = ask = f"Sentence:\n{original}"
    good, stiff, scores, bad, extra = {}, {}, {}, {}, {}
    for _ in range(3):
        try:
            r = sarvam.chat_json(prompts.FROM_HINDI if hindi else prompts.REWRITE, ask)
            v = {k: str(r[k]) for k in keys if k not in good}
            v |= {k: checks.tidy_gloss(v[k]) for k in ("l3", "en") if k in v}
        except (KeyError, ValueError, TypeError):
            ask += f"\n\nReply with valid JSON containing {', '.join(keys)} and words."
            continue
        extra = {k: r.get(k) or extra.get(k, []) for k in ("words", "terms")}
        bad = {k: p for k, t in v.items()
               if (p := checks.problems(original, t) + checks.language_problems(t, k in ("l3", "en")))}
        plain = {k: checks.strip_gloss(t) for k, t in v.items() if k not in bad}
        judged = sarvam.same_meaning(original, plain) if plain else {}
        for k in plain:
            s = scores[k] = judged[k]
            if s < THRESHOLD:
                bad[k] = [f"meaning changed, something was added, or the Hindi grammar is broken ({s:.2f})"]
            elif k in ("l1", "l2") and (p := checks.bookish(v[k]) + (
                    ["almost the same as l1; use more English study words"]
                    if k == "l2" and checks.too_alike(v[k], good.get("l1") or v.get("l1", "")) else [])):
                bad[k], stiff[k] = p, v[k]
            else:
                good[k] = v[k]
        if len(good) == len(keys):
            break
        ask = f"{first}\n\nYour last try had problems, fix them: {json.dumps(bad, ensure_ascii=False)}"
    good = stiff | good
    bad = {k: p for k, p in bad.items() if k not in good}
    if not good:
        return {"levels": [original] * 5, "words": [], "flags": bad or {"all": ["no usable reply"]}}
    if hindi:
        en = good.get("en") or checks.strip_gloss(good.get("l3", original))
        l1 = good.get("l1", original)
        levels = [original, l1, good.get("l2", l1), good.get("l3", en), en]
    else:
        en = original
        l1, l2, l3 = (good.get(k, original) for k in keys)
        levels = [l1, l2, l3, checks.strip_gloss(l3), original]
    out = {"levels": levels, "scores": scores, "words": pairs(extra.get("words"), "word", en)}
    if hindi:
        out["terms"] = [t for t in pairs(extra.get("terms"), "hi", original, "en")
                        if re.search(r"[\u0900-\u097F]", t["hi"])
                        and str(t["en"]).lower().removesuffix("s") in en.lower()]  # the name this page really uses
    return out | ({"flags": bad} if bad else {})


def pairs(items, key: str, inside: str, other: str = "hi") -> list[dict]:
    """Keep only complete entries whose word really is in the sentence."""
    return [w for w in items or [] if isinstance(w, dict) and w.get(other) and w.get(key) and str(w[key]) in inside
            and str(w[key]).lower() not in checks.NO_GLOSS and not re.search(r"\d", str(w[key]))]


def read(path: Path, pages: str | None, language: str = "en-IN") -> str:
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
        out.append(sarvam.read_pdf(buf.getvalue(), language))
    return "\n\n".join(out)


def ask_question(passage: str) -> dict | None:
    ask, best, top = f"Passage:\n{passage}", None, 0.0
    for _ in range(3):
        try:
            q = sarvam.chat_json(prompts.QUESTION, ask)
            q = {"en": str(q["en"]), "hi": str(q["hi"])}
        except (KeyError, ValueError, TypeError):
            continue
        if bad := checks.language_problems(q["hi"], False):
            ask += f"\n\nFix hi: {'; '.join(bad)}"
            continue
        score = sarvam.answerable(passage, q["en"])
        if score > top:
            best, top = q, score
        if score >= 0.9:
            break
        ask += f"\n\nThe passage does not fully answer \"{q['en']}\". Ask about something it states directly."
    return best


def drop_invented(glossary: dict, out: list) -> dict:
    """Remove Hindi meanings that are not real words, from the word list and from the page."""
    hindi = list(dict.fromkeys(glossary.values()))
    if not hindi:
        return glossary
    try:
        r = sarvam.chat_json(prompts.REAL_WORDS, "\n".join(f"{i}. {h}" for i, h in enumerate(hindi, 1)))
    except ValueError:
        return glossary
    fake = {h for i, h in enumerate(hindi, 1) if "NOT A WORD" in str(r.get(str(i), "")).upper()}
    for s in (s for p in out for s in p if "levels" in s):
        s["levels"] = [checks.GLOSS.sub(lambda m: m[1] if m[2] in fake else m[0], l) for l in s["levels"]]
    return {w: h for w, h in glossary.items() if h not in fake}


def one_each(terms: dict) -> list[dict]:
    """सतह and सतहों are one term, not two."""
    seen, out = set(), []
    for hi, en in terms.items():
        k = en.lower().removesuffix("s")
        if k not in seen:
            seen.add(k)
            out.append({"hi": hi, "en": en})
    return out


def practice(sentences: list[dict], glossary: dict) -> tuple[list, list]:
    """Word check and recall quiz, made in plain code from hard words that are in the last level."""
    lines = [s["levels"][4] for s in sentences if "levels" in s]
    words = [(w, hi) for w, hi in glossary.items()
             if len(hi) < 22 and any(re.search(rf"\b{re.escape(w)}\b", l) for l in lines)]
    meanings, recall = list(dict.fromkeys(hi for _, hi in words)), []
    for i, (w, hi) in enumerate(words[:5]):
        k = meanings.index(hi)
        wrong = [m for m in meanings[k + 1:] + meanings[:k]][:2]
        if len(wrong) == 2:
            line = next(l for l in lines if re.search(rf"\b{re.escape(w)}\b", l))
            options = wrong[:i % 3] + [hi] + wrong[i % 3:]
            recall.append({"text": re.sub(rf"\b{re.escape(w)}\b", "___", line, count=1), "word": w,
                           "options": options, "answer": i % 3})
    return [w for w, _ in words[:8]], recall


def build(text: str, id: str, title: str, hindi: bool = False, title_hi: str | None = None) -> dict:
    paras = split_paragraphs(text)
    flat = [s for p in paras for s in p]
    with ThreadPoolExecutor(4) as pool:
        done = iter(list(pool.map(lambda s: rewrite(s, hindi), flat)))
    out, glossary, terms = [], {}, {}
    for p in paras:
        out.append([next(done) for _ in p])
        for s in out[-1]:
            for w in s.pop("words", []):
                glossary[w["word"]] = w["hi"]
            for t in s.pop("terms", []):
                terms.setdefault(t["hi"], t["en"])
            for word, hi in checks.GLOSS.findall((s.get("levels") or [""] * 4)[3 if hindi else 2]):
                glossary.setdefault(word, hi)
    sentences = [s for p in out for s in p]
    glossary = drop_invented(glossary, out)
    check, recall = practice(sentences, glossary)
    passage = " ".join(s.get("formula") or s["levels"][4] for s in sentences)
    return {"id": id, "title": title, **({"title_hi": title_hi} if title_hi else {}), "source": "hi" if hindi else "en",
            "paragraphs": out, "glossary": glossary, "terms": one_each(terms),
            "check": check, "recall": recall, "question": ask_question(passage)}


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("path", type=Path); a.add_argument("--id", required=True)
    a.add_argument("--title", required=True); a.add_argument("--pages")
    a.add_argument("--title-hi"); a.add_argument("--hindi", action="store_true", help="the book is in Hindi")
    a = a.parse_args()
    if not re.fullmatch(r"[a-z0-9-]+", a.id):
        raise SystemExit("--id may use only a-z, 0-9 and -")
    if not sarvam.live():
        raise SystemExit("Add SARVAM_API_KEY to .env first")
    chapter = build(read(a.path, a.pages, "hi-IN" if a.hindi else "en-IN"), a.id, a.title, a.hindi, a.title_hi)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{a.id}.json").write_text(json.dumps(chapter, ensure_ascii=False, indent=1), encoding="utf-8")
    sents = [s for p in chapter["paragraphs"] for s in p]
    flagged = [s for s in sents if "flags" in s]
    print(f"{len(sents)} sentences, {len(flagged)} with a level replaced by the original")
    for s in flagged:
        print("-", s["levels"][0 if a.hindi else 4][:80], json.dumps(s["flags"], ensure_ascii=False))

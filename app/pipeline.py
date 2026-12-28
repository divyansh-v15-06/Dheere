"""PDF or text -> a chapter file with five levels for every sentence.

  python -m app.pipeline page.txt  --id heat --title "Heat"
  python -m app.pipeline book.pdf  --id heat --title "Heat" --pages 3-6
  python -m app.pipeline page.txt  --id gharshan --title "Friction" --title-hi "घर्षण" --hindi
"""
import argparse, io, json, re, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import checks, prompts, sarvam

OUT = Path("data/chapters")
THRESHOLD = 0.8  # tune this on sentences you have marked by hand


GREEK = {"mu": "μ", "Delta": "Δ", "Sigma": "Σ", "sum": "Σ", "theta": "θ", "rho": "ρ", "lambda": "λ", "Omega": "Ω", "omega": "ω",
         "alpha": "α", "beta": "β", "pi": "π", "times": "×", "cdot": "·", "propto": "∝", "approx": "≈", "circ": "°", "to": "→", "rightarrow": "→",
         "leq": "≤", "le": "≤", "geq": "≥", "ge": "≥", "neq": "≠", "ne": "≠", "pm": "±", "therefore": "∴ ", "because": "∵ ", "infty": "∞", "Rightarrow": "⇒", "phi": "φ", "epsilon": "ε", "tau": "τ", "gamma": "γ", "eta": "η", "sigma": "σ"}
MARK = re.compile(r"^(?:[•▪◦*+-]|\(?\d{1,2}[.)]|\(?[a-zA-Z][.)]|\([ivx]+\))\s+(?=\S)")


UP, DOWN = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"), str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
LETTERS = str.maketrans("ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ", "aehijklmnoprstuvx")


def readable(x: str) -> str:
    """One LaTeX formula -> what a student would write in a notebook."""
    x = re.sub(r"\\\\|\\[()\[\]]", " ", x)  # line breaks and \\( \\) marks
    x = re.sub(r"\\d?tfrac|\\dfrac", r"\\frac", x)
    x = re.sub(r"\^\s*\{?\s*(?:\\circ|[○∘])\s*\}?", "°", x)
    x = re.sub(r"\\tag\s*\*?\{([^{}]*)\}", lambda m: f"  ({m[1].strip('() ')})", x)
    x = re.sub(r"\\(" + "|".join(sorted(GREEK, key=len, reverse=True)) + r")(?![A-Za-z])\s*", lambda g: GREEK[g[1]], x)
    x = re.sub(r"\\(sin|cos|tan|cot|sec|log|ln|max|min|lim)(?![A-Za-z])\s*", r" \1 ", x)
    x = re.sub(r"\\vec\s*(?:\{\s*(\w+)\s*\}|(\w))", lambda v: v[1] or v[2], x)  # many phones cannot draw the arrow
    x = re.sub(r"\\(?:begin|end)\s*\{\w+\*?\}|\\[,;:! ]|\\q?quad|\\left|\\right|\$", " ", x)
    part = lambda s: f"({s.strip()})" if re.search(r"[\s·×+/]", s.strip()) else s.strip()
    for _ in range(6):  # braces inside braces: the inner ones first
        before = x
        x = re.sub(r"\\(?:text|mathrm|mathbf|mathit|operatorname|hat|bar|overline)\s*\{([^{}]*)\}", r"\1", x)
        x = re.sub(r"\^\s*(?:\{\s*([-−]?\d+)\s*\}|(\d))", lambda n: (n[1] or n[2]).replace("−", "-").translate(UP), x)
        x = re.sub(r"\^\s*\{([^{}]*)\}", lambda n: f"^({n[1].strip()})", x)
        x = re.sub(r"_\s*(?:\{\s*(\d+)\s*\}|(\d))", lambda n: (n[1] or n[2]).translate(DOWN), x)
        x = re.sub(r"_\s*\{\s*([^{}\s]+)\s*\}", r"_\1", x)
        x = re.sub(r"\\sqrt\s*\{([^{}]*)\}", lambda s: "√" + part(s[1]), x)
        x = re.sub(r"\\frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}", lambda f: f" {part(f[1])}/{part(f[2])}", x)
        if x == before:
            break
    x = re.sub(r"\\([A-Za-z]+)", r"\1", re.sub(r"[{}&]", " ", x))
    x = re.sub(r"\s*([·×=≈≤≥≠])\s*", lambda o: o[1] if o[1] == "·" else f" {o[1]} ", x)
    return re.sub(r"\(\s+", "(", re.sub(r"\s+\)", ")", re.sub(r"\s+", " ", x))).strip()


def plain_math(s: str) -> str:
    s = re.sub(r"\\\((.+?)\\\)|\\\[(.+?)\\\]", lambda m: readable(m[1] or m[2]), s, flags=re.S)
    s = re.sub(r"\$\$(.+?)\$\$|\$(.+?)\$", lambda m: readable(m[1] or m[2]), s, flags=re.S)
    s = re.sub(r"\s*\^[○∘]", "°", s)
    s = readable(s) if re.search(r"\\[A-Za-z]{2,}", s) else s
    return re.sub(r"\^(-?\d+)", lambda n: n[1].translate(UP), s).translate(LETTERS).replace("\u20d7", "")


LONG = re.compile(r"\b(?!(?:sin|cos|tan|max|min)\b)[A-Za-z]{3,}")


def equations(block: str) -> list[str] | None:
    """The lines of a displayed equation, or None when the block is ordinary writing."""
    if "\\" not in block and "$$" not in block and not re.fullmatch(r"\$+[^$]+\$+[,.]?", block.strip()):
        return None
    lines = [readable(l) for l in re.split(r"\$\$|\\\\", block)]
    lines = [l for l in lines if l]
    return lines if lines and all(len(LONG.findall(l)) <= 3 and "।" not in l for l in lines) else None


FIGURE = re.compile(r"\s*[(\[](?:देखिए |देखें |see )?(?:चित्र|Figs?\.?|Figure)\s*\d[\d.]*\s*(?:\(\w\)|\w)?(?:\s*देखिए)?[)\]]", re.I)  # figures are not shown
DRAWN = re.compile(r"(?:चित्र|Fig(?:ure)?\.?)\s*\d+\.\d+\s+(?!में|से|के|की|का|को|shows?\b|is\b|illustrates?\b)|\**(?:चित्र|Fig(?:ure)?\.?)\s*\d[\d.]*\s*(?:\(\w\))?\**$|\*(?:चित्र|Fig(?:ure)?\.?)\s*\d|\*?(?:This|The) (?:image|picture|diagram)\b|\*(?:यह|इस) (?:छवि|चित्र)|\*चित्र में")
OPENING = re.compile(r"\*{0,2}((?:उदाहरण|Example)\s\d+(?:\.\d+)?|हल(?!\s*(?:कर|हो|निकाल|की\b|के\b|का\b|को\b|में\b|से\b|है))|Solution|Answer)\*{0,2}\s*[:.\-]?\*{0,2}\s+(?=\S)")


def split_paragraphs(text: str) -> list[list[str]]:
    """Text or Document AI Markdown -> paragraphs of sentences. A heading is a paragraph of its own: ["# Friction"]."""
    paras, picture, listing, joined = [], False, False, False
    figures = []
    for block in re.split(r"\n\s*\n", text):
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        block = " ".join(lines)
        if m := re.fullmatch(r"⟦(\d+)⟧", block):
            figures.append((len(paras), m[0]))
            continue
        if block.startswith("!["):
            picture = True  # Document AI describes the picture next, in *italics*: not the book's words
            continue
        if picture:
            if picture == "open" or re.match(r"\*[^*\s]", block):
                picture = True if re.search(r"[^*\s]\*$", block) else "open"
                continue
            picture = False
        if DRAWN.match(block):
            continue
        if not block or block.startswith(("|", "<")) or re.fullmatch(r"[-*_ ]{3,}|[\d\W_]+", block) and "=" not in block:
            continue  # tables, page breaks and page numbers
        if h := re.fullmatch(r"#+\s+(.+)|\*\*([^*]+)\*\*", block):
            head = "# " + plain_math((h[1] or h[2]).strip(" *:"))
            if not paras or paras[-1] != [head]:
                paras.append([head])
            listing = False
            continue
        if label := re.fullmatch(r"\*{0,2}((?:Step|Example|Exercise|चरण|उदाहरण) ?\d+(?:\.\d+)?|Answer|Solution|Question|हल|उत्तर|प्रश्न)\s*[:.]?\*{0,2}", block):
            paras.append(["# " + label[1]])
            listing = False
            continue
        if (start := OPENING.match(block)) and not equations(block):
            paras.append(["# " + start[1]])  # "Example 4.6 A body..." and "Solution The..."
            listing, block = False, block[start.end():]
            lines[0] = lines[0][start.end():] or block
        if maths := equations(block):
            if not paras or paras[-1] != maths:
                paras.append(maths)
            listing = False
            continue
        items = MARK.match(lines[0])
        parts = []
        for piece in (lines if items else [block]):
            clean = FIGURE.sub("", plain_math(re.sub(r"(?<!\w)(\*\*|\*|__|_)(?=\S)(.+?)(?<=\S)\1(?!\w)", r"\2", MARK.sub("", piece))))
            if items and parts and not MARK.match(piece):
                parts[-1] += " " + clean  # a list item that runs over two lines
            else:
                parts.append(clean)
        if not items and len(parts[0].split()) < 3 and "=" not in parts[0]:
            continue
        sentences = []
        for part in parts:
            part = re.sub(r"\b(e\.g|i\.e|Figs?|Eqs?|Dr|vs|etc(?=\.\s+[a-z]))\.", lambda m: m[0].replace(".", "\u0001"), part)
            for s in re.split(r"(?:(?<=[.!?])|(?<=[.!?][)\"”]))\s+(?=[A-Z(\"“])|(?<=।)\s+|(?<=[?!])\s+(?=[\u0900-\u097F])", part):
                s = s.replace("\u0001", ".").strip()
                if sentences and len(s.split()) < 3 and not items and "=" not in s:
                    sentences[-1] += " " + s  # "Why?" means nothing alone
                elif s:
                    sentences.append(s)
        if items and paras and not paras[-1][0].startswith("# ") and not re.search(r"[.!?।]$", paras[-1][-1]) and all(
                len(s.split()) < 9 and not re.search(r"[.!?।]$", s) for s in sentences):
            paras[-1][-1] = paras[-1][-1].rstrip(" :") + (", " if joined else ": ") + ", ".join(s.rstrip(",;") for s in sentences)
            listing, joined = False, True
            continue
        joined = False
        last = paras[-1] if paras and not paras[-1][0].startswith("# ") else None
        if last and not re.search(r"[.!?:।…\"”)]$", last[-1]) and not is_formula(last[-1]) and (re.match(r"[a-z+\-−\d(]", sentences[0]) or
                re.match(r"[\u0900-\u097F]", sentences[0]) and len(last[-1].split()) > 3) and not items and not listing and not is_formula(sentences[0]):
            last[-1] += " " + sentences[0]  # the sentence was cut by a column or a page
            last += sentences[1:]
        elif last and items and listing:
            last += sentences
        else:
            paras.append(sentences)
        listing = bool(items)
    while paras and paras[-1][0].startswith("# "):
        paras.pop()
    for at, mark in reversed(figures):
        while 0 < at < len(paras) and paras[at - 1][0].startswith("# "):
            at += 1  # never between a heading and its first line
        paras.insert(min(at, len(paras)), [mark])
    return paras


def is_formula(s: str) -> bool:
    words = LONG.findall(s)
    hindi = re.findall(r"(?<![_\u0900-\u097F])[\u0900-\u097F]{2,}", s)
    if re.search(r"→|⟶", s) and not re.search(r"[.?!।]$", s) and len(re.sub(r"\([^)]*\)|\[[^\]]*\]", "", s).split()) < 20:
        return True  # a chemical equation, in symbols or in words
    return any(c in s for c in "=≈∝≤≥") and len(words) <= 2 and (not hindi or len(hindi) < 3 and "।" not in s and len(s) > 4 * len(" ".join(hindi)))


def fixed(s: str) -> dict | None:
    """Headings and formulas are shown as they are."""
    if s.startswith("# "):
        return {"heading": s[2:]}
    if s.startswith("⟦"):
        return {"figure": int(s[1:-1])}
    if is_reaction(s):
        return {"formula": re.sub(r"\\?(?:long)?rightarrow|-{1,}>|—+>", "→", s).rstrip(" ,.*")}
    return {"formula": s.rstrip(" ,.")} if is_formula(s) else None


def is_reaction(s: str) -> bool:
    """A chemical equation on its own line: only formulas, with a plus or an arrow between them."""
    t = re.sub(r"\\?(?:long)?rightarrow", "→", s)
    return bool(re.search(r"\s\+\s*\S|\+\s|→|->|—>", t) and re.search(r"[A-Z][a-z]?[₀-₉\d(]", t)) and not re.search(r"[\u0900-\u097F]|\b[A-Za-z]?[a-z]{3,}\b", t)


def rewrite_paragraph(book: list[str]) -> list[dict]:
    """English book: five levels for every sentence of one paragraph.

    First natural Hindi for the whole paragraph, then the same Hindi with more English in it, then simple English.
    Each line must pass its checks. Lines that fail are asked for again; good ones are kept.
    """
    lines = {n: s for n, s in enumerate(book, 1) if not fixed(s)}
    good, stiff, scores, bad = ({n: {} for n in lines} for _ in range(4))
    try:
        words = sarvam.chat_json(prompts.HARD_WORDS, " ".join(lines.values())).get("words") if lines else []
    except ValueError:
        words = []
    for _ in range(3):
        fresh = {n: {} for n in lines}
        for key, prompt in (("l1", prompts.HINDI), ("l2", prompts.MIXED), ("l3", prompts.SIMPLE)):
            todo = [n for n in lines if key not in good[n]]
            if not todo:
                continue
            ask = []
            for i, n in enumerate(todo, 1):  # always numbered from 1: Sarvam numbers its reply that way, whatever it was given
                hindi = good[n].get("l1") or fresh[n].get("l1")
                ask.append(f"{i}. {lines[n]}" + (f" => {hindi}" if key == "l2" and hindi else "")
                           + (f"\n   Your last try had a problem: {'; '.join(bad[n][key])}" if key in bad[n] else ""))
            text = "\n".join(ask)
            if len(todo) < len(lines):
                text = f"The whole paragraph, only so you understand it:\n{' '.join(book)}\n\nRewrite only these lines:\n{text}"
            try:
                reply = sarvam.chat_json(prompt, text, effort="medium" if key == "l1" else "low")
            except (ValueError, TypeError):
                continue
            for i, n in enumerate(todo, 1):
                if isinstance(v := reply.get(str(i)), str):
                    fresh[n][key] = checks.tidy_gloss(v) if key == "l3" else checks.plain(v.split("=>")[-1].strip())
        ready = {}
        for n, v in fresh.items():
            bad[n] = {k: ["no reply for this line"] for k in ("l1", "l2", "l3") if k not in good[n] and k not in v}
            bad[n] |= {k: p for k, s in v.items() if (p := checks.problems(lines[n], s) + checks.language_problems(s, k == "l3") + (checks.lost_words(lines[n], s) if k == "l3" else []))}
            ready[n] = {k: checks.strip_gloss(s) for k, s in v.items() if k not in bad[n]}
        with ThreadPoolExecutor(4, initializer=sarvam.join, initargs=sarvam.using()) as pool:  # Prism judges the lines side by side
            marks = dict(zip(ready, pool.map(lambda n: sarvam.same_meaning(lines[n], ready[n]) if ready[n] else {}, ready)))
        for n, v in fresh.items():
            judged = marks[n]
            for k in ready[n]:
                scores[n][k] = judged[k]
                soft = checks.bookish(v[k]) if k != "l3" else []
                soft += checks.lazy_hindi(lines[n], v[k]) if k == "l1" else []
                if k == "l3" and checks.not_simpler(lines[n], v[k]):
                    soft.append("this is still the book's long sentence; break it into short sentences with easy words")
                if k == "l2" and checks.too_alike(v[k], good[n].get("l1") or v.get("l1", "")):
                    soft.append("this is almost the same as the Hindi version; use more of the book's English study words")
                if k == "l2" and checks.drifted(good[n].get("l1") or v.get("l1") or v[k], v[k]):
                    soft.append("this became a different sentence; keep the Hindi version and only change some words")
                if judged[k] < THRESHOLD:
                    bad[n][k] = [f"meaning changed, something was added, or the grammar is broken ({judged[k]:.2f})"]
                elif soft:
                    bad[n][k], stiff[n][k] = soft, v[k]
                else:
                    good[n][k] = v[k]
        if all(len(g) == 3 for g in good.values()):
            break
    out = []
    for n, s in enumerate(book, 1):
        if f := fixed(s):
            out.append(f)
            continue
        have = stiff[n] | good[n]
        l1 = have.get("l1") or have.get("l2") or s  # a student who needs Hindi should not meet English here
        l3 = have.get("l3", s)
        flags = {k: p for k, p in bad[n].items() if k not in have}
        out.append({"levels": [l1, have.get("l2") or l1, l3, checks.strip_gloss(l3), s], "scores": scores[n],
                    "words": pairs(checks.tidy_words(words), "word", s)} | ({"flags": flags} if flags else {}))
    return out


LETTER = re.compile(r"[\u0900-\u097F]{1,2}\s*[.)]")  # "अ." left alone by the reader
TITLED = re.compile(r"(\d{1,2}\.\s+)?([\u0900-\u097F][\u0900-\u097F\s,–-]{2,60}?)\s*\(([A-Z][A-Za-z ,'–-]{3,60})\)\s*[:।]?")  # "प्रकाश के अपवर्तन (Refraction of light)"
SEE = re.compile(r"\(?\s*(समीकरण|आकृति|चित्र|सारणी|तालिका)\s*(\d+(?:\.\d+)*)\s*(?:देखिए|देखिये|देखें|देखो)\s*\)?\s*[।.]?")  # "(समीकरण 1 देखिए)"
SEEN = {"समीकरण": "equation", "आकृति": "figure", "चित्र": "figure", "सारणी": "table", "तालिका": "table"}
ORDERS = {"लिखिए": ("लिखो", "Write"), "बताइए": ("बताओ", "Tell"), "समझाइए": ("समझाओ", "Explain"), "चर्चा कीजिए": ("चर्चा करो", "Discuss"), "वर्णन कीजिए": ("वर्णन करो", "Describe")}  # a one-word order the reader cut off from its question
ORDER = re.compile(rf"({'|'.join(ORDERS)})\s*[।.]?")
WHY = re.compile(r"(?:ऐसा|यह) (क्यों|कैसे) होता हैं?\s*[?।]?")


def known_line(s: str) -> dict | None:
    """Lines that need no model: a title the book has already named in English, and the short question every activity ends with."""
    if (m := TITLED.fullmatch(s.strip())) and not re.search(r"(?:है|हैं|हो|करो|कीजिए)$", m[2].strip()):
        en = (m[1] or "") + m[3]
        return {"levels": [s, s, en, en, en], "words": [], "terms": []}
    if LETTER.fullmatch(s.strip()):
        return {"levels": [s] * 5, "words": [], "terms": []}
    if m := SEE.fullmatch(s.strip()):
        en = SEEN[m[1]]
        return {"levels": [s, f"({m[1]} {m[2]} देखो)", f"({en} {m[2]} देखो)", f"(See {en} {m[2]}.)", f"(See {en} {m[2]}.)"], "words": [], "terms": []}
    if m := ORDER.fullmatch(s.strip()):
        hi, en = ORDERS[m[1]]
        return {"levels": [s, f"{hi}।", f"{hi}।", f"{{{en}|{hi}}}.", f"{en}."], "words": [], "terms": []}
    if m := WHY.fullmatch(s.strip()):
        ask = {"क्यों": "Why", "कैसे": "How"}[m[1]]
        return {"levels": [s, f"ऐसा {m[1]} होता है?", f"ऐसा {m[1]} happen होता है?", f"{ask} does this {{happen|होता है}}?", f"{ask} does this happen?"], "words": [], "terms": []}
    return None


def rewrite_hindi(original: str, before: str = "", about: str = "") -> dict:
    """Hindi book: its own sentence, two steps with more English, simple English, then textbook English."""
    if f := fixed(original):
        return f
    if f := known_line(original):
        return f
    if checks.is_label(original) and (m := re.fullmatch(r"(.*\S)\s*\([\u0900-\u097F\s]+\)", original.strip())):  # a second Hindi name for the same thing
        r = rewrite_hindi(m[1], before, about)
        return r | {"levels": [original, *r["levels"][1:]]}
    keys = ("l1", "l2", "l3", "en")
    # The sentence comes first: given the other way round, the line before it was often rewritten instead.
    first = ask = f"Sentence:\n{original}" + (f"\n\n(The line before it on the page was: {before} Keep words like यह, वे and इसे as they are. Put nothing from that line into your reply.)" if before else "")
    if names := [f"{hi} = {en}" for hi, en in checks.names_in(original).items()] + checks.notes_in(original):
        first = ask = f"In this book: {', '.join(names)}.\n\n{ask}"
    if checks.is_label(original):
        first = ask = f"{ask}\n\nThis is a label under a picture, not a sentence. Keep every level a short name of the same thing: no verb, nothing explained."
    if about:
        first = ask = f"Chapter: {about}\n{ask}"
    good, stiff, scores, bad, extra = {}, {}, {}, {}, {}
    for turn in range(3):
        try:
            r = sarvam.chat_json(prompts.FROM_HINDI, ask, room=900 + 6 * len(original))
            v = {k: r[k] for k in keys if k not in good and isinstance(r.get(k), str)}  # part of a reply is still worth keeping
            v |= {k: checks.tidy_gloss(v[k]) for k in ("l3", "en") if k in v} | {k: checks.plain(v[k]) for k in ("l1", "l2") if k in v}
            v = {k: checks.counted(original, t) for k, t in v.items()}
        except (AttributeError, ValueError, TypeError):
            v = {}
        if not v:
            ask += f"\n\nReply with valid JSON containing {', '.join(keys)} and words."
            continue
        extra = {k: r.get(k) or extra.get(k, []) for k in ("words", "terms")}
        bad = {k: ["no reply for this one"] for k in keys if k not in good and k not in v} | {k: p for k, t in v.items()
               if (p := checks.problems(original, t) + checks.language_problems(t, k in ("l3", "en")) + checks.wrong_names(original, t))}
        plain = {k: checks.strip_gloss(t) for k, t in v.items() if k not in bad}
        judged = sarvam.same_meaning(original, plain) if plain else {}
        for k in plain:
            s = scores[k] = judged[k]
            if s < THRESHOLD:
                bad[k] = [f"meaning changed, something was added, or the Hindi grammar is broken ({s:.2f})"]
            elif k in ("l1", "l2") and (p := checks.bookish(v[k])):
                bad[k], stiff[k] = p, v[k]
            else:
                good[k] = v[k]
        if len(good) == len(keys) or turn and len(stiff | good) == len(keys):  # a line that is only stiff gets one more try, not two
            break
        ask = f"{first}\n\nYour last try had problems, fix them: {json.dumps(bad, ensure_ascii=False)}"
    good = stiff | good
    bad = {k: p for k, p in bad.items() if k not in good}
    if not good:
        easy = checks.mix(original, checks.names_in(original))
        return {"levels": [original, easy, easy, original, original], "words": [], "flags": bad or {"all": ["no usable reply"]}}
    en = good.get("en") or checks.strip_gloss(good.get("l3", original))
    known = {t["hi"]: str(t["en"]) for t in pairs(extra.get("terms"), "hi", original, "en") if str(t["en"]).isascii() and str(t["en"]).lower() in en.lower()}
    l1 = good.get("l1") or checks.mix(original, checks.names_in(original) | known)
    out = {"levels": [original, l1, good.get("l2", l1), good.get("l3", en), en], "scores": scores,
           "words": pairs(extra.get("words"), "word", en),
           "terms": [t for t in pairs(extra.get("terms"), "hi", original, "en") if re.search(r"[\u0900-\u097F]", t["hi"])
                     and str(t["en"]).lower().removesuffix("s") in en.lower()]}  # the name this page really uses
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
    return sorted(out, key=lambda t: not checks.names_in(t["hi"]))  # science first, then everyday words


def practice(sentences: list[dict], glossary: dict) -> tuple[list, list]:
    """Word check and recall quiz, made in plain code: one hard word a line, from all over the chapter."""
    lines = [s["levels"][4] for s in sentences if "levels" in s]
    has = lambda w, l: re.search(rf"\b{re.escape(w)}\b", l)
    useful = {w: hi for w, hi in glossary.items() if len(hi) < 22 and len(w.split()) < 3 and any(has(w, l) for l in lines)}
    found, used = [], set()
    for l in lines:
        here = [w for w in useful if has(w, l) and useful[w] not in used and not w.endswith("'s")]
        if here:
            w = max(here, key=len)  # longer words are usually the harder ones
            used.add(useful[w])
            found.append((w, useful[w], l))
    spread = lambda n: [found[i * len(found) // n] for i in range(n)] if len(found) > n else found
    meanings, recall = [hi for _, hi, _ in found] + [hi for hi in dict.fromkeys(useful.values()) if hi not in used], []
    for i, (w, hi, l) in enumerate(spread(5)):
        k = meanings.index(hi)
        wrong = (meanings[k + 1:] + meanings[:k])[:2]
        if len(wrong) == 2:
            recall.append({"text": re.sub(rf"\b{re.escape(w)}\b", "___", l, count=1), "word": w,
                           "options": wrong[:i % 3] + [hi] + wrong[i % 3:], "answer": i % 3})
    return [w for w, _, _ in spread(8)], recall


def correct(chapter: dict, fixes: dict) -> int:
    """Put the saved corrections over the generated lines: {"book's sentence": {"1": "...", "2": "..."}}."""
    done = 0
    for s in (s for p in chapter["paragraphs"] for s in p if s.get("levels") and s["levels"][0 if chapter["source"] == "hi" else 4] in fixes):
        for level, line in fixes[s["levels"][0 if chapter["source"] == "hi" else 4]].items():
            s["levels"][int(level) - 1] = line
            s.get("flags", {}).pop(f"l{level}", None)
            done += 1
        if not s.get("flags"):
            s.pop("flags", None)
        if chapter["source"] == "en":
            s["levels"][3] = checks.strip_gloss(s["levels"][2])
    return done


def build(text: str | list[list[str]], id: str, title: str, hindi: bool = False, title_hi: str | None = None, credit: dict | None = None,
          cache: Path | None = None, tell=None) -> dict:
    """Text, or paragraphs that are already split. cache keeps an uploaded book's results in its own folder. tell(n, of) is called as lines are finished."""
    paras = split_paragraphs(text) if isinstance(text, str) else text
    sarvam.use(cache)
    try:
        return _build(paras, id, title, hindi, title_hi, credit, cache, tell or (lambda n, of: None))
    finally:
        sarvam.use(None)


def groups(paras: list[list[str]], size: int = 8) -> list[list[str]]:
    """What is sent together: at most 8 lines. Very short paragraphs share a call, so a page needs fewer of them."""
    out = []
    for p in paras:
        for i in range(0, len(p), size):
            part = p[i:i + size]
            if out and len(out[-1]) + len(part) <= size and min(len(out[-1]), len(part)) < 4:
                out[-1] = out[-1] + part
            else:
                out.append(part)
    return out


def _build(paras, id, title, hindi, title_hi, credit, cache, tell) -> dict:
    of, n, lock = sum(not fixed(s) for p in paras for s in p), 0, threading.Lock()

    def counted(fn, lines, *rest):
        nonlocal n
        made = fn(lines, *rest)
        with lock:
            n += sum(not fixed(s) for s in ([lines] if isinstance(lines, str) else lines))
            tell(n, of)
        return made
    with ThreadPoolExecutor(12, initializer=sarvam.join, initargs=sarvam.using()) as pool:
        if hindi:
            flat = [s for p in paras for s in p]
            done = iter(list(pool.map(lambda s, b: counted(rewrite_hindi, s, "" if fixed(b) else b, title), flat, ["# ", *flat])))
        else:
            parts = groups(paras)
            done = (s for part in list(pool.map(lambda p: counted(rewrite_paragraph, p), parts)) for s in part)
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
    passage = " ".join(s.get("formula") or s["levels"][4] for s in sentences if "formula" in s or "levels" in s)
    return {"id": id, "title": title, **({"title_hi": title_hi} if title_hi else {}), "source": "hi" if hindi else "en", **({"credit": credit} if credit else {}),
            "paragraphs": out, "glossary": glossary, "terms": one_each(terms),
            "check": check, "recall": recall, "question": ask_question(passage)}


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("path", type=Path); a.add_argument("--id", required=True)
    a.add_argument("--title", required=True); a.add_argument("--pages")
    a.add_argument("--extract", type=Path, help="only save the text that was read, so a person can correct it first")
    a.add_argument("--title-hi"); a.add_argument("--credit", nargs=3, metavar=("BOOK", "URL", "LICENCE"), help="shown under the page")
    a.add_argument("--hindi", action="store_true", help="the book is in Hindi")
    a = a.parse_args()
    if not re.fullmatch(r"[a-z0-9-]+", a.id):
        raise SystemExit("--id may use only a-z, 0-9 and -")
    if not sarvam.live():
        raise SystemExit("Add SARVAM_API_KEY to .env first")
    if a.extract:
        a.extract.parent.mkdir(parents=True, exist_ok=True)
        text = re.sub(r"data:image/[^)]*", "", read(a.path, a.pages, "hi-IN" if a.hindi else "en-IN"))
        a.extract.write_text(text, encoding="utf-8")
        raise SystemExit(f"Saved {a.extract}. Correct it, then run the pipeline on that file.")
    chapter = build(read(a.path, a.pages, "hi-IN" if a.hindi else "en-IN"), a.id, a.title, a.hindi, a.title_hi,
                    dict(zip(("book", "url", "licence"), a.credit)) if a.credit else None)
    fixes = Path("data/corrections") / f"{a.id}.json"
    if fixes.exists():
        print(correct(chapter, json.loads(fixes.read_text(encoding="utf-8"))), "lines replaced from data/corrections")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{a.id}.json").write_text(json.dumps(chapter, ensure_ascii=False, indent=1), encoding="utf-8")
    sents = [s for p in chapter["paragraphs"] for s in p if "levels" in s]
    flagged = [s for s in sents if "flags" in s]
    print(f"{len(sents)} sentences, {len(flagged)} with a level replaced by the original")
    for s in flagged:
        print("-", s["levels"][0 if a.hindi else 4][:80], json.dumps(s["flags"], ensure_ascii=False))

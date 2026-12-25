"""Plain-code checks that run before any model is asked to judge a rewrite."""
import re
from difflib import SequenceMatcher

GLOSS = re.compile(r"\{([^{}|]+)\|([^{}|]+)\}")
_DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_NEG_EN = re.compile(r"\b(?:not|no|never|cannot|without|neither|nor)\b|n't\b", re.I)
_NEG_HI = re.compile(r"(?<![\u0900-\u0963])(?:नहीं|न|ना|मत|बिना)(?![\u0900-\u0963])")


def strip_gloss(text: str) -> str:
    """'atoms {vibrate|हिलना}' -> 'atoms vibrate'"""
    return GLOSS.sub(r"\1", text)


def numbers(text: str) -> set[str]:
    text = text.translate(_DEV_DIGITS)
    return {n.replace(",", "") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}


def symbols(text: str) -> set[str]:
    return set(re.findall(r"[\u0370-\u03FF\u2126=×÷√∝²³°%₹]", text.replace("\u2126", "Ω")))


def has_negation(text: str) -> bool:
    return bool(_NEG_EN.search(text) or _NEG_HI.search(text))


def problems(original: str, version: str) -> list[str]:
    """What the version changed that it must not change. Empty list means it passed."""
    version = strip_gloss(version)
    out = []
    if not version.strip():
        return ["empty"]
    if numbers(original) != numbers(version):
        out.append(f"numbers changed: {sorted(numbers(original))} -> {sorted(numbers(version))}")
    missing = symbols(original) - symbols(version)
    if missing:
        out.append(f"symbols lost: {' '.join(sorted(missing))}")
    if has_negation(original) and not has_negation(version):
        out.append("a 'not' was lost")
    return out


_DEV = re.compile(r"[\u0900-\u097F]")
_BOOKISH = re.compile(r"(?<![\u0900-\u0963])(?:सदैव|तथा|एवं|अतः|उत्पन्न|परिवर्तित|परिमाण|समानुपाती)(?![\u0900-\u0963])")
# Joining words need no meaning, and "body" in physics is not शरीर.
NO_GLOSS = set("a an the of and or to in on at is are was it its by for from when that this body bodies".split())
_EN_GRAMMAR = re.compile(r"\b(?:the|is|are|was|at|and|but|unless|if|when|because|with)\b", re.I)


def tidy_gloss(text: str) -> str:
    """Remove meanings that only get in the way, and punctuation caught inside the braces."""
    def fix(m):
        word, hi = m[1].strip(), m[2].strip()
        end = "." if hi.endswith(("।", ".")) else ""
        hi = hi.rstrip("।. ")
        return (word if word.lower() in NO_GLOSS or not hi or re.search(r"\d", word) else f"{{{word}|{hi}}}") + end
    return GLOSS.sub(fix, text).replace("।", ".")


def language_problems(version: str, english: bool) -> list[str]:
    """A level must be in its own language. Prism only judges meaning, so it does not see this."""
    if english:
        out = ["Hindi outside {word|मतलब}; write this level in English only"] if _DEV.search(strip_gloss(version)) else []
        if any(_DEV.search(w) or not _DEV.search(hi) for w, hi in GLOSS.findall(version)):
            out.append("write meanings as {english word|हिंदी मतलब}")
        if re.search(r"[{}|]", strip_gloss(version)):
            out.append("broken braces")
        if re.search(r"\b([A-Za-z]+) \1\b", strip_gloss(version)):
            out.append("a word is repeated")
        if re.search(r"\b(?:of|the|a|an|to|and|with|in)\s*\.$", strip_gloss(version).strip()):
            out.append("the sentence is cut off at the end")
        return out
    if not _DEV.search(version):
        return ["this level must be in Hindi"]
    found = sorted(set(_EN_GRAMMAR.findall(version)))
    return [f"English grammar words in a Hindi sentence: {', '.join(found)}"] if found else []


def bookish(version: str) -> list[str]:
    """Stiff words are worth another try, but not worth losing a correct line."""
    found = sorted(set(_BOOKISH.findall(version)))
    out = [f"too bookish, say it the way people speak: {', '.join(found)}"] if found else []
    if past := re.findall(r"\b[a-z]{3,}ed(?=\s+(?:हो|कर))", version):
        out.append(f"use the plain verb, not {', '.join(past)}")
    return out


def too_alike(a: str, b: str) -> bool:
    return SequenceMatcher(None, a.split(), b.split()).ratio() > 0.9

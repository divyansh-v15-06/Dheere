"""Plain-code checks that run before any model is asked to judge a rewrite."""
import re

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

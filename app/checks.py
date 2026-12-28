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


_COUNT = {i: w for i, w in enumerate("""one|first|एक|पहला|पहली two|दो|दूसरा|दूसरी|दूसरे three|third|तीन|तीसरा|तीसरी|तीसरे four|fourth|चार|चौथा|चौथी|चौथे
    five|fifth|पाँच|पांच six|sixth|छह|छः|छठा|छठी|छठे|छठवीं seven|seventh|सात eight|eighth|आठ nine|ninth|नौ|नौवीं|नवीं ten|tenth|दस eleven|eleventh|ग्यारह twelve|twelfth|बारह
    thirteen|thirteenth|तेरह fourteen|fourteenth|चौदह fifteen|fifteenth|पंद्रह|पन्द्रह sixteen|sixteenth|सोलह seventeen|seventeenth|सत्रह eighteen|eighteenth|अठारह
    nineteen|nineteenth|उन्नीस twenty|twentieth|बीस""".split(), 1)} | {21: "इक्कीस", 30: "thirty|तीस", 40: "forty|चालीस", 50: "fifty|पचास", 100: "hundred|सौ", 1000: "thousand|हज़ार|हजार"}
_WORDS = {str(n): re.compile(rf"(?<![\w\u0900-\u097F])(?:{w})(?:वाँ|वां|वीं|वी|वें)?(?![\w\u0900-\u097F])", re.I) for n, w in _COUNT.items()}


def numbers_changed(a: str, b: str) -> bool:
    """"four cells" and "4 cells" are the same number, and so are "सोलहवीं शताब्दी" and "16th century"."""
    x, y = numbers(a), numbers(b)
    return any(not (n in _WORDS and _WORDS[n].search(b if n in x else a)) for n in x ^ y)


def symbols(text: str) -> set[str]:
    return set(re.findall(r"[\u0370-\u03FF\u2126=×÷√∝²³°%₹]", text.replace("\u2126", "Ω")))


def has_negation(text: str) -> bool:
    text = re.sub(r"(किसी|कोई|कुछ|कहीं|कभी) न (?=\1)", "", text)  # "someone or other" is not a "not"
    return bool(_NEG_EN.search(text) or _NEG_HI.search(text))


def problems(original: str, version: str) -> list[str]:
    """What the version changed that it must not change. Empty list means it passed."""
    version = strip_gloss(version)
    out = []
    if not version.strip():
        return ["empty"]
    if numbers_changed(original, version):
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
NO_GLOSS = set("a an the of and or to in on at is are was it its by for from when that this body bodies "
               "not here there see give do don't things thing says some think try understand make get two "
               "first second only stop stops answer asked tells find begin forces "
               "force motion mass weight friction energy speed velocity acceleration momentum current resistance newton newtons block box".split())
_EN_GRAMMAR = re.compile(r"\b(?:we|they|our|their|the|is|are|was|at|and|but|unless|if|when|because|with|an|in|or|do|does|this|these|say|gives?|(?-i:ab|Ab))\b|(?-i:\ba\b(?= [a-z]{3})|^A(?= [a-z]))", re.I)


# Words whose science meaning is not their everyday meaning. A model often picks the wrong one.
MEANINGS = {"potential difference": "विभवांतर", "potential": "विभव", "electric current": "विद्युत धारा", "nichrome": "निक्रोम", "nichrome wire": "निक्रोम का तार", "terminals": "सिरे",
            "constitutes": "बनाता है", "constitute": "बनाना", "flowing": "बहता हुआ", "flows": "बहता है", "regulate": "काबू में रखना", "ratio": "अनुपात", "inheritance": "वंशागति", "heredity": "आनुवंशिकता", "trait": "गुण", "traits": "गुण", "observe": "ध्यान से देखना",
            "law": "नियम", "laws": "नियम", "rate": "दर", "positive": "धनात्मक", "negative": "ऋणात्मक", "magnitude": "परिमाण", "constant": "स्थिर",
            "net": "कुल", "resultant": "कुल", "product": "गुणनफल", "direction": "दिशा", "acting on": "पर लग रहा",
            "acts on": "पर लगता है", "acting": "लग रहा", "independent of": "पर निर्भर नहीं", "form": "रूप", "version": "रूप", "uniform": "एक समान",
            "body": "वस्तु", "work": "कार्य", "power": "शक्ति", "field": "क्षेत्र", "charge": "आवेश", "medium": "माध्यम", "relationship": "संबंध",
            "either side": "दोनों में से कोई भी", "probation": "नौकरी पक्की होने से पहले का समय", "notice period": "जाने से पहले बताने का समय", "entitled to": "का हक़", "entitled": "हक़दार", "credited": "जमा", "salary": "तनख़्वाह", "paid leave": "पैसे कटे बिना छुट्टी", "overtime": "तय समय से ज़्यादा काम",
            "accelerates": "की रफ़्तार बदलती है", "accelerating": "रफ़्तार बदल रहा", "represented": "दिखाया गया", "resulting": "इससे मिला"}


# Words of a job letter or notice that decide what it means. "Probation" once became "test", so simple English keeps them.
KEEP = ["probation", "notice period", "written notice", "paid leave", "overtime", "supervisor", "salary", "warranty", "deposit", "deadline", "penalty", "resignation", "appraisal", "reimbursement"]


def lost_words(original: str, version: str) -> list[str]:
    """Which of those words the simple version dropped, said so the next try puts them back."""
    a, b = original.lower(), strip_gloss(version).lower()
    return [f'keep the exact words "{w}" and put the Hindi meaning in braces after them' for w in KEEP if w in a and w not in b]


def tidy_words(words) -> list[dict]:
    """The hard-word list, with science meanings put right and unhelpful entries removed."""
    out = []
    for w in words if isinstance(words, list) else []:
        if not isinstance(w, dict) or not w.get("word") or not w.get("hi"):
            continue
        word, hi = str(w["word"]).strip(), str(w["hi"]).strip("।. ")
        if len(word) > 2 and word.split()[0].lower() not in NO_GLOSS and not word.endswith("'s") and not re.search(r"[A-Za-z.{}\d]", hi):
            out.append({"word": word, "hi": MEANINGS.get(word.lower(), hi)})
    return out


# What Hindi science books call things. The model once wrote "cohesion" for संहति, so these names are given and enforced.
# Only words with one meaning in a science book: चालक (conductor, driver) and कार्य (work, act) are left out.
NAMES = {"असमान गति": "non-uniform motion", "एकसमान": "uniform", "दिक्स्थान": "space", "संहति": "mass", "द्रव्यमान": "mass", "वेग": "velocity", "चाल": "speed", "त्वरण": "acceleration", "मंदन": "deceleration", "संवेग": "momentum", "आवेग": "impulse",
         "बल": "force", "घर्षण": "friction", "जड़त्व": "inertia", "सदिश": "vector", "अदिश": "scalar", "परिमाण": "magnitude", "प्रणोद": "thrust",
         "साम्यावस्था": "equilibrium", "अभिलंब": "normal", "अभिलम्ब": "normal", "अभिकेंद्र": "centripetal", "अभिकेन्द्र": "centripetal", "तनाव": "tension", "विस्थापन": "displacement",
         "गुरुत्वाकर्षण": "gravitation", "ऊर्जा": "energy", "ऊष्मा": "heat", "ताप": "temperature", "दाब": "pressure", "घनत्व": "density", "आयतन": "volume",
         "तरंगदैर्घ्य": "wavelength", "आवृत्ति": "frequency", "प्रतिरोध": "resistance", "विभव": "potential", "आवेश": "charge", "कोणीय": "angular", "त्रिज्या": "radius",
         "क्षैतिज": "horizontal", "ऊर्ध्वाधर": "vertical", "गुणांक": "coefficient", "विरामावस्था": "rest", "पिण्ड": "body", "पिंड": "body", "कण": "particle",
         "परमाणु": "atom", "अणु": "molecule", "अम्ल": "acid", "क्षारक": "base", "लवण": "salt", "विलयन": "solution", "कोशिका": "cell", "ऊतक": "tissue",
         "सरल रेखा": "straight line", "आपतित": "incident", "निर्गत": "emergent", "प्रतिबिंब": "image", "प्रतिबिम्ब": "image", "द्रवणांक": "melting point", "क्वथनांक": "boiling point", "गुप्त ऊष्मा": "latent heat",
         "संगलक तार": "fuse wire", "कुंडली": "coil", "कुंड़ली": "coil", "कुण्डली": "coil", "कुंतल": "coil", "परिनालिका": "solenoid", "तंतु": "filament"}
# These are enforced both ways: "Refraction" once became विवर्तन, which is diffraction.
TITLES = {"परावर्तन": "reflection", "अपवर्तन": "refraction", "अपवर्तनांक": "refractive index", "विवर्तन": "diffraction", "प्रकीर्णन": "scattering", "विक्षेपण": "dispersion",
          "उत्तल": "convex", "अवतल": "concave", "आवर्धन": "magnification", "चुंबकीय": "magnetic", "चुम्बकीय": "magnetic", "उपचयन": "oxidation", "ऑक्सीकरण": "oxidation",
          "अपचयन": "reduction", "उदासीनीकरण": "neutralisation", "संक्षारण": "corrosion", "प्रकाश संश्लेषण": "photosynthesis", "श्वसन": "respiration", "उत्सर्जन": "excretion",
          "जनन": "reproduction", "आनुवंशिकता": "heredity", "प्रतिरोध": "resistance", "त्वरण": "acceleration", "संवेग": "momentum", "घर्षण": "friction", "जड़त्व": "inertia"}
NAMES |= TITLES
_SAME = {"reflection": "reflect", "refraction": "refract", "diffraction": "diffract", "scattering": "scatter", "dispersion": "dispers", "magnification": "magnif", "magnetic": "magnet", "oxidation": "oxid",
         "reduction": "reduc", "neutralisation": "neutrali", "corrosion": "corro", "photosynthesis": "photosynth", "respiration": "respir", "excretion": "excret|emi", "reproduction": "reproduc", "heredity": "hered",
         "force": "force|friction|gravity|tension|thrust", "body": "bod|object", "friction": "friction", "gravitation": "gravit", "deceleration": "decelerat|retard", "acceleration": "accelerat", "vector": "vector", "angular": "angular|angle",
         "equilibrium": "equilib", "radius": "radi", "speed": "speed|fast|slow", "vertical": "vertical|upright", "heat": "heat|hot", "straight line": "straight|सीधी|सीधे", "emergent": "emerg", "melting point": "melt", "boiling point": "boil", "latent heat": "latent"}


# Words of a book that mean something else in everyday Hindi. साहित्य once became "Literature" in a list of things to collect.
NOTES = {r"साहित्य\s*[:：]": "साहित्य = materials needed", r"कृति(?:यों|याँ)?": "कृति = activity", r"कोर": "कोर = edge", r"गुटक[ाे]": "गुटका = block or slab", r"प्रतल": "प्रतल = plane", r"आकृति": "आकृति = figure",
         r"पृष्ठभाग": "पृष्ठभाग = surface", r"काँच का (?:एक )?गिलास": "काँच का गिलास = a glass tumbler", r"प्रकाश(?! संश्लेषण)": "प्रकाश = light", r"परिभ्रमण": "परिभ्रमण = revolution", r"उत्पाद(?:ों)?": "उत्पाद = product",
         r"अवक्षेप": "अवक्षेप = precipitate", r"अभिक्रिया(?:ओं|एँ)?": "अभिक्रिया = reaction", r"ऑलपिन(?:ें|ों)?": "ऑलपिन = pin", r"गतिविषयक": "गतिविषयक = about motion", r"अरबी के पत्त(?:े|ों)": "अरबी के पत्ते = taro leaves", r"फेन उत्प्लावन": "फेन उत्प्लावन = froth flotation", r"उत्प्लावक टंकी": "उत्प्लावक टंकी = flotation tank",
         r"निक्षालन": "निक्षालन = leaching", r"सांद्रीकरण": "सांद्रीकरण = concentration", r"सिगड़?ड?ी": "सिगड़ी = electric stove"}


def notes_in(text: str) -> list[str]:
    return [n for word, n in NOTES.items() if re.search(rf"(?<![\u0900-\u0963]){word}(?![\u0900-\u0963])", text)]


def counted(original: str, version: str) -> str:
    """While an equation is balanced, "परमाणु संख्या" is how many atoms there are. "Atomic number" is a different thing."""
    if not re.search(r"परमाणु(?:ओं)?(?: की)? संख्या", original) or not re.search(r"संतुल|समीकरण|असमान|दोनों पक्ष", original):
        return version
    out = re.sub(r"\b(a)tomic number(s?)\b", lambda m: f"{'N' if m[1] == 'A' else 'n'}umber{m[2]} of atoms", version, flags=re.I)
    return re.sub(r"\b(numbers? of atoms of )(?:numbers? of atoms of )+", r"\1", out, flags=re.I)


def is_label(text: str) -> bool:
    """A short name such as "हीटर की कुंडली (कुंतल)": asked for as a sentence, it came back with an invented one."""
    t = text.strip()
    return len(t.split()) <= 10 and not re.search(r"[।?!.:]\s*$", t) and not re.search(r"(?<![\u0900-\u0963])(?:है|हैं|हो|था|थी|थे|हूँ|नहीं|करो|दो|लो|देखो|\S+(?:िए|िये|ेगा|ेगी|ेंगे))(?![\u0900-\u0963])", t)


def names_in(text: str) -> dict[str, str]:
    """The fixed science names a Hindi sentence uses."""
    return {hi: en for hi, en in NAMES.items() if re.search(rf"(?<![\u0900-\u097F]){hi}(?:ों|ें|ं)?(?![\u0900-\u097F])", text)}


def wrong_names(original: str, version: str) -> list[str]:
    """A science word must stay in Hindi or get its own English name, never another one."""
    left = names_in(version)
    return [f"{hi} means {en}" for hi, en in names_in(original).items()
            if hi not in left and not re.search(_SAME.get(en, en), version, re.I)]


def title_names(english: str) -> dict[str, list[str]]:
    """The Hindi names an English heading's science words must have."""
    return {en: [hi for hi, e in TITLES.items() if e == en] for en in dict.fromkeys(TITLES.values()) if re.search(rf"\b{en}\b", english, re.I)}


def tidy_gloss(text: str) -> str:
    """Remove meanings that only get in the way, and punctuation caught inside the braces."""
    def fix(m):
        word, hi = m[1].strip(), m[2].strip()
        end = "." if hi.endswith(("।", ".")) else ""
        hi = hi.strip("।. ")
        hi = MEANINGS.get(word.lower(), hi)
        return (word if word.split()[0].lower() in NO_GLOSS or len(word) < 3 or not hi or re.search(r"\d", word) or re.search(r"[A-Za-z.{}]", hi) else f"{{{word}|{hi}}}") + end
    text = re.sub(r"\{either\|[^{}]*\} (side|party)\b", r"{either \1|दोनों में से कोई भी}", text)  # not या तो
    return re.sub(r"(\{[^{}]*\})\}+", r"\1", GLOSS.sub(fix, re.sub(r"\}{2,}", "}", text))).replace("।", ".").replace("..", ".")


_ROMAN = re.compile(r"\b(?:ghar|chalo|hai|hain|karo|kare|karna|kya|kyun|nahi|nahin|aur|lekin|phir|agar|toh|yeh|woh|hota|hoti|wala|wali|isliye)\b", re.I)


def language_problems(version: str, english: bool) -> list[str]:
    """A level must be in its own language. Prism only judges meaning, so it does not see this."""
    if odd := re.findall(r"[\u0600-\u06FF\u0980-\u0DFF\u0E00-\u0E7F\u3040-\u30FF\u4E00-\u9FFF]+", version):
        return [f"letters from another script: {' '.join(odd)}. Use only Devanagari and Latin"]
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
    if roman := _ROMAN.findall(version):
        return [f"write these Hindi words in Devanagari: {', '.join(roman)}"]
    found = sorted({w for w in _EN_GRAMMAR.findall(version) if len(w) == 1 or not w.isupper()})  # AB and AN are lines in a drawing
    if half := re.findall(r"[\u0900-\u0963]+[A-Za-z]+|\b[a-z]{1,2}[\u0904-\u0939][\u0900-\u0963]*", version):
        return [f"one word in two scripts: {', '.join(half)}"]
    return [f"English grammar words in a Hindi sentence: {', '.join(found)}"] if found else []


_PLAIN = {"तथा": "और", "एवं": "और", "अतः": "इसलिए", "सदैव": "हमेशा", "यदि": "अगर", "अथवा": "या", "परंतु": "लेकिन", "परन्तु": "लेकिन", "किंतु": "लेकिन", "किन्तु": "लेकिन", "समानुपाती": "proportional",
          "अपितु": "बल्कि", "पश्चात": "बाद", "पश्चात्": "बाद", "इत्यादि": "वगैरह", "इत्यादी": "वगैरह", "अर्थात": "यानी", "अर्थात्": "यानी", "अत्यंत": "बहुत", "केवल": "सिर्फ़", "परंतू": "लेकिन", "पूर्णतः": "पूरी तरह", "भिन्न-भिन्न": "अलग-अलग", "वृद्धि": "बढ़ोतरी",
          "साधारणतः": "आम तौर पर", "सामान्यतः": "आम तौर पर", "पुनः": "फिर से", "विभिन्न": "अलग-अलग", "प्रत्येक": "हर", "व": "और", "प्राचीन": "पुराने", "मनुष्य": "इंसान"}
_VERBS = [(r"(?:निर्मित|तैयार) हो(ता|ती|ते|ने)", r"बन\1"), (r"परिवर्तित हो(ता|ती|ते|ने)", r"बदल\1"), (r"परिवर्तित हो जा", "बदल जा"), (r"परिवर्तित कर(ता|ती|ते|ने)", r"बदल\1"),
          (r"गमन कर(ता|ती|ते|ने)", r"चल\1"), (r"प्रदर्शित कर(ता|ती|ते|ने)", r"दिखा\1"), (r"उत्पन्न हो", "पैदा हो"), (r"प्राप्त हो(ता|ती|ते|ने)", r"मिल\1"), (r"का (?:अवलोकन|निरीक्षण|प्रेक्षण) करो", "को ध्यान से देखो")]
_ORDERS = {"कीजिए": "करो", "लीजिए": "लो", "दीजिए": "दो", "पीजिए": "पियो"}
_NOT_ORDERS = {"लिए", "इसलिए", "चाहिए", "किए", "दिए", "पिए", "सिए", "जिए", "पहिए", "तकिए", "हाशिए", "रुपिए", "डिबिए"}
_YOU = {"आप": "तुम", "आपको": "तुम्हें", "आपने": "तुमने", "आपका": "तुम्हारा", "आपकी": "तुम्हारी", "आपके": "तुम्हारे"}


def _order(m) -> str:
    """देखिए -> देखो, मिलाइए -> मिलाओ. चाहिए and पहिए only look like orders."""
    w = m[0].replace("िये", "िए").replace("इये", "इए")
    if w in _NOT_ORDERS:
        return m[0]
    return _ORDERS.get(w) or (w[:-2] + "ओ" if w.endswith("इए") else w[:-2] + "ो")


_PLAIN_AT = re.compile(rf"(?<![\u0900-\u0963])(?:{'|'.join(_PLAIN)})(?![\u0900-\u0963])")


def plain(version: str) -> str:
    """A textbook's joining words, said the way people speak. No need to ask Sarvam again for these."""
    version = re.sub(r"(?<= )(and|or)(?= )", lambda m: {"and": "और", "or": "या"}[m[0]], version)
    version = _PLAIN_AT.sub(lambda m: _PLAIN[m[0]], version)
    version = re.sub(r"(?<![\u0900-\u0963])[\u0900-\u0963]+(?:िए|इए|िये|इये)(?![\u0900-\u0963])", _order, version)
    for stiff, easy in _VERBS:
        version = re.sub(rf"(?<![\u0900-\u0963]){stiff}", easy, version)
    if not re.search(r"(?:हैं|हों|होंगे|चाहें|करें|देखें)(?![\u0900-\u0963])", version):  # "आप जानते हैं" needs its verb changed too
        version = re.sub(r"(?<![\u0900-\u0963])आप(?:को|ने|का|की|के)?(?![\u0900-\u0963])", lambda m: _YOU[m[0]], version)
    return version


def mix(original: str, terms: dict[str, str]) -> str:
    """When Sarvam's Hindi cannot be trusted: the book's own sentence, with its science names in English and its stiff words made plain."""
    out = original
    for hi in sorted(terms, key=len, reverse=True):
        out = re.sub(rf"(?<![\u0900-\u0963]){re.escape(hi)}(?:ों|ें|ं)?(?![\u0900-\u0963])", terms[hi], out)
    out = plain(out)
    return plain(original) if problems(original, out) or language_problems(out, False) else out


def bookish(version: str) -> list[str]:
    """Stiff words are worth another try, but not worth losing a correct line."""
    found = sorted(set(_BOOKISH.findall(version)))
    out = [f"too bookish, say it the way people speak: {', '.join(found)}"] if found else []
    if re.search(r"[A-Za-z]{2,}\W*$", version):
        out.append("a Hindi sentence ends with its Hindi verb, such as करो or होता है")
    if past := re.findall(r"\b[a-z]{3,}ed(?=\s+(?:हो|कर))", version):
        out.append(f"use the plain verb, not {', '.join(past)}")
    return out


def drifted(a: str, b: str) -> bool:
    """Level 2 should be level 1 with some words changed, not a new sentence."""
    return SequenceMatcher(None, a.split(), b.split()).ratio() < 0.35


def not_simpler(original: str, version: str) -> bool:
    """A long line that came back as it was has not become simple English."""
    return len(original.split()) >= 16 and too_alike(original, strip_gloss(version))


def too_alike(a: str, b: str) -> bool:
    return SequenceMatcher(None, a.split(), b.split()).ratio() > 0.9


_EVERYDAY = re.compile(r"\b(?:statement|part|sense|make|makes|made|stop|move|push|pull|thing|things|something|easy|hard|time|same|always|"
                       r"never|only|way|away|towards?|difficulty|correct|find|apply|applied|discover(?:ed)?|happens?|try|look|think|people|"
                       r"take|give|put|get|very|more|less|because|basically|actually|generally|answer|question|begin|start)\b(?!-)", re.I)
_TERMS = {"बल": "force", "घर्षण": "friction", "त्वरण": "acceleration", "संवेग": "momentum", "द्रव्यमान": "mass", "वेग": "velocity", "कण": "particle",
          "प्रतिरोध": "resistance", "चालक": "conductor", "धारा": "current", "विभवांतर": "potential difference", "ऊर्जा": "energy", "ताप": "temperature"}


def lazy_hindi(original: str, version: str) -> list[str]:
    """Level 1 is Hindi with science terms in English: not half English, and not textbook Hindi either."""
    out = []
    if easy := sorted({w.lower() for w in _EVERYDAY.findall(version)}):
        out.append(f"say these everyday words in Hindi: {', '.join(easy)}")
    if terms := [en for hi, en in _TERMS.items() if en in original.lower() and re.search(rf"(?<![\u0900-\u0963]){hi}(?![\u0900-\u0963])", version)]:
        out.append(f"write these science terms in English letters: {', '.join(terms)}")
    return out

"""Makes a page Sarvam wrote look like a prepared one: "याद रखो" and "सोचो" cards, headings that change language, and one of our own drawings."""
import logging
import re
from concurrent.futures import ThreadPoolExecutor

from . import checks, pipeline, prompts, sarvam

# What each drawing teaches. Only drawings that suit any textbook: none that needs one book's numbers or table.
DRAWINGS = {
    "torch": "A closed electric circuit lights a bulb; opening the switch breaks the circuit and the current stops",
    "river": "Electric current is a flow of charge in a wire, like water flowing in a river",
    "cross": "Current is the amount of charge crossing one cross-section of a wire each second, I = Q/t",
    "tank": "Charge flows only when there is a potential difference, as water flows only when there is a pressure difference",
    "volt": "The definition of 1 volt: 1 joule of work to move 1 coulomb of charge",
    "ohm": "Ohm's law: adding cells raises the potential difference V and the current I in proportion, so the V-I graph is a straight line",
    "half": "For the same voltage, doubling the resistance halves the current",
    "gap": "Putting different components in the gap of a circuit changes the current, because each has a different resistance",
    "atoms": "Resistance inside a wire: moving electrons are held back by the atoms",
    "length": "Resistance of a wire depends on its length and thickness: longer means less current, thicker means more",
    "joins": "The difference between resistors joined in series and in parallel",
    "series": "The current is the same everywhere in a series circuit",
    "roads": "Adding resistors in parallel lowers the total resistance",
    "fairy": "If one bulb breaks, a series string goes dark but parallel bulbs stay lit",
    "joule": "Joule's law of heating: heat grows with the square of the current",
    "filament": "Inside an electric bulb: a thin tungsten filament glows when it gets very hot",
    "fuse": "An electric fuse melts and breaks the circuit when the current is too large",
    "pvi": "Electric power is voltage times current; the definition of 1 watt",
    "unit": "The commercial unit of electric energy, the kilowatt hour (kW h)",
    "magnesium": "Magnesium ribbon burns in air with a bright white flame and forms magnesium oxide",
    "zinc": "Zinc reacts with dilute acid and gives off hydrogen gas",
    "signs": "Signs of a chemical reaction: change of state, colour, temperature, or a gas given off",
    "mgcount": "Balancing a chemical equation: the number of atoms of each element must be equal on both sides",
    "states": "The symbols (s), (l), (g) and (aq) for physical states in a chemical equation",
    "bonds": "In a chemical reaction old bonds between atoms break and new bonds form",
    "lime": "Quick lime reacts with water, forms slaked lime and releases heat: a combination reaction",
    "exo": "Exothermic reactions release heat, such as burning natural gas and respiration",
    "ferrous": "Green ferrous sulphate crystals decompose and change colour when heated",
    "fumes": "Heating lead nitrate gives brown fumes of nitrogen dioxide",
    "electro": "Electrolysis: electricity splits water into hydrogen and oxygen",
    "silver": "Silver chloride turns grey in sunlight: decomposition by light",
    "nail": "An iron nail in blue copper sulphate solution gets a brown coat of copper: a displacement reaction",
    "ppt": "Two clear solutions react and form a solid precipitate: a double displacement reaction",
    "copper": "Heated copper powder turns black because it gains oxygen: oxidation",
    "redox": "In a redox reaction one substance loses oxygen while another gains it",
    "rust": "Iron rusts in moist air: corrosion",
    "chips": "Food with fat turns rancid by oxidation; nitrogen in the packet prevents it",
    "types": "The types of chemical reaction: combination, decomposition, displacement and double displacement",
    "football": "An external force is needed to move a body at rest or to stop a moving one",
    "toycar": "A moving toy car stops because of friction; with no friction it would keep moving",
    "galileo": "Galileo's inclined planes: with no friction a ball would roll on forever along a flat plane",
    "book": "A book at rest on a table: its weight and the normal force balance each other",
    "bus": "Inertia: passengers are thrown backwards when a bus starts and forwards when it stops suddenly",
    "catching": "A cricketer draws the hands back while catching, so the momentum changes over a longer time and the force is smaller",
    "trainstone": "Once a stone is dropped from an accelerating train, no horizontal force acts on it",
    "thirdlaw": "Newton's third law: action and reaction are equal and opposite and act on different bodies",
    "recoil": "A gun recoils when a bullet is fired: total momentum is conserved",
    "pushblock": "Static friction grows with the applied force up to a limit, then the block slides",
    "rolling": "Rolling friction is much smaller than sliding friction",
    "mirror": "Laws of reflection: the angle of incidence equals the angle of reflection",
    "spoon": "The image of a face in the two sides of a shiny spoon: concave and convex mirrors",
    "bend": "Refraction: light bends towards the normal when it enters water or glass from air",
    "lensplay": "Images formed by a convex lens for different positions of the object",
    "eye": "Accommodation: the lens of the eye becomes thick for near objects and thin for far ones",
    "glasses": "Myopia and hypermetropia and the lenses that correct them",
    "prism": "Dispersion: a glass prism splits white light into seven colours",
    "sky": "Scattering of light: why the sky is blue and the sunset is red",
    "oersted": "A compass needle turns near a wire that carries current, so current makes a magnetic field",
    "fieldlines": "Magnetic field lines around a bar magnet",
    "pins": "An electromagnet: current in a coil turns an iron rod into a magnet",
    "kick": "Force on a wire carrying current in a magnetic field, the idea of an electric motor",
    "litmus": "Litmus paper: an acid turns blue litmus red, and a base turns red litmus blue",
    "haldi": "Turmeric is a natural indicator that turns reddish brown in a base such as soap",
    "acidmetal": "Acids react with metals to give hydrogen gas, and with carbonates to give carbon dioxide",
    "acidion": "Acids give hydrogen ions and bases give hydroxide ions only in water",
    "neutral": "Neutralisation: adding a base to an acid drop by drop until a salt and water are formed",
    "phscale": "The pH scale from 0 to 14: acidic below 7, neutral at 7, basic above 7",
    "acidity": "An antacid is a mild base that neutralises extra acid in the stomach",
    "crystal": "Water of crystallisation: blue copper sulphate crystals lose water and colour when heated",
    "leafwork": "Photosynthesis: a leaf uses sunlight, water and carbon dioxide to make glucose and oxygen",
    "stomata": "Guard cells open and close the stomata of a leaf",
    "foodpath": "The human digestive system: mouth, stomach, small intestine and large intestine",
    "lungs": "Breathing: the diaphragm and the lungs when air goes in and out",
    "glucose": "Breakdown of glucose with oxygen and without oxygen, in cells, yeast and muscles",
    "heart": "The human heart and double circulation of blood between the lungs and the body",
    "xylem": "Transport in plants: xylem carries water up, phloem carries food",
    "kidney": "Excretion: how a kidney filters blood and makes urine",
    "induct": "Electromagnetic induction: moving a magnet in a coil produces a current",
    "turning": "Centripetal force on a car turning on a level road and on a banked road",
}


SURE_DRAWING, SURE_IDEA = .7, .9  # measured on 80 real passages: at .7 every drawing suited its page, and pages on light or magnets got none
WORK = re.compile(r"(?:activity|example|solution|step|answer|क्रियाकलाप|उदाहरण|हल|चरण|उत्तर|प्रश्न|question)\b", re.I)  # what follows is done, not learnt by heart


def pick_drawing(paras: list[list[str]], used: set[str]) -> tuple[str, int] | None:
    """Sarvam Prism chooses the drawing that explains this part, then the paragraph it belongs after."""
    said = {i: " ".join(s for s in p if not s.startswith("⟦")) for i, p in enumerate(paras) if not p[0].startswith("# ")}
    said = {i: t for i, t in said.items() if len(t) > 40}
    options = {k: v for k, v in DRAWINGS.items() if k not in used}
    if not said or not options:
        return None
    p = sarvam.choose({"passage": " ".join(said.values())[:9000]}, "Which drawing shows exactly what 'passage' explains? Pick 'none' unless the passage itself explains that very point.",
                      options | {"none": "No drawing shows what this passage explains"})
    name = max(p, key=p.get)
    if name == "none" or p[name] < SURE_DRAWING:
        return None
    if len(said) == 1:
        return name, next(iter(said))
    at = sarvam.choose({"drawing": DRAWINGS[name]}, "Which paragraph explains what 'drawing' shows?", {f"p{i}": t[:600] for i, t in said.items()})
    return name, int(max(at, key=at.get)[1:])


def find_cards(paras: list[list[str]]) -> dict[int, tuple[str, int, int]]:
    """paragraph -> (card, first line, last line). A question the book asks becomes "सोचो"; at most two definitions or laws become "याद रखो"."""
    free = [i for i, p in enumerate(paras) if not pipeline.fixed(p[0]) and not (i and paras[i - 1][0].startswith("# ") and WORK.match(paras[i - 1][0][2:]))]
    out, runs = {}, []
    for i in free:
        ends = [s.rstrip("”\" ").endswith("?") for s in paras[i]]
        if True in ends:
            a = b = ends.index(True)
            while b + 1 < len(ends) and ends[b + 1] and b - a < 1:
                b += 1
            out[i] = ("ask", a, b)
            break
    lines = [(i, j) for i in free if i not in out for j, s in enumerate(paras[i]) if not pipeline.fixed(s)]
    likely = dict(zip(lines, sarvam.each([paras[i][j] for i, j in lines], "Is '{}' a definition of a scientific term, or a statement of a scientific law or main result, that a student should remember?")))
    for i in free:
        j = 0
        while j < len(paras[i]):
            if likely.get((i, j), 0) < SURE_IDEA:
                j += 1
                continue
            a, score = j, likely[i, j]
            while j + 1 < len(paras[i]) and j - a < 2 and (likely.get((i, j + 1), 0) >= SURE_IDEA or pipeline.is_formula(paras[i][j + 1])):
                j += 1
            runs.append((score, i, a, j))
            j += 1
    for _, i, a, b in sorted(runs, reverse=True):
        if i not in out and sum(c[0] == "idea" for c in out.values()) < 2:
            out[i] = ("idea", a, b)
    return out


def find_steps(paras: list[list[str]]) -> dict[int, int]:
    """first paragraph -> last paragraph of each activity: everything up to the last line that tells the student to do or notice something."""
    out = {}
    for i, p in enumerate(paras):
        if not re.match(r"# (?:activity|क्रियाकलाप)\b", p[0], re.I):
            continue
        end = next((j for j in range(i + 1, len(paras)) if paras[j][0].startswith("# ")), len(paras))
        lines = [(j, s) for j in range(i + 1, end) for s in paras[j] if not pipeline.fixed(s)]
        does = sarvam.each([s for _, s in lines], "Does '{}' tell the student to do something with their hands, or ask what they observe, in a science activity?")
        if done := [j for (j, _), score in zip(lines, does) if score >= .6]:
            out[i + 1] = done[-1]
    return out


def tidy(h: str) -> str:
    """MAGNETIC FIELD AND FIELD LINES -> Magnetic field and field lines"""
    if re.search(r"[a-z\u0900-\u097F]", h):
        return h
    return re.sub(r"[A-Z]", lambda m: m[0].upper(), h.lower(), count=1) if not (m := re.search(r"[A-Za-z]", h)) else h[:m.start()] + h[m.start()].upper() + h[m.start() + 1:].lower()


COMMON = [("क्रियाकलाप", "Activity"), ("उदाहरण", "Example"), ("हल", "Solution"), ("उत्तर", "Answer"), ("चरण", "Step"), ("प्रश्न", "Question")]


def name_one(n: str, hindi: bool) -> list[str] | None:
    """A heading or caption in Hindi, half English and English. One that lost a number keeps the book's own words."""
    own = tidy(n)
    for hi, en in COMMON:
        if m := re.fullmatch(rf"(?:{hi}|{en})(\s*[\d.]*)", own, re.I):
            return [hi + m[1], en + m[1], en + m[1]]
    must = {} if hindi else checks.title_names(own)
    hint = "Hindi names to use: " + ", ".join(f"{en} = {hi[0]}" for en, hi in must.items()) + "\n\n" if must else ""
    for ask in dict.fromkeys((f"1. {own}", f"{hint}1. {own}", f"{hint}Heading 1. {own}")):  # one heading at a time: given several, the model sometimes nests its answers
        if three := _named(own, sarvam.chat_json(prompts.NAMES, ask, room=1200).get("1"), hindi, must):
            return three
    return None


def _named(own: str, v, hindi: bool, must: dict) -> list[str] | None:
    if not isinstance(v, dict) or not all(isinstance(v.get(k), str) for k in ("hindi", "mixed", "english")):
        return None
    three = [re.sub(r"^1\.\s+", "", v[k]).strip(" *#") for k in ("hindi", "mixed", "english")]
    three[0 if hindi else 2] = own
    three[2] = re.sub(r"^([\d.\s]*)([a-z])", lambda m: m[1] + m[2].upper(), three[2])
    if any(not x or checks.numbers_changed(own, x) for x in three) or re.search(r"[\u0900-\u097F]", three[2]) or not re.search(r"[\u0900-\u097F]", three[0]):
        return None
    if any(not any(h in three[0] for h in hi) for hi in must.values()) or hindi and checks.wrong_names(own, three[2]) or re.search(r"\b(?:ka|ki|ke|ko|mein|aur)\b", three[1], re.I):
        return None
    return three


def plan(paras: list[list[str]], hindi: bool, captions: dict[str, str], used: set[str], cache) -> dict:
    names = [s[2:] for p in paras for s in p if s.startswith("# ")] + [captions[s[1:-1]] for p in paras for s in p if s.startswith("⟦") and captions.get(s[1:-1])]
    with ThreadPoolExecutor(6, initializer=sarvam.join, initargs=(cache, sarvam.using()[1])) as pool:
        jobs = {"drawing": pool.submit(pick_drawing, paras, used), "cards": pool.submit(find_cards, paras), "steps": pool.submit(find_steps, paras)}
        named = {n: pool.submit(name_one, n, hindi) for n in dict.fromkeys(names)}
        out = {}
        for k, j in jobs.items():
            try:
                out[k] = j.result()
            except Exception:  # the page is complete without this
                logging.exception("dressing: %s", k)
                out[k] = None
        out["names"] = {n: j.result() for n, j in named.items() if not j.exception() and j.result()}
    return out


def put_on(page: dict, todo: dict) -> None:
    """The page's paragraphs are in the same order as the ones that were planned."""
    names, cards, steps, out = todo["names"] or {}, todo["cards"] or {}, todo["steps"] or {}, []
    last = -1  # of the activity that is open
    for i, p in enumerate(page["paragraphs"]):
        for s in p:
            if three := names.get(s.get("heading")):
                s["names"] = three
            if three := "figure" in s and names.get(s.get("caption")):
                s["caption_hi"], s["caption"] = three[0], three[2]
        if i in steps:
            last = steps[i]
            out.append([{"block": "steps"}, *p])
        elif i <= last:
            out[-1] += p
        elif card := cards.get(i):
            kind, a, b = card
            out += [q for q in (p[:a], [{"block": kind}, *p[a:b + 1]], p[b + 1:]) if q]
        else:
            out.append(p)
        if todo["drawing"] and max(todo["drawing"][1], steps_end(steps, todo["drawing"][1])) == i:
            out.append([{"drawing": todo["drawing"][0]}])
    page["paragraphs"], page["dressed"] = out, True


def steps_end(steps: dict[int, int], i: int) -> int:
    """A drawing never cuts an activity in two."""
    return next((b for a, b in steps.items() if a <= i <= b), i)

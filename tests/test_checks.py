import re
import json
from app import checks, pipeline, sarvam
from app.checks import language_problems, problems, strip_gloss, tidy_gloss


def test_number_change_is_caught():
    assert problems("It carries 5 A.", "इसमें 50 A बहता है।")
    assert not problems("It carries 5 A.", "इसमें ५ A बहता है।")


def test_lost_not_is_caught():
    assert problems("It does not depend on length.", "यह length पर निर्भर करता है।")
    assert not problems("It does not depend on length.", "यह length पर निर्भर नहीं करता।")


def test_not_before_a_full_stop_is_seen():
    assert not problems("It depends on X and not on Y.", "यह X पर निर्भर है, Y पर नहीं।")


def test_lost_symbol_is_caught():
    assert problems("The unit is Ω.", "Unit ohm है।")


def test_gloss_is_removed():
    assert strip_gloss("atoms {vibrate|हिलना} more") == "atoms vibrate more"


def test_split_keeps_abbreviations_together():
    assert pipeline.split_paragraphs("See Fig. 2 for the circuit. The bulb glows.") == [
        ["See Fig. 2 for the circuit.", "The bulb glows."]]


def book(monkeypatch, l1, l2, l3, words=(), score=0.95):
    """Pretend Sarvam: one fixed reply for each level."""
    from app import prompts
    calls = []

    def reply(system, user, **k):
        calls.append(user)
        return {prompts.HINDI: {"1": l1}, prompts.MIXED: {"1": l2}, prompts.SIMPLE: {"1": l3}, prompts.HARD_WORDS: {"words": list(words)}}.get(system, {})
    monkeypatch.setattr(sarvam, "chat_json", reply)
    monkeypatch.setattr(sarvam, "same_meaning", lambda o, v: {k: score.get(k, 0.95) if isinstance(score, dict) else score for k in v})
    monkeypatch.setattr(sarvam, "answerable", lambda p, q: 0.95)
    return calls


def test_bad_level_is_replaced(monkeypatch):
    book(monkeypatch, "इसमें 5 A बहता है।", "इसमें 50 A flow करता है।", "It {carries|ले जाता है} 5 A.")
    [r] = pipeline.rewrite_paragraph(["It carries 5 A."])
    assert r["levels"] == ["इसमें 5 A बहता है।"] * 2 + ["It {carries|ले जाता है} 5 A."] + ["It carries 5 A."] * 2
    assert "l2" in r["flags"]


def test_hindi_reader_gets_level_two_before_english(monkeypatch):
    book(monkeypatch, "यह गर्म है।", "यह hot है।", "It is hot.", score={"l1": 0.4})
    assert pipeline.rewrite_paragraph(["It is hot."])[0]["levels"][0] == "यह hot है।"


def test_only_the_failed_line_is_asked_again(monkeypatch):
    calls = book(monkeypatch, "यह ऊष्मा उत्पन्न करता है।", "यह hot है।", "It is hot.")
    out = pipeline.rewrite_paragraph(["It is always hot."])[0]
    assert len(calls) == 6 and out["levels"][0] == "यह ऊष्मा उत्पन्न करता है।" and "flags" not in out  # stiff but correct: kept
    assert "too bookish" in calls[-1]


def test_incomplete_word_entries_are_dropped(monkeypatch):
    book(monkeypatch, "यह बहुत गर्म है।", "यह hot है।", "It is hot.", [{"hi": "गर्म"}, {"word": "hot", "hi": "गर्म"}])
    assert pipeline.build("It is very hot.", "x", "X")["glossary"] == {"hot": "गर्म"}


def test_half_english_hindi_is_caught():
    assert checks.lazy_hindi("The first part makes sense.", "उस statement का first part sense बनाता है।")
    assert checks.lazy_hindi("A force acts on it.", "उस पर बल लगता है।")
    assert not checks.lazy_hindi("A force acts on it.", "उस पर force लगता है।")
    assert language_problems("यह phenomenon எல்லா objects में होता है।", False)


def test_wrong_language_is_caught():
    assert language_problems("जब body रुकती है, it stops.", True)
    assert language_problems("Body at rest remain at rest, और चलती है।", False)
    assert not language_problems("It {stops|रुकना} here.", True)
    assert not language_problems("Body पर force लगता है।", False)


def test_useless_meanings_are_removed():
    assert tidy_gloss("a measure {of|का} its {force|बल} and {rate|दर।}") == "a measure of its force and {rate|दर}."


def test_hindi_book_goes_from_its_own_line_to_english(monkeypatch):
    r = {"l1": "Resistance बढ़ता है।", "l2": "Resistance increase होता है।", "l3": "The resistance {rises|बढ़ता है}.",
         "en": "The resistance increases.", "words": [{"word": "increases", "hi": "बढ़ता है"}],
         "terms": [{"hi": "प्रतिरोध", "en": "resistance"}, {"hi": "चालक", "en": "conductor"}]}
    monkeypatch.setattr(sarvam, "chat_json", lambda *a, **k: r)
    monkeypatch.setattr(sarvam, "same_meaning", lambda o, v: {k: 0.95 for k in v})
    monkeypatch.setattr(sarvam, "answerable", lambda p, q: 0.95)
    c = pipeline.build("इस तार का प्रतिरोध बढ़ता है।", "x", "X", hindi=True)
    assert c["paragraphs"][0][0]["levels"] == ["इस तार का प्रतिरोध बढ़ता है।", r["l1"], r["l2"], r["l3"], r["en"]]
    assert c["terms"] == [{"hi": "प्रतिरोध", "en": "resistance"}]


def test_invented_hindi_meanings_are_dropped(monkeypatch):
    monkeypatch.setattr(sarvam, "chat_json", lambda *a, **k: {"1": "NOT A WORD", "2": "rest"})
    page = [[{"levels": ["", "", "{acting|अधिनयित} at {rest|आराम}", "", ""]}]]
    assert pipeline.drop_invented({"acting": "अधिनयित", "rest": "आराम"}, page) == {"rest": "आराम"}
    assert page[0][0]["levels"][2] == "acting at {rest|आराम}"


def test_cut_off_sentence_is_caught():
    assert language_problems("It produces an acceleration of 5 m/s² of.", True)


def test_question_the_page_answers_is_preferred(monkeypatch):
    asked = iter([{"en": "Why?", "hi": "क्यों?"}, {"en": "What happens?", "hi": "क्या होता है?"}])
    monkeypatch.setattr(sarvam, "chat_json", lambda *a, **k: next(asked))
    monkeypatch.setattr(sarvam, "answerable", lambda p, q: 0.7 if q == "Why?" else 0.95)
    assert pipeline.ask_question("page")["en"] == "What happens?"


def test_textbook_markdown_becomes_clean_sentences():
    page = """## Pushing a box

## Pushing a box

A floor pushes back on a sliding box. This push is *friction*. Why?

![Image](data:image/jpeg;base64,AAAA)

*The image shows a box on a floor.

There is a red arrow on it.*

*Figure 2.1 A box.*

<table><tr><td>mass</td></tr></table>

Meera pushes the box with a force of

---

+20 N. (The sign shows the direction.) The equation is

$f = \\mu N,$

1. A heavy box is harder to push.

2. A smooth floor makes it easier.

12
"""
    assert pipeline.split_paragraphs(page) == [
        ["# Pushing a box"],
        ["A floor pushes back on a sliding box.", "This push is friction. Why?"],
        ["Meera pushes the box with a force of +20 N.", "(The sign shows the direction.)", "The equation is"],
        ["f = μN,"],
        ["A heavy box is harder to push.", "A smooth floor makes it easier."]]
    assert pipeline.fixed("# Pushing a box") == {"heading": "Pushing a box"}
    assert pipeline.fixed("f = μN,") == {"formula": "f = μN"}


def test_latex_becomes_notebook_maths():
    assert pipeline.plain_math(r"$\vec{F} = \frac{m v}{t}$ and $10^{-3}$ m, 2 m·s^-2") == "F = (m v)/t and 10⁻³ m, 2 m·s⁻²"
    block = r"\begin{aligned} F_{Net} &= ma \\ &= 10 \text{ kg} \times 2 \text{ m} \cdot \text{s}^{-2} \\ &= 20 \text{ N} \end{aligned}"
    assert pipeline.split_paragraphs("*Step 2 :*\n\n" + block + "\n\n" + block + "\n\nThe box speeds up.") == [
        ["# Step 2"], ["F_Net = ma", "= 10 kg × 2 m·s⁻²", "= 20 N"], ["The box speeds up."]]
    assert pipeline.equations(r"= 12 \frac{\text{m}}{\text{s}^2} \\ = 12 \text{ m}\cdot\text{s}^{-2}") == ["= 12 m/s²", "= 12 m·s⁻²"]
    assert pipeline.split_paragraphs("We are given\n\n- the mass\n\n- the force\n\nin the right units.") == [["We are given: the mass, the force in the right units."]]
    assert pipeline.equations("A box costs $5 in the shop.") is None


def test_too_many_requests_waits_and_tries_again(monkeypatch):
    from app import sarvam
    from sarvamai.errors import TooManyRequestsError
    naps, tries = [], []
    monkeypatch.setattr(sarvam.time, "sleep", naps.append)

    def make():
        tries.append(1)
        if len(tries) < 3:
            raise TooManyRequestsError(body={})
        return b"ok"
    assert sarvam.patient("test", make) == b"ok" and len(tries) == 3 and 2 in naps and 5 in naps


def test_science_meanings_are_put_right():
    assert tidy_gloss("The {law|कानून} gives the {rate|गति}.") == "The {law|नियम} gives the {rate|दर}."
    assert checks.tidy_words([{"word": "positive", "hi": "अच्छा"}, {"word": "N", "hi": "न्यूटन"}, {"word": "of motion", "hi": "गति का"}, "x"]) == [
        {"word": "positive", "hi": "धनात्मक"}]


def test_level_two_loses_the_copied_question(monkeypatch):
    book(monkeypatch, "यह बहुत गर्म है।", "It is very hot. => यह बहुत hot है।", "It is hot.")
    assert pipeline.rewrite_paragraph(["It is very hot."])[0]["levels"][1] == "यह बहुत hot है।"


def test_quiz_uses_the_whole_chapter():
    lines = [f"{w} number {w}." for w in ("alpha", "bravo", "charlie", "delta", "foxtrot", "golf", "hotel")]
    words = dict(zip(("alpha", "bravo", "charlie", "delta", "foxtrot", "golf", "hotel"), "कखगघचछज"))
    check, recall = pipeline.practice([{"levels": [l] * 5} for l in lines], words)
    assert len(recall) == 5 and recall[-1]["word"] in ("foxtrot", "golf", "hotel")
    assert all(r["options"][r["answer"]] == words[r["word"]] and len(set(r["options"])) == 3 for r in recall)


def test_a_persons_correction_wins():
    c = {"source": "en", "paragraphs": [[{"heading": "H"}, {"levels": ["a", "b", "c", "c", "It moves."], "flags": {"l1": ["x"]}}]]}
    assert pipeline.correct(c, {"It moves.": {"1": "वह चलती है।", "3": "It {moves|चलती है}."}}) == 2
    assert c["paragraphs"][0][1] == {"levels": ["वह चलती है।", "b", "It {moves|चलती है}.", "It moves.", "It moves."]}


def test_real_textbook_maths_and_labels():
    from app.pipeline import fixed, readable, split_paragraphs
    for tex, plain in ((r"T_1 \cos \theta = 60 \text{ N}", "T₁ cos θ = 60 N"), (r"v \leq \sqrt{\mu_s R g} \tag{4.16}", "v ≤ √(μ_s R g) (4.16)"),
                       (r"\therefore \theta = \tan^{-1}\left(\frac{5}{6}\right) = 40^\circ", "∴ θ = tan ⁻¹ (5/6) = 40°"),
                       (r"\frac{mg(\sin\theta + \mu_s)}{R} = \frac{mv^2_{\text{max}}}{\sqrt{3}}", "(mg(sin θ+ μ_s))/R = mv²_max/√3")):
        assert readable(tex).replace(" ", "") == plain.replace(" ", ""), readable(tex)
    assert fixed("T₁ cos θ = T₂ = 60 N") and fixed("a_अधिकतम = μ_s g") and not fixed("जब बल F = ma होता है, तो गति बदलती है।")
    out = split_paragraphs("उदाहरण 4.6 6 kg का पिण्ड छत से लटका है । क्या वह अब रुकेगा ? इसका कारण बताओ।\n\nहल चित्र देखो और बल जोड़ो।\n\nहल करने के लिए बल जोड़ो।\n\n*चित्र 4.8*\n\n*यह छवि तीन आरेख दिखाती है।*\n\nयह वाक्य पन्ने के अंत में\n\nकट गया था।")
    assert out == [["# उदाहरण 4.6"], ["6 kg का पिण्ड छत से लटका है ।", "क्या वह अब रुकेगा ?", "इसका कारण बताओ।"], ["# हल"], ["चित्र देखो और बल जोड़ो।"], ["हल करने के लिए बल जोड़ो।"], ["यह वाक्य पन्ने के अंत में कट गया था।"]]


def test_science_names_cannot_be_swapped():
    from app import checks
    line = "पिण्ड की संहति 5 kg है और बल्लेबाज उस पर बल लगाता है।"
    assert checks.names_in(line) == {"संहति": "mass", "बल": "force", "पिण्ड": "body"}
    assert checks.wrong_names(line, "The cohesion of the body is 5 kg and a force acts on it.") == ["संहति means mass"]
    assert not checks.wrong_names(line, "Object की mass 5 kg है और बल लगता है।")


def test_figure_references_and_false_nots():
    from app import checks
    from app.pipeline import split_paragraphs
    assert split_paragraphs("खिलाड़ी हाथ पीछे खींचता है (चित्र 4.3)। चित्र में बल (F) देखो।\n\nचित्र 4.3 बल संवेग पर निर्भर करता है ।") == [["खिलाड़ी हाथ पीछे खींचता है।", "चित्र में बल (F) देखो।"]]
    assert not checks.problems("किसी न किसी को ठोकर मारनी होती है।", "Someone has to kick it.")
    assert checks.problems("बल नहीं लगता है।", "A force acts.")


def test_faults_found_in_a_real_class_10_book():
    from app import checks
    assert not checks.problems("four cells of 1.5 V", "1.5 V के 4 cells") and not checks.problems("use 2 cells", "दो cells लगाओ")
    assert checks.problems("four cells", "5 cells") and checks.problems("1.5 V", "15 V") and checks.problems("use 4 cells", "cells लगाओ")
    for bad in ("एक switch क्या do?", "In a torch, cells से current बहता है।", "हम say करते हैं कि यह current है।", "A switch एक link बनाता है।"):
        assert checks.language_problems(bad, False), bad
    assert not checks.language_problems("Bulb में 5 A current बहता है, और a की जगह g है।", False)
    assert checks.bookish("Plot एक graph, और observe graph की nature") and not checks.bookish("एक graph plot करो।")
    assert checks.tidy_gloss("the {potential difference|संभावित अंतर} is V") == "the {potential difference|विभवांतर} is V"
    long = "The chemical reaction within the cell generates the potential difference between its two terminals that sets the electrons in motion"
    assert checks.not_simpler(long, long) and not checks.not_simpler("We often see this.", "We often see this.")


def test_calls_start_together_then_keep_to_sarvams_pace(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(sarvam.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(sarvam, "_left", {})
    monkeypatch.setitem(sarvam.PACE, "chat", (3, 1.0))
    monkeypatch.setattr(sarvam, "_queue", {})
    assert [sarvam.turn("chat") for _ in range(4)] == [True, True, True, False]
    clock[0] += 60
    assert [sarvam.turn("chat", waiting=True), *(sarvam.turn("chat") for _ in range(3))] == [True, True, True, False]  # resting never saves up more than one burst


def test_a_page_nobody_has_open_lets_the_open_page_go_first(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(sarvam.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(sarvam, "_left", {})
    monkeypatch.setattr(sarvam, "_queue", {})
    monkeypatch.setitem(sarvam.PACE, "chat", (10, 1.0))
    assert [sarvam.turn("chat", behind=True) for _ in range(5)] == [True] * 4 + [False]  # most places are kept free
    assert [sarvam.turn("chat") for _ in range(7)] == [True] * 6 + [False]
    clock[0] += 8
    assert not sarvam.turn("chat", behind=True)  # one call for the open page is still waiting
    assert sarvam.turn("chat", waiting=True) and sarvam.turn("chat", behind=True)


def test_short_paragraphs_share_a_call_and_keep_their_order():
    paras = [["# Heat"], ["a."], ["b.", "c."], ["1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9."], ["d.", "e.", "f.", "g."], ["h.", "i.", "j.", "k."]]
    got = pipeline.groups(paras)
    assert [s for g in got for s in g] == [s for p in paras for s in p] and max(map(len, got)) <= 8
    assert got[0] == ["# Heat", "a.", "b.", "c."] and got[-1] == ["h.", "i.", "j.", "k."]



def test_lines_after_a_heading_are_numbered_from_one(monkeypatch):
    """Sarvam numbers its reply from 1, so a heading before the lines must not shift them."""
    asked = []

    def chat(system, user, **_):
        asked.append(user)
        if system == pipeline.prompts.HARD_WORDS:
            return {"words": []}
        hindi = {"Heat a wire.": "एक wire गरम करो।", "Note the time.": "Time note करो।"}
        lines = [m[1] for m in re.finditer(r"(?m)^\d+\. (.+?\.)(?= =>|$)", user)]
        return {str(i): s if system == pipeline.prompts.SIMPLE else hindi[s] for i, s in enumerate(lines, 1)}
    monkeypatch.setattr(pipeline.sarvam, "chat_json", chat)
    monkeypatch.setattr(pipeline.sarvam, "same_meaning", lambda original, versions: {k: .99 for k in versions})
    out = pipeline.rewrite_paragraph(["# Activity", "Heat a wire.", "Note the time."])
    assert out[1]["levels"][0] == "एक wire गरम करो।" and out[2]["levels"][0] == "Time note करो।"
    assert any("1. Heat a wire." in a for a in asked) and not any("3. " in a for a in asked)


def test_we_and_half_written_words_are_not_hindi():
    assert language_problems("Previous classes में we यह देख चुके हैं।", False)
    assert language_problems("पichkari से हवा डालो।", False)
    assert not language_problems("Pichkari से हवा डालो। Atoms टकराते हैं।", False)


def test_bookish_joining_words_are_swapped_without_asking_again():
    assert checks.plain("अतः V तथा I समानुपाती हैं।") == "इसलिए V और I proportional हैं।"
    assert checks.plain("यथातथा यद्यपि") == "यथातथा यद्यपि"  # only whole words


def test_part_of_a_hindi_reply_is_kept(monkeypatch):
    asked = []
    replies = [{"l1": "यह गर्म है।", "l3": "It is hot.", "en": "It is hot."}, {"l2": "यह hot है।"}]
    monkeypatch.setattr(sarvam, "chat_json", lambda s, u, **k: (asked.append(u), replies[len(asked) - 1])[1])
    monkeypatch.setattr(sarvam, "same_meaning", lambda o, v: {k: .97 for k in v})
    r = pipeline.rewrite_hindi("यह उष्ण है।", "तार में धारा है।")
    assert len(asked) == 2 and r["levels"] == ["यह उष्ण है।", "यह गर्म है।", "यह hot है।", "It is hot.", "It is hot."] and "flags" not in r
    assert asked[0].startswith("Sentence:\nयह उष्ण है।")


def test_stiff_hindi_is_made_plain_without_asking_again():
    for book, plain in (("बिंदु M तथा N को मिलाइए ।", "बिंदु M और N को मिलाओ ।"), ("आपके मित्र को पानी डालने के लिए कहिए", "तुम्हारे मित्र को पानी डालने के लिए कहो"),
                        ("वस्तु की छाया निर्मित होती है", "वस्तु की छाया बनती है"), ("किरण का अवलोकन कीजिए", "किरण को ध्यान से देखो"),
                        ("गाड़ी के पहिए चाहिए, इसलिए रुकिए", "गाड़ी के पहिए चाहिए, इसलिए रुको"), ("आप जानते हैं", "आप जानते हैं")):
        assert checks.plain(book) == plain


def test_a_level_that_failed_still_gets_the_english_names():
    assert checks.mix("आपतित किरण AN व निर्गत किरण MD का अवलोकन कीजिए ।", {"आपतित किरण": "incident ray", "निर्गत किरण": "emergent ray"}) == "incident ray AN और emergent ray MD को ध्यान से देखो ।"


def test_words_that_mislead_are_explained_and_enforced():
    assert checks.notes_in("साहित्य : काँच की पट्टी") == ["साहित्य = materials needed"] and not checks.notes_in("हिंदी साहित्य")
    assert not any("light" in n for n in checks.notes_in("प्रकाश संश्लेषण"))
    assert checks.wrong_names("निर्गत किरण MD", "the refracted ray MD") and not checks.wrong_names("निर्गत किरण MD", "the emergent ray MD")
    assert checks.wrong_names("सरल रेखा में", "simple line में") and not checks.wrong_names("सरल रेखा में", "सीधी line में")


def test_titles_and_short_questions_need_no_model(monkeypatch):
    monkeypatch.setattr(pipeline.sarvam, "chat_json", lambda *a, **k: 1 / 0)
    assert pipeline.rewrite_hindi("प्रकाश के अपवर्तन (Refraction of light)")["levels"][2:] == ["Refraction of light"] * 3
    assert pipeline.rewrite_hindi("ऐसा क्यों होता हैं ?")["levels"][4] == "Why does this happen?"
    assert pipeline.known_line("इसे गुप्त ऊष्मा (Latent heat) कहते हैं।") is None


def test_a_list_of_topics_is_left_out():
    from app import library
    text = "6. प्रकाश का अपवर्तन\n\n- प्रकाश का अपवर्तन अपवर्तन के नियम\nअपवर्तनांक\n\n## थोड़ा याद कीजिए\n\nप्रकाश सीधा चलता है।"
    assert "अपवर्तनांक" not in library.clean(text) and "प्रकाश सीधा चलता है।" in library.clean(text)
    assert library.clean(text).startswith("## 6. प्रकाश का अपवर्तन")
    assert "काँच" in library.clean("करो\n\n- काँच को पानी में रखो और देखो क्या होता है।\n\nफिर हटाओ।")


def test_a_picture_label_is_not_taken_for_a_sentence():
    assert checks.is_label("हीटर की कुंड़ली (कुंतल)") and checks.is_label("नाल कुंतल के प्रकार का बल्ब का तंतु (तारतंतु)")
    assert not checks.is_label("यह एक कुंडली है") and not checks.is_label("तार को गर्म कीजिए") and not checks.is_label("ऐसा क्यों होता है?")


def test_a_pointer_to_an_equation_needs_no_model():
    assert pipeline.known_line("(समीकरण 1 देखिए)")["levels"][1:] == ["(समीकरण 1 देखो)", "(equation 1 देखो)", "(See equation 1.)", "(See equation 1.)"]
    assert pipeline.known_line("आकृति 7.2 देखिए और बताइए।") is None


def test_a_labels_second_hindi_name_is_left_out(monkeypatch):
    asked = []
    monkeypatch.setattr(pipeline.sarvam, "chat_json", lambda system, ask, **k: asked.append(ask) or {"l1": "Heater की coil", "l2": "Heater की coil", "l3": "Coil of a heater", "en": "Coil of a heater"})
    monkeypatch.setattr(pipeline.sarvam, "same_meaning", lambda original, versions: dict.fromkeys(versions, .9))
    r = pipeline.rewrite_hindi("हीटर की कुंड़ली (कुंतल)")
    assert r["levels"] == ["हीटर की कुंड़ली (कुंतल)", "Heater की coil", "Heater की coil", "Coil of a heater", "Coil of a heater"] and "flags" not in r
    assert "कुंतल" not in asked[0]


def test_balancing_counts_atoms_and_not_the_atomic_number():
    book = "हाइड्रोजन की परमाणु संख्या का संतुलन करें"
    assert checks.counted(book, "Balance the atomic number of hydrogen.") == "Balance the number of atoms of hydrogen."
    assert checks.counted("कार्बन की परमाणु संख्या 6 है", "The atomic number of carbon is 6.") == "The atomic number of carbon is 6."


def test_a_reaction_is_shown_as_it_is():
    assert pipeline.fixed("2NaOH+ H₂SO₄ longrightarrow Na₂SO₄+2H₂O ....(10)") == {"formula": "2NaOH+ H₂SO₄ → Na₂SO₄+2H₂O ....(10)"}
    for s in ("N₂ (g) + H₂ (g) NH₃ (g) यह समीकरण संतुलित कीजिए ।", "Zinc + H₂SO₄ gives hydrogen.", "CaCO₃ is a base."):
        assert not pipeline.is_reaction(s)


def test_numbered_titles_and_loose_marks_need_no_model():
    assert pipeline.known_line("1. संयोग अभिक्रिया (Combination reaction)")["levels"][4] == "1. Combination reaction"
    assert pipeline.known_line("आ.")["levels"] == ["आ."] * 5


def test_a_one_word_order_is_put_into_english_without_a_model():
    assert pipeline.known_line("लिखिए ।")["levels"] == ["लिखिए ।", "लिखो।", "लिखो।", "{Write|लिखो}.", "Write."]
    assert pipeline.known_line("कारण लिखिए ।") is None


def test_words_of_a_job_letter_are_kept():
    line = "You will be on probation for the first six months."
    assert checks.lost_words(line, "You will be on test for the first six months.")
    assert not checks.lost_words(line, "You will be on {probation|परख} for the first six months.")
    assert tidy_gloss("In this time, {either|या तो} side may end it.") == "In this time, {either side|दोनों में से कोई भी} may end it."
    assert "छुट्टी" not in tidy_gloss("Electrons {leave|छोड़ते हैं} the atom.")


def test_every_work_page_line_passes_the_checks():
    for name in ("safety", "letter", "message"):
        page = json.load(open(f"data/chapters/{name}.json", encoding="utf-8"))
        assert page["work"] and page["question"]["sample"]["exam_english"]
        for s in (s for p in page["paragraphs"] for s in p if "levels" in s):
            for i, level in enumerate(s["levels"][:3]):
                assert not problems(s["levels"][4], level) + language_problems(level, i == 2), level

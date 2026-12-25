import json
from app import pipeline, sarvam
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


def test_bad_level_falls_back_to_original(monkeypatch):
    good = {"l1": "इसमें 5 A बहता है।", "l2": "इसमें 50 A flow करता है।", "l3": "It {carries|ले जाता है} 5 A.", "words": []}
    monkeypatch.setattr(sarvam, "chat_json", lambda *a, **k: good)
    monkeypatch.setattr(sarvam, "same_meaning", lambda o, v: {k: 0.95 for k in v})
    r = pipeline.rewrite("It carries 5 A.")
    assert r["levels"] == [good["l1"], "It carries 5 A.", good["l3"], "It carries 5 A.", "It carries 5 A."]
    assert "l2" in r["flags"]


def test_low_prism_score_falls_back(monkeypatch):
    good = {"l1": "यह गर्म है।", "l2": "यह hot है।", "l3": "It is hot.", "words": []}
    monkeypatch.setattr(sarvam, "chat_json", lambda *a, **k: good)
    monkeypatch.setattr(sarvam, "same_meaning", lambda o, v: {"l1": 0.4, "l2": 0.9, "l3": 0.9})
    assert pipeline.rewrite("It is hot.")["levels"][0] == "It is hot."


def test_incomplete_word_entries_are_dropped(monkeypatch):
    good = {"l1": "यह गर्म है।", "l2": "यह hot है।", "l3": "It is hot.", "words": [{"hi": "गर्म"}, {"word": "hot", "hi": "गर्म"}]}
    monkeypatch.setattr(sarvam, "chat_json", lambda *a, **k: good)
    monkeypatch.setattr(sarvam, "same_meaning", lambda o, v: {k: 0.95 for k in v})
    assert pipeline.build("It is very hot.", "x", "X")["glossary"] == {"hot": "गर्म"}


def test_wrong_language_is_caught():
    assert language_problems("जब body रुकती है, it stops.", True)
    assert language_problems("Body at rest remain at rest, और चलती है।", False)
    assert not language_problems("It {stops|रुकना} here.", True)
    assert not language_problems("Body पर force लगता है।", False)


def test_useless_meanings_are_removed():
    assert tidy_gloss("a measure {of|का} its {motion|गति।}") == "a measure of its {motion|गति}."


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


def test_stiff_line_is_retried_but_kept(monkeypatch):
    calls = []
    r = {"l1": "यह सदैव गर्म है।", "l2": "यह hot है।", "l3": "It is hot.", "words": []}
    monkeypatch.setattr(sarvam, "chat_json", lambda *a, **k: calls.append(1) or r)
    monkeypatch.setattr(sarvam, "same_meaning", lambda o, v: {k: 0.95 for k in v})
    out = pipeline.rewrite("It is always hot.")
    assert len(calls) == 3 and out["levels"][0] == r["l1"] and "flags" not in out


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

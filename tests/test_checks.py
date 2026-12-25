import json
from app import pipeline, sarvam
from app.checks import problems, strip_gloss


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

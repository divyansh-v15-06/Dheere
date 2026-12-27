import tempfile
from pathlib import Path

from fastapi.testclient import TestClient
from app import main, sarvam


def setup(monkeypatch, live=True, limit=40):
    main._used.clear()
    monkeypatch.setattr(main, "SPENT", Path(tempfile.mkdtemp()) / "spent.json")
    monkeypatch.setattr(sarvam, "live", lambda: live)
    monkeypatch.setattr(main, "LIMIT", limit)
    return TestClient(main.app)


def test_chapter_and_bad_ids(monkeypatch):
    c = setup(monkeypatch)
    assert c.get("/api/chapters/resistance").status_code == 200
    assert c.get("/api/chapters/..%2f..%2f.env").status_code == 404


def test_spoken_answer(monkeypatch):
    c = setup(monkeypatch)
    seen = {}
    monkeypatch.setattr(sarvam, "listen", lambda a, n, m: seen.update(name=n, mime=m) or "heat बनती है")
    monkeypatch.setattr(sarvam, "chat_json", lambda *a, **k: {"exam_english": "Heat is produced.", "got": ["heat"], "missed": []})
    r = c.post("/api/answer", data={"chapter": "resistance"}, files={"audio": ("blob", b"x", "audio/webm;codecs=opus")})
    assert r.json()["exam_english"] == "Heat is produced." and seen == {"name": "answer.webm", "mime": "audio/webm"}


def test_limit_and_no_key(monkeypatch):
    monkeypatch.setattr(sarvam, "speak", lambda t, l: b"RIFF")
    c = setup(monkeypatch, limit=1)
    d = {"text": "hi", "lang": "hi-IN"}
    assert [c.post("/api/speak", data=d).status_code for _ in range(2)] == [200, 429]
    assert setup(monkeypatch, live=False).post("/api/speak", data=d).status_code == 503


def test_sarvam_failure_hides_details(monkeypatch):
    c = setup(monkeypatch)
    def boom(*a): raise RuntimeError("secret detail")
    monkeypatch.setattr(sarvam, "speak", boom)
    r = c.post("/api/speak", data={"text": "hi", "lang": "hi-IN"})
    assert r.status_code == 502 and "secret" not in r.text


def test_echoed_reply_is_an_error_not_a_blank_answer(monkeypatch):
    c = setup(monkeypatch)
    sent = []
    monkeypatch.setattr(sarvam, "chat_json", lambda s, u, **k: sent.append(u) or {"question": "x", "student_said": "y"})
    assert c.post("/api/answer", data={"chapter": "resistance", "text": "heat"}).status_code == 502
    assert len(sent) == 2 and not sent[0].startswith("{")


def test_site_opens_with_the_story_and_links_to_the_reader(monkeypatch):
    c = setup(monkeypatch)
    home = c.get("/").text
    assert "Science आती थी" in home and "read.html?chapter=gharshan" in home
    assert 'id="page"' in c.get("/read.html").text


def test_the_open_lessons_are_built_from_their_sources():
    import json, re
    from pathlib import Path
    from tools.open_lesson import lesson
    sources = sorted(Path("data/lessons").glob("*.txt"))
    shelf = Path("static/library.js").read_text("utf-8")
    for source in sources:
        text = source.read_text("utf-8")
        page, wrong = lesson(text)
        assert not wrong, source  # every line passed the checks
        assert page == json.loads(Path(f"data/chapters/{source.stem}.json").read_text("utf-8")), source
        written = [b for b in re.split(r"\n\s*\n", text.split("\n\n", 1)[1]) if any(not re.match(r"::|# |\$ |[WQISAG]: ", r) for r in b.splitlines() if r.strip())]
        assert sum("levels" in s for p in page["paragraphs"] for s in p) == len(written), source  # no line was dropped
        assert f"read.html?chapter={source.stem}" in shelf
    assert len(sources) >= 5


def test_every_published_line_passes_the_checks():
    import json
    from app import checks
    c = json.loads(open("data/chapters/newton.json", encoding="utf-8").read())
    assert c["credit"]["licence"] == "CC BY-SA 4.0"
    for s in (s for p in c["paragraphs"] for s in p if "levels" in s):
        for i, level in enumerate(s["levels"][:3]):
            assert not checks.problems(s["levels"][4], level) + checks.language_problems(level, i == 2), level


def test_my_journey_page_is_served(monkeypatch):
    c = setup(monkeypatch)
    assert "मेरा सफ़र" in c.get("/safar.html").text and all(c.get(f"/safar.{x}").status_code == 200 for x in ("css", "js"))

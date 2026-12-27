import io, json, time

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from app import library, main, pipeline, sarvam, shared

JPEG = bytes.fromhex("ffd8ffc0001108000200030301110002110003110000ffd9")


def pdf(pages=6, marks=()):
    w, buf = PdfWriter(), io.BytesIO()
    for _ in range(pages):
        w.add_blank_page(300, 400)
    for title, page in marks:
        w.add_outline_item(title, page - 1)
    w.write(buf)
    return buf.getvalue()


@pytest.fixture
def site(monkeypatch, tmp_path):
    monkeypatch.setattr(library, "ROOT", tmp_path / "lib")
    monkeypatch.setattr(sarvam, "live", lambda: True)
    monkeypatch.setattr(sarvam, "choose", lambda state, ask, options: {"none": 1.0})
    monkeypatch.setattr(sarvam, "each", lambda lines, ask: [0.0] * len(lines))
    monkeypatch.setattr(main, "LIMIT", 40)
    monkeypatch.setattr(main, "SPENT", tmp_path / "spent.json")
    main._used.clear()
    return TestClient(main.app)


def wait(get, good=lambda r: True):
    for _ in range(200):
        if good(r := get()):
            return r
        time.sleep(.02)
    raise AssertionError(r)


def test_the_printers_bookmarks_are_not_chapters():
    from pypdf import PdfReader
    marks = [("FINAL COVER", 1), ("PRE. PAGES", 3), ("TEXT", 11), ("COVER 2 - 3", 155)]
    assert library.from_bookmarks(PdfReader(io.BytesIO(pdf(156, marks)))) == []


def test_only_the_real_contents_page_is_sent_to_be_read(monkeypatch, tmp_path):
    asked = []
    monkeypatch.setattr(library, "cut", lambda here, a, b: a)
    monkeypatch.setattr(library.sarvam, "read_pdf", lambda page, lang: asked.append(page) or "read")
    contents, sums = "1. गुरुत्वाकर्षण ....... 1\n2. धारा ....... 16\n3. ऊष्मा ....... 30", "v = 3\ng = 9\nt = 12\ns = 20"
    library.contents_text(tmp_path, [sums, contents, sums], [0, 1, 2], 0, "hi")
    assert asked == [2]
    library.contents_text(tmp_path, [sums, sums], [0, 1], 0, "hi")
    assert asked == [2, 1, 2]  # nothing is clear, so every likely page is read


def test_bookmarks_give_chapters_without_front_matter():
    from pypdf import PdfReader
    found = library.from_bookmarks(PdfReader(io.BytesIO(pdf(30, [("Contents", 1), ("Motion", 3), ("Force", 12), ("Answers", 28)]))))
    assert found == [{"title": "Motion", "from": 3, "to": 11}, {"title": "Force", "from": 12, "to": 27}]


def test_contents_page_is_spotted_and_checked(monkeypatch):
    text = "विषय सूची\nगति 1\nबल तथा गति के नियम १४\nगुरुत्वाकर्षण 29\nकार्य तथा ऊर्जा 40"
    assert library.looks_like_contents(text.replace("१४", "14")) and not library.looks_like_contents("Force is 5\nmass is 2\nthe end")
    monkeypatch.setattr(sarvam, "chat_json", lambda *a, **k: {"chapters": [
        {"title": "गति", "page": 1}, {"title": "बल तथा गति के नियम", "page": 14}, {"title": "प्रकाश", "page": 20}, {"title": "गुरुत्वाकर्षण", "page": 999}, {"title": "कार्य तथा ऊर्जा", "page": 40}]})
    assert library.chapters_in(text) == [("गति", 1), ("बल तथा गति के नियम", 14), ("कार्य तथा ऊर्जा", 40)]


def test_printed_page_numbers_vote():
    assert library.printed_offset(["cover", "contents"] + [f"{n} Physics\ntext 77 here\nmore" for n in range(1, 9)]) == 2
    assert library.printed_offset(["a", "b"]) is None


def test_exercises_are_set_apart():
    lesson = "\n\n".join(["## घर्षण"] + ["यह पाठ की एक line है।"] * 20)
    text = lesson + "\n\n## अभ्यास\n\n1. घर्षण बल किस दिशा में लगता है?\n\n2. 5 kg का box क्यों\nरुक जाता है?\n(a) पहला (b) दूसरा\n\n![Image]()\n\n*A picture of a box.*\n\n3.2 $F = ma$ से बल निकालो।"
    left, qs = library.split_exercises(text)
    assert left == lesson and len(qs) == 3
    assert qs[1] == "5 kg का box क्यों रुक जाता है? (a) पहला (b) दूसरा" and qs[2].startswith("F = ma")
    assert library.split_exercises(lesson) == (lesson, [])
    assert len(library.split_exercises("word\n" * 20 + "## Exercises\n\n**1.1** Why does a ball stop?\n\nQ.2 Define inertia of a body.")[1]) == 2


def test_sections_break_at_headings_and_lose_nothing():
    paras = [["# एक"], ["a b c d."] * 10, ["# दो"], ["e f g h."] * 9, ["i j k l."] * 6, ["# तीन"], ["m n o p."] * 2]
    out = library.split_sections(paras)
    assert [s["title"] for s in out] == ["एक", "दो"] and [s["lines"] for s in out] == [10, 17]
    assert [p for s in out for p in s["paras"]] == paras


def test_photos_become_pages():
    from pypdf import PdfReader
    assert len(PdfReader(io.BytesIO(library.photos_to_pdf([JPEG, JPEG]))).pages) == 2
    with pytest.raises(library.Problem):
        library.photos_to_pdf([b"\xff\xd8nothing"])


def test_a_book_from_upload_to_delete(site, monkeypatch):
    body = "## घर्षण\n\n" + "\n\n".join(f"घर्षण बल गति का विरोध करता है और सतह {n} पर लगता है।" for n in range(1, 9))
    reads, built = [], []
    monkeypatch.setattr(library, "cut", lambda here, first, last: f"{first}-{last}")
    monkeypatch.setattr(sarvam, "read_pdf", lambda data, lang: reads.append(data) or body + ("\n\n## अभ्यास\n\n1. घर्षण बल किस दिशा में लगता है?" if data == "20-20" else ""))
    monkeypatch.setattr(library.pipeline, "build", lambda paras, id, title, hindi, cache, tell: tell(3, 8) or built.append(cache) or {
        "id": id, "title": title, "source": "hi" if hindi else "en", "paragraphs": [], "question": {"en": "Why?", "hi": "क्यों?"}})
    monkeypatch.setattr(sarvam, "chat_json", lambda s, u, **k: {"1": "In which direction does friction act?"} if "exercise" in s else {"exam_english": "It acts opposite."})
    r = site.post("/api/books", data={"title": "भौतिकी", "lang": "hi"}, files={"files": ("b.pdf", pdf(20, [("गति", 1), ("घर्षण", 9)]), "application/pdf")})
    url = "/api/books/" + r.json()["id"]
    b = wait(lambda: site.get(url).json(), lambda b: b["state"] == "ready")
    assert [c["key"] for c in b["chapters"]] == ["1-8", "9-20"] and not reads  # nothing is read before it is opened
    site.post(url + "/9-20/read")
    b = wait(lambda: site.get(url).json(), lambda b: b["chapters"][1]["state"] == "ready")
    assert b["chapters"][0]["state"] == "none" and b["chapters"][1]["paged"]
    s = wait(lambda: site.get(url + "/9-20/0"), lambda r: r.status_code == 200).json()
    assert s["source"] == "hi" and s["of"] == 12 and s["page"] == 9 and built[0].parent.name == r.json()["id"]
    assert sorted(reads) == ["10-10", "9-9"]  # only this page, and the next one for a sentence that crosses over
    assert site.get(url + "/9-20/5").json()["preview"] == [] and len(built) == 1  # looking does not start paid work
    site.post(url + "/9-20/11")
    last = wait(lambda: site.get(url + "/9-20/11"), lambda r: r.status_code == 200).json()
    assert last["asked"] == 1 and last["page"] == 20 and len(reads) == 4
    assert site.get(url + "/9-20/e0").status_code == 404
    site.post(url + "/9-20/e11")
    q = wait(lambda: site.get(url + "/9-20/e11"), lambda r: r.status_code == 200).json()
    assert q["questions"] == [{"hi": "घर्षण बल किस दिशा में लगता है?", "en": "In which direction does friction act?"}]
    assert site.post("/api/answer", data={"chapter": q["id"], "n": 0, "text": "ulta"}).json()["exam_english"] == "It acts opposite."
    assert site.post("/api/answer", data={"chapter": q["id"], "n": 5, "text": "ulta"}).status_code == 404
    assert site.post("/api/report", data={"chapter": s["id"], "line": 2, "level": 1}).status_code == 200
    assert site.put(url + "/chapters", json=[{"title": "सब", "start": 1, "end": 99}]).status_code == 422
    assert site.put(url + "/chapters", json=[{"title": "सब", "start": 1, "end": 20}]).json()["chapters"][0]["key"] == "1-20"
    assert site.delete(url).status_code == 200 and site.get(url).status_code == 404
    assert not list(library.ROOT.iterdir())


def test_a_sentence_that_crosses_two_pages_is_kept_whole():
    one, two = [["Heat moves.", "It flows from hot"]], [["to cold things.", "Then it stops."], ["The end."]]
    assert library.joined([], one, two) == [["Heat moves.", "It flows from hot to cold things."]]
    assert library.joined(one, two, []) == [["Then it stops."], ["The end."]]
    assert library.joined([], [["Heat moves."]], two) == [["Heat moves."]]  # nothing was cut
    assert library.joined([], one, [["Heat is energy."]]) == one  # a new sentence is not a continuation
    assert library.joined([["घर्षण बल गति का"]], [["विरोध करता है।", "यह सतह पर लगता है।"]], []) == [["यह सतह पर लगता है।"]]


def test_page_numbers_and_running_names_are_taken_off():
    lesson = "Blood carries food.\n\nIt also carries oxygen to every part of the body and"
    assert library.trim(f"<no_text>\n\n{lesson}\n\n80\n\nReprint 2026-27\n\nScience") == lesson
    assert library.trim(f"{lesson}\n\nmore food.\n\n81\n\nLife Processes\n\nReprint 2026-27").endswith("more food.")
    assert library.trim(lesson + "\n\nThe heart pumps it.\n\nIt never rests.") .endswith("It never rests.")


def test_a_name_under_the_chapter_number_is_found():
    assert library.name_in("<no_text>\n\n## CHAPTER 5\nLife Processes\n\nHow do we tell what is alive?\n") == "Life Processes"
    assert library.name_in("अध्याय 5\nजैव प्रक्रम\n1065CH06\n\nहम पढ़ेंगे।") == "जैव प्रक्रम"
    assert library.name_in("अध्याय 2\nअम्ल, क्षारक एवं\nलवण\n1065CH02\n\nआपने पढ़ा है।") == "अम्ल, क्षारक एवं लवण"
    assert library.name_in("अध्याय 1\n\n![Image]()\n\n## अध्याय I\n\nरासायनिक अभिक्रियाएँ\nएवं समीकरण\n\nThis image") == "रासायनिक अभिक्रियाएँ एवं समीकरण"


def test_pages_after_the_exercises_begin_hold_only_questions(site, monkeypatch):
    texts = {"1-1": "Plants make food.\n\nThey need light.", "2-2": "They need water too.\n\n## EXERCISES\n\n1. Why do plants need light and what do", "3-3": "they make with it?\n\n2. Name the gas that plants take in."}
    monkeypatch.setattr(library, "cut", lambda here, first, last: f"{first}-{last}")
    monkeypatch.setattr(sarvam, "read_pdf", lambda data, lang: texts[data])
    monkeypatch.setattr(library, "start", lambda *a: None)
    id = library.add([("a.pdf", pdf(3))], "Plants", "en")
    library.set_chapters(id, [{"title": "Plants", "from": 1, "to": 3}])
    library.read_chapter(id, "1-3")
    got = [library.read_page(id, "1-3", k)[1] for k in range(3)]
    assert [g["lines"] for g in got] == [2, 1, 0]
    assert got[1]["asked"] == ["Why do plants need light and what do they make with it?"] and got[2]["asked"] == ["Name the gas that plants take in."]
    library.make_section(id, "1-3", 2)  # nothing to write, so Sarvam is not asked
    assert site.get(f"/api/books/{id}/1-3/2").json()["asked"] == 1


def test_bad_uploads_and_ids(site):
    up = lambda data: site.post("/api/books", data={"title": "x", "lang": "hi"}, files={"files": ("b.pdf", data, "application/pdf")})
    assert up(b"hello").status_code == 422 and up(b"%PDF-1.4 broken").status_code == 422
    for bad in ("..", "a" * 32, "resistance"):
        assert site.get(f"/api/books/{bad}").status_code == 404
    main._used.clear()
    assert site.post("/api/books", headers={"content-length": "199999999"}, content=b"x").status_code == 413


def test_old_books_are_deleted_and_other_folders_are_not(site, monkeypatch):
    for name, made in (("a" * 32, 0), ("b" * 32, time.time()), ("notes", 0)):
        (library.ROOT / name).mkdir(parents=True)
        library.write(library.ROOT / name / "book.json", {"made": made})
    library.sweep()
    assert sorted(p.name for p in library.ROOT.iterdir()) == ["b" * 32, "notes"]


def test_private_cache_stays_in_the_book(monkeypatch, tmp_path):
    monkeypatch.setattr(sarvam, "patient", lambda kind, make: b"x")
    monkeypatch.setattr(sarvam, "CACHE", tmp_path / "shared")
    (tmp_path / "book").mkdir()
    sarvam.use(tmp_path / "book" / "cache")
    try:
        sarvam._cached("chat", b"k", None)
        sarvam.use(tmp_path / "gone" / "cache")
        sarvam._cached("chat", b"k", None)
    finally:
        sarvam.use(None)
    assert list((tmp_path / "book").rglob("*")) and not (tmp_path / "shared").exists() and not (tmp_path / "gone").exists()


def test_page_headers_and_topic_lists_are_removed():
    text = "अध्याय 4\n\n## गति के नियम\n\n4.1 भूमिका\n4.2 जड़त्व का नियम\n1. 3 संवेग\n4.10वर्तुल गति\n\n58 भौतिकी\n\nबल गति को बदलता है।\n\nReprint 2026-27\nगति के नियम 59\n\n60 भौतिकी\n\nगति के नियम 61\n\nआवेग = 0\n\nउदाहरण 1\n\nउदाहरण 2"
    assert library.clean(text).split() == "## गति के नियम बल गति को बदलता है। आवेग = 0 उदाहरण 1 उदाहरण 2".split()


def test_number_read_with_a_gap_but_quantities_stay():
    text = "x\n" * 30 + "## अभ्यास\n\n1. 1 नेट बल का परिमाण लिखिए।\n\n1. 2 0.05 kg का कंकड़ ऊपर फेंका गया है।\n\n1. 5 kg के पत्थर का भार निकालो।"
    assert library.split_exercises(text)[1] == ["नेट बल का परिमाण लिखिए।", "0.05 kg का कंकड़ ऊपर फेंका गया है।", "5 kg के पत्थर का भार निकालो।"]


def test_every_part_of_a_long_topic_has_a_name():
    paras = [["# 4.9 सामान्य बल"], ["a b c d."] * 14, ["e f g h."] * 14, ["# 4.10 गति"], ["i j k l."] * 14]
    assert [(s["topic"], s["title"]) for s in library.split_sections(paras)] == [("4.9 सामान्य बल",) * 2] * 2 + [("4.10 गति",) * 2]


def test_a_book_in_many_files(site, monkeypatch):
    """NCERT's complete book is a zip with one PDF for each chapter."""
    import zipfile
    names = ["x/jesc102.pdf", "x/jesc1an.pdf", "x/jesc110.pdf", "x/jesc1ps.pdf", "x/jesc101.pdf", "x/readme.txt"]
    monkeypatch.setattr(library, "page_texts", lambda pdf, last: ["cover", "Contents\n1 Acids 1\n2 Metals 18\n3 Light 134\nAnswers 218\n"])
    monkeypatch.setattr(sarvam, "chat_json", lambda *a, **k: {"chapters": [{"title": "Acids", "page": 1}, {"title": "Metals", "page": 18}, {"title": "Light", "page": 134}]})
    monkeypatch.setattr(library, "contents_text", lambda here, texts, spots, before, lang: texts[1])
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for i, n in enumerate(names):
            z.writestr(n, pdf(i + 2))
    many = [("files", (n[2:], pdf(i + 2), "application/pdf")) for i, n in enumerate(names[:5])]
    for files in ([("files", ("b.zip", buf.getvalue(), "application/zip"))], many):
        url = "/api/books/" + site.post("/api/books", data={"title": "Science", "lang": "en"}, files=files).json()["id"]
        b = wait(lambda: site.get(url).json(), lambda b: b["state"] == "ready")
        assert [(c["title"], c["key"]) for c in b["chapters"]] == [("Acids", "6-11"), ("Metals", "12-13"), ("Light", "14-17")]  # 5 first pages, then 101, 102, 110
    from pypdf import PdfReader
    assert len(PdfReader(io.BytesIO(site.get(url + "/6-11/pdf").content)).pages) == 6
    assert site.get(url + "/pdf").status_code == 404
    assert site.post("/api/books", data={"title": "x", "lang": "en"}, files={"files": ("b.zip", b"PK broken", "application/zip")}).status_code == 422


def test_questions_in_the_middle_do_not_end_the_lesson():
    text = "a line\n" * 80 + "## QUESTIONS\n\n1. Why is this in the middle?\n\nmore lesson here\n\n## EXERCISES\n\n1. Which of these is at the end?"
    left, qs = library.split_exercises(text)
    assert "more lesson here" in left and "middle" not in left and qs == ["Why is this in the middle?", "Which of these is at the end?"]


def test_contents_lines_need_no_model(monkeypatch):
    monkeypatch.setattr(sarvam, "chat_json", lambda *a, **k: {})
    page = "CONTENTS\nForeword iii\nChapter 1 Chemical Reactions 1\nChapter 2 Acids, Bases and Salts 17\nChapter 3 How do Organisms Reproduce? 37\nAnswers 218-219"
    assert library.chapters_in(page) == [("Chemical Reactions", 1), ("Acids, Bases and Salts", 17), ("How do Organisms Reproduce?", 37)]
    assert library.chapters_in("1. गति ..... 1\n1.1 चाल 3\n2. बल ..... १४\n3. ऊर्जा ..... 30") == [("गति", 1), ("बल", 14), ("ऊर्जा", 30)]
    assert library.chapters_in("Chapter 1 Motion 1\nChapter 3 Light 30\nChapter 4 Sound 44") == []  # a gap: not trusted


def test_boxes_repeated_titles_and_spaced_headings():
    text = "Our Environment\n\nPlants make food.\n\n## Q U E S T I O N S\n\n1. What is a food chain?\n\n![Image]()\n\n*A question mark.*\n\nOur Environment\n\n## 13.2 Waste\n\nWe make waste.\n\n<table><tr><td colspan=\"2\">QUESTIONS</td></tr><tr><td>1.</td><td>Why is ozone important?</td></tr></table>\n\nOur Environment\n\nThe end."
    left, qs = library.split_exercises(library.clean(text))
    assert left.split("\n\n") == ["Plants make food.", "## 13.2 Waste", "We make waste.", "The end."] and qs == ["What is a food chain?", "Why is ozone important?"]


def test_descriptions_of_pictures_never_become_the_lesson():
    text = "Current flows.\n\n![Image]()\n\n*The image shows a circuit.\n\n## Analysis\n\n- R1 is in series.\n\n**Answering Potential Questions:**\n\nThe current splits.*\n\n![Image]()\n\n*A fan.*\n\nOhm found a rule.\n\n![Image]()\n\n*Never closed\n\n## 11.5 Factors\n\nWires differ."
    assert library.clean(text).split("\n\n") == ["Current flows.", "Ohm found a rule.", "## 11.5 Factors", "Wires differ."]


def test_maths_marks_and_line_breaks_are_read():
    from app.pipeline import plain_math
    assert plain_math(r"the resistor \( R_1 \) is") == "the resistor R₁ is"
    assert plain_math("as\n$$\n\\begin{aligned}\nI &= \\sqrt{9} \\\\\n&= 3\n\\end{aligned}\n$$") == "as\nI = √9 = 3"


def test_chapter_number_is_not_a_topic():
    assert library.clean("## CHAPTER 11\n\nElectricity is useful.").strip() == "Electricity is useful."


def test_drawings_are_kept_and_decorations_are_not(tmp_path):
    import base64
    from app import pipeline
    img = lambda w, h: "![Image](data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff\xc0\x00\x11\x08" + h.to_bytes(2, "big") + w.to_bytes(2, "big") + b"\x03" + b"\0" * 12).decode() + ")"
    text = f"Look at Fig. 1.1 below.\n\n{img(300, 200)}\n\n*The image shows a circuit.*\n\nFigure 1.1 A circuit\n\n## 1.2 Heat\n\n{img(300, 200)}\n\n*A large question mark.*\n\nWires get hot when current flows."
    marked = library.take_figures(text, tmp_path)
    assert library.read(tmp_path / "figures.json") == {"1": {"w": 300, "h": 200, "caption": "Figure 1.1 A circuit"}} and (tmp_path / "fig1.jpg").exists() and not (tmp_path / "fig2.jpg").exists()
    paras = pipeline.split_paragraphs(library.clean(marked))
    assert paras == [["Look at Fig. 1.1 below."], ["⟦1⟧"], ["# 1.2 Heat"], ["Wires get hot when current flows."]]
    assert library.with_figures({"paragraphs": [[pipeline.fixed("⟦1⟧")]]}, tmp_path)["paragraphs"][0][0] == {"figure": 1, "w": 300, "h": 200, "caption": "Figure 1.1 A circuit"}


def test_a_prepared_chapter_opens_without_sarvam(site, monkeypatch, tmp_path):
    from app import store
    monkeypatch.setattr(store, "PATH", tmp_path / "books.db")
    monkeypatch.setattr(library, "start", lambda *a: None)
    monkeypatch.setattr(sarvam, "read_pdf", lambda *a: pytest.fail("a prepared chapter was read again"))
    data = pdf(3)
    def book(raw):
        id = library.add([("a.pdf", raw)], "Science", "en")
        library.set_chapters(id, [{"title": "Heat", "from": 1, "to": 3}])
        return id, tmp_path / "lib" / id
    first, here = book(data)
    at = here / "1-3"
    at.mkdir()
    library.write(at / "chapter.json", {"lang": "en", "sections": [{"title": "Heat", "topic": "", "lines": 1, "paras": [["It is hot."]]}], "exercises": []})
    library.write(at / "figures.json", {"1": {"w": 9, "h": 9, "caption": ""}}); (at / "fig1.jpg").write_bytes(JPEG)
    library.write(at / "s0.json", {"id": "old", "book": "old", "paragraphs": []})
    store.save(*library.find(first, "1-3"), "claude", ["s0"])
    second, there = book(data)
    library.read_chapter(second, "1-3")
    page = library.read(there / "1-3" / "s0.json")
    assert page["id"] == f"b/{second}/1-3/0" and page["book"] == "Science" and site.get(f"/api/books/{second}/1-3/fig/1").content == JPEG
    assert site.get(f"/api/books/{second}/1-3/fig/2").status_code == 404
    other, _ = book(pdf(3, [("x", 1)]))
    assert not store.fill(*library.find(other, "1-3"))
    monkeypatch.setattr(store, "PACK", tmp_path / "prepared.txt")  # the same chapter, sent to a host as one private file
    store.PACK.write_text(store.pack())
    monkeypatch.setattr(store, "PATH", tmp_path / "host.db")
    assert store.unpack() == 1 and store.unpack() == 0
    third, _ = book(data)
    assert store.fill(*library.find(third, "1-3")) == "Heat"
    monkeypatch.setattr(store, "PATH", tmp_path / "bad.db")
    store.PACK.write_text("not a pack")
    assert store.unpack() == 0


def test_digital_library_opens_a_book_without_looking_for_chapters(site, monkeypatch, tmp_path):
    from app import catalog, store
    monkeypatch.setattr(store, "PATH", tmp_path / "books.db"); monkeypatch.setattr(catalog, "ROOT", tmp_path / "book")
    monkeypatch.setattr(library, "start", lambda *a: pytest.fail("nothing needs to be looked for"))
    catalog._seen.update(at=0.0)
    names = site.get("/api/library").json()["books"]  # a public site has no such folder, only the names
    assert len(names) == 126 and not any(b["here"] or b["ready"] for b in names)
    assert site.post(f"/api/library/{names[0]['id']}").status_code == 404
    for at, names in (("Class 11/Physics/Physics Part-1 [English]", ["01 UNITS AND MEASUREMENT", "02 Chapter 3", "10 Answers"]), ("Class 11/Hindi/Aroh [Hindi]", ["01 Namak"]), ("Class 11/Physics/Tabiyaat [Urdu]", ["01 Chapter-1"])):
        (tmp_path / "book" / at).mkdir(parents=True)
        for n in names:
            (tmp_path / "book" / at / f"{n}.pdf").write_bytes(pdf(2))
    catalog._seen.update(at=0.0)
    [b] = site.get("/api/library").json()["books"]
    assert (b["title"], b["class"], b["lang"], b["chapters"]) == ("Physics Part 1", 11, "en", 2) and "files" not in b
    id = site.post(f"/api/library/{b['id']}").json()["id"]
    view = site.get(f"/api/books/{id}").json()
    assert view["state"] == "ready" and [(c["title"], c["from"], c["to"]) for c in view["chapters"]] == [("Units and Measurement", 1, 2), ("Chapter 3", 3, 4)]
    assert site.post(f"/api/library/{b['id']}").json()["id"] == id and site.post("/api/library/nope").status_code == 404
    catalog._seen.update(at=0.0)


def test_written_parts_get_cards_and_our_own_drawings():
    from tools import stored
    part = {"paras": [["# 1.1 HEAT", "Why is it hot?"], ["\u27e61\u27e7"], ["It is hot.", "Q = It"]]}
    text = """:: ask
यह गर्म क्यों है?
यह hot क्यों है?
Why is it {hot|गर्म}?

:: draw ohm
:: idea
यह गर्म है।
यह hot है।
It is {hot|गर्म}.

X: 1
I: Q=charge,Q
H: 1.1 HEAT | गर्मी | Heat | Heat"""
    page, wrong = stored.build(part, text, {})
    assert not wrong and page["ink"] == {"Q": ["charge", "Q"]}
    assert [[next(iter(s)) for s in p] for p in page["paragraphs"]] == [["heading"], ["block", "levels"], ["drawing"], ["block", "levels", "formula"]]
    assert page["paragraphs"][0][0]["names"] == ["गर्मी", "Heat", "Heat"] and page["paragraphs"][1][0] == {"block": "ask"}
    assert any("no such drawing" in w for w in stored.build(part, text.replace("draw ohm", "draw cat"), {})[1])


def test_the_band_over_a_chapter_and_wrong_captions_are_left_out(tmp_path):
    import base64
    img = lambda w, h: "![Image](data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff\xc0\x00\x11\x08" + h.to_bytes(2, "big") + w.to_bytes(2, "big") + b"\x03" + b"\0" * 12).decode() + ")"
    library.take_figures(f"# Plants\n\n{img(1200, 504)}\n\n*Green and orange stripes.*\n\nPlants need light.\n\n{img(300, 200)}\n\nFigure 1.1 185\n", tmp_path)
    assert library.read(tmp_path / "figures.json") == {"1": {"w": 300, "h": 200, "caption": "Figure 1.1"}}


def test_a_pdf_is_read_on_this_computer():
    from tools import readpdf
    word = lambda x, x2, y, y2, t: (str(x), str(y), str(x2), str(y2), t)
    assert readpdf.join([word(0, 8, 0, 10, "H"), word(8, 11, 6, 12, "2"), word(11.2, 18, 0, 10, "O")]) == "H₂O"
    assert readpdf.join([word(0, 12, 0, 10, "Ba"), word(12, 18, -2, 4, "2+")]) == "Ba²⁺"
    assert readpdf.join([word(0, 12, 0, 10, "Zn"), word(15, 19, -2, 4, "+"), word(22, 30, 0, 10, "CO")]) == "Zn + CO"  # a small plus is not a charge
    ch = readpdf.chapter("# 1.1 Salts\n\nSalt is common.\n\n# QUESTIONS\n\n1. What is the salt that we eat every day?\n\n# 1.2 Acids\n\nLemon juice is sour.")
    assert ch["exercises"] == ["What is the salt that we eat every day?"]
    assert not any("we eat" in s for sec in ch["sections"] for p in sec["paras"] for s in p)


def test_a_chemical_equation_is_shown_as_a_formula():
    assert pipeline.is_formula("2Cu + O₂ →[Heat] 2CuO   (1.28)")
    assert pipeline.is_formula("Magnesium + Oxygen → Magnesium oxide")
    assert not pipeline.is_formula("The arrow → shows what the reactants turn into.")


def test_an_uploaded_page_gets_cards_a_drawing_and_headings_in_each_language(monkeypatch):
    from app import dress
    paras = [["# 11.4 OHM'S LAW"], ["Is there a relation between V and I?", "Let us find out."], ["# Activity 11.1"], ["Is the bulb on?"],
             ["We saw this earlier in class.", "Ohm's law says that V is proportional to I at a constant temperature.", "It is useful."], ["⟦1⟧"]]
    monkeypatch.setattr(sarvam, "each", lambda lines, ask: [.95 if ("Ohm's law says" if "definition" in ask else "bulb") in l else .1 for l in lines])
    monkeypatch.setattr(sarvam, "choose", lambda state, ask, options: {"ohm": .9, "none": .1} if "none" in options else {k: float(k == "p4") for k in options})
    answers = {"1. 11.4 Ohm's law": {"hindi": "1. 11.4 ओम का नियम", "mixed": "11.4 Ohm का law", "english": "x"}, "1. A circuit in Fig 2": {"hindi": "एक circuit", "mixed": "", "english": "A circuit"},
               "1. A circuit": {"hindi": "एक circuit", "mixed": "एक circuit", "english": "A circuit"}}
    monkeypatch.setattr(sarvam, "chat_json", lambda s, u, **k: {"1": answers.get(u)})
    todo = dress.plan(paras, False, {"1": "A circuit"}, set(), None)
    page = {"paragraphs": [[{"heading": s[2:]} if s[0] == "#" else {"figure": 1, "caption": "A circuit"} if s[0] == "⟦" else {"levels": [s] * 5} for s in p] for p in paras]}
    dress.put_on(page, todo)
    said = [[s.get("block") or s.get("drawing") or s.get("heading") or s.get("figure") or s["levels"][0][:10] for s in p] for p in page["paragraphs"]]
    assert said == [["11.4 OHM'S LAW"], ["ask", "Is there a"], ["Let us fin"], ["Activity 11.1"], ["steps", "Is the bul"], ["We saw thi"], ["idea", "Ohm's law "], ["It is usef"], ["ohm"], [1]]
    assert page["paragraphs"][0][0]["names"] == ["11.4 ओम का नियम", "11.4 Ohm का law", "11.4 Ohm's law"]
    assert page["paragraphs"][3][0]["names"] == ["क्रियाकलाप 11.1", "Activity 11.1", "Activity 11.1"]
    assert dress.name_one("A circuit in Fig 2", False) is None  # its number was lost
    assert page["paragraphs"][-1][0]["caption_hi"] == "एक circuit"
    monkeypatch.setattr(sarvam, "choose", lambda *a: {"ohm": .6, "none": .4})
    assert dress.pick_drawing(paras, set()) is None  # not sure enough


def test_every_drawing_prism_may_choose_exists():
    import re
    from pathlib import Path
    from app import dress
    made = set(re.findall(r"^    (\w+): ", "\n".join(f.read_text("utf-8") for f in Path("static").glob("drawings*.js")), re.M))
    assert set(dress.DRAWINGS) <= made


def test_a_chapter_is_named_after_its_real_heading():
    assert library.name_in("## CHAPTER 9\n\n![fig](1)\n\n## Light – Reflection and Refraction\n\nWe see.") == "Light – Reflection and Refraction"
    assert library.name_in("## हल\n\nV = 12\n\n## 11.3 विद्युत परिपथ आरेख\n\nपाठ।") is None
    assert library.name_in("## QUESTION\n\n1. Why?\n\n## Activity 12.2\n\nTake a magnet.") is None
    described = "![fig](1)\n\n*The image shows a mirror.\n\n### Detailed Description:\n\n1. **Mirror**: it is flat.*\n\n## Light\n\nWe see."
    assert library.name_in(library.without_pictures(described)) == "Light"


def test_a_heading_keeps_the_right_science_name(monkeypatch):
    from app import dress
    said = {"hindi": "प्रकाश का विवर्तन", "mixed": "Light का refraction", "english": "Refraction of Light"}
    monkeypatch.setattr(sarvam, "chat_json", lambda s, u, **k: {"1": said})
    assert dress.name_one("Refraction of Light", False) is None  # that is diffraction
    said["hindi"] = "प्रकाश का अपवर्तन"
    assert dress.name_one("Refraction of Light", False)[0] == "प्रकाश का अपवर्तन"


def test_worked_lines_and_corner_labels():
    text = library.clean("More to Know!\n\nकार्य है—\n* W = VQ *\n* = 12 V × 2 C = 24 J *\n\nयह ऊर्जा है।")
    assert [l for l in text.splitlines() if l.strip()] == ["कार्य है—", "W = VQ", "= 12 V × 2 C = 24 J", "यह ऊर्जा है।"]


def test_a_drawing_waits_for_the_end_of_an_activity():
    from app import dress
    page = {"paragraphs": [[{"heading": "Activity 1"}], [{"levels": ["a"]}], [{"levels": ["b"]}], [{"levels": ["c"]}]]}
    dress.put_on(page, {"names": None, "cards": None, "steps": {1: 2}, "drawing": ("ohm", 1)})
    assert page["paragraphs"][1:] == [[{"block": "steps"}, {"levels": ["a"]}, {"levels": ["b"]}], [{"drawing": "ohm"}], [{"levels": ["c"]}]]


def test_hindi_in_english_letters_is_sent_back():
    from app import checks
    assert checks.language_problems("Chalo, इन laws को याद कर लें।", False) and not checks.language_problems("चलो, इन laws को याद कर लें।", False)


def test_a_full_shelf_and_a_small_host_say_so(site, monkeypatch):
    from app import space
    send = lambda: site.post("/api/books", files={"files": ("a.pdf", pdf(), "application/pdf")}, data={"title": "A", "lang": "en"})
    monkeypatch.setattr(space, "MAX_STORE", 10)
    r = send()
    assert r.status_code == 422 and "shelf" in r.json()["detail"]
    monkeypatch.setattr(main, "MAX_UPLOAD", 100)
    r = send()
    assert r.status_code == 413 and site.get("/api/health").json()["max_mb"] == 0
    monkeypatch.setattr(space, "KEEPS", False)
    assert site.get("/api/health").json()["keeps"] is False


def test_the_days_total_outlives_a_restart(site, monkeypatch):
    monkeypatch.setattr(main, "TOTAL", 1)
    monkeypatch.setattr(main, "VISITOR", "x-real-ip")
    monkeypatch.setattr(sarvam, "speak", lambda *a: b"x")
    say = lambda ip: site.post("/api/speak", data={"text": "a", "lang": "en-IN"}, headers={"x-real-ip": ip}).status_code
    assert say("1.1.1.1") == 200
    main._used.clear()  # a restart
    assert say("2.2.2.2") == 429
    assert "1.1.1.1" not in main.SPENT.read_text()


def test_saved_sound_leaves_room_for_books(monkeypatch, tmp_path):
    from app import space
    monkeypatch.setattr(sarvam, "CACHE", tmp_path)
    monkeypatch.setattr(space, "MAX_STORE", 40)
    assert sarvam._cached("tts", b"a", lambda: b"123456") == b"123456"
    assert sarvam._cached("tts", b"b", lambda: b"123456") == b"123456"
    assert space.size(tmp_path) == 6


def test_a_page_full_of_drawing_is_not_searched_for_chapters():
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import DecodedStreamObject, NameObject
    w = PdfWriter()
    for data in (b"0 0 m 1 1 l S\n", b"0 0 m 1 1 l S\n" * 40000):
        s = DecodedStreamObject(); s.set_data(data)
        w.add_blank_page(100, 100)[NameObject("/Contents")] = w._add_object(s)
    f = io.BytesIO(); w.write(f)
    pages = PdfReader(f).pages
    assert library.weight(pages[0]) < 400_000 < library.weight(pages[1])
    assert library.page_texts(PdfReader(f), 2) == ["", ""]


@pytest.fixture
def printed(site, monkeypatch):
    """A one-file chapter of two pages, and a count of what was read and written."""
    did = {"read": 0, "written": 0}

    def read_pdf(data, lang):
        did["read"] += 1
        return f"## Plants\n\nPage {data} says that plants make food."

    def build(paras, id, title, hindi, cache, tell):
        did["written"] += 1
        time.sleep(.15)
        return {"id": id, "title": title, "source": "en", "paragraphs": [[pipeline.fixed(s) or {"levels": [s] * 5, "words": []} for s in p] for p in paras], "glossary": {}, "terms": [], "check": [], "recall": [], "question": None}
    monkeypatch.setattr(library, "cut", lambda here, first, last: first)
    monkeypatch.setattr(sarvam, "read_pdf", read_pdf)
    monkeypatch.setattr(pipeline, "build", build)
    monkeypatch.setattr(library, "look", lambda id: library.set_chapters(id, [{"title": library.read(library.folder(id) / "book.json")["title"], "from": 1, "to": 2}]))

    def add(data, title):
        id = site.post("/api/books", files={"files": ("a.pdf", data)}, data={"title": title, "lang": "en"}).json()["id"]
        wait(lambda: site.get(f"/api/books/{id}").json(), lambda r: r["state"] == "ready")
        site.post(f"/api/books/{id}/1-2/read")
        wait(lambda: site.get(f"/api/books/{id}").json(), lambda r: r["chapters"][0]["state"] == "ready")
        return id
    return did, add


def official(monkeypatch, data):
    import hashlib
    monkeypatch.setattr(shared, "known", lambda: {hashlib.sha256(data).hexdigest()[:20]})


def test_two_students_with_the_same_official_book_wait_for_one_writing(site, monkeypatch, printed):
    did, add = printed
    book = pdf(2)
    official(monkeypatch, book)
    a, b = add(book, "Asha's book"), add(book, "My Science")
    for id in (a, b):
        page = wait(lambda: site.get(f"/api/books/{id}/1-2/0"), lambda r: r.status_code == 200).json()
        assert page["id"] == f"b/{id}/1-2/0" and page["paragraphs"][1][0]["levels"][4] == "Page 1 says that plants make food."
    assert page["book"] == "My Science" and did["written"] == 1 and did["read"] == 2
    kept = "".join(f.read_text("utf-8") for f in (library.ROOT / "shared").rglob("*.json"))
    assert "Asha" not in kept and a not in kept and b not in kept
    # later, after the first student has deleted the book, a third one finds the page ready and pays nothing for it
    site.delete(f"/api/books/{a}")
    c = add(book, "Third")
    assert site.get(f"/api/books/{c}").json()["chapters"][0]["sections"][0]["state"] == "ready"
    library.make_section(b, "1-2", 1)
    spent = dict(main._used)
    assert site.post(f"/api/books/{c}/1-2/1").json()["state"] == "ready"
    assert did["written"] == 2 and spent == dict(main._used)


def test_a_students_own_pdf_is_never_shared(site, monkeypatch, printed):
    did, add = printed
    book = pdf(2)
    official(monkeypatch, b"another file")
    for title in ("One", "Two"):
        id = add(book, title)
        wait(lambda: site.get(f"/api/books/{id}/1-2/0"), lambda r: r.status_code == 200)
    assert did["written"] == 2 and not (library.ROOT / "shared").exists()


def test_a_bad_page_is_not_kept_for_others(site, monkeypatch, printed):
    did, add = printed
    book, build = pdf(2), pipeline.build
    official(monkeypatch, book)

    def bad(*a, **k):
        out = build(*a, **k)
        return out | {"paragraphs": [[s | {"flags": {"l1": ["lost a number"]}} if "levels" in s else s for s in p] for p in out["paragraphs"]]}
    monkeypatch.setattr(pipeline, "build", bad)
    id = add(book, "One")
    wait(lambda: site.get(f"/api/books/{id}/1-2/0"), lambda r: r.status_code == 200)
    assert not list((library.ROOT / "shared").rglob("s*.json"))


def test_the_list_of_official_books_holds_no_text():
    assert all(len(x) == 20 and set(x) <= set("0123456789abcdef") for x in shared.LIST.read_text().split())


def test_warehouse_pages_travel_in_the_private_file(monkeypatch, tmp_path):
    import base64, gzip
    from app import store
    monkeypatch.setattr(store, "PATH", tmp_path / "a.db")
    monkeypatch.setattr(store, "PACK", tmp_path / "prepared.txt")
    here, there, box = tmp_path / "here", tmp_path / "there", "0123456789abcdef0123-hi"
    (here / box).mkdir(parents=True)
    page = {"part": {}, "lang": "hi", "name": "", "page": {"paragraphs": [[{"figure": 101}], [{"figure": 102}, {"levels": ["क"] * 5}]]}}
    library.write(here / box / "s0.json", page); library.write(here / box / "e0.json", [{"hi": "क्यों?", "en": "Why?"}])
    (here / box / "p0.md").write_text("the book's text"); (here / box / "fig101.jpg").write_bytes(JPEG); (here / box / "fig102.jpg").write_bytes(JPEG * 4000)
    store.PACK.write_text(store.pack(here, 60_000, lambda f: f.read_bytes()))
    monkeypatch.setattr(store, "PATH", tmp_path / "b.db")
    store.unpack(there)
    assert sorted(f.name for f in (there / box).iterdir()) == ["e0.json", "fig101.jpg", "s0.json"]
    assert library.read(there / box / "s0.json")["page"]["paragraphs"] == [[{"figure": 101}], [{"levels": ["क"] * 5}]]  # no room for the big one
    monkeypatch.setattr(store, "PATH", tmp_path / "c.db")  # a file made before the warehouse still opens
    store.PACK.write_text(base64.b64encode(gzip.compress(json.dumps([{"sha": "x", "book": "B", "title": "T", "data": "{}", "parts": []}]).encode())).decode())
    assert store.unpack(there) == 1


def test_the_private_file_can_be_split_and_a_bad_piece_stops_nothing(monkeypatch, tmp_path):
    from app import store
    monkeypatch.setattr(store, "PATH", tmp_path / "a.db")
    monkeypatch.setattr(store, "PACK", tmp_path / "prepared.txt")
    here, there, one, two = tmp_path / "here", tmp_path / "there", "0" * 20 + "-hi", "1" * 20 + "-en"
    for box in (one, two):
        (here / box).mkdir(parents=True)
        library.write(here / box / "s0.json", {"part": {}, "lang": "hi", "name": "", "page": {"paragraphs": [[{"levels": ["क"] * 5, "scores": {"l1": .9}}]]}})
    store.PACK.write_text(store.pack(here, only={one}))
    (tmp_path / "prepared-2.txt").write_text("cut off")
    (tmp_path / "prepared-3.txt").write_text(store.pack(here, only={two}, chapters=False))
    monkeypatch.setattr(store, "PATH", tmp_path / "b.db")
    store.unpack(there)
    assert sorted(f.parent.name for f in there.glob("*/s0.json")) == [one, two]
    assert library.read(there / two / "s0.json")["page"]["paragraphs"] == [[{"levels": ["क"] * 5}]]


def test_the_code_printed_beside_a_chapters_name_is_not_part_of_the_lesson():
    text = library.without_pictures("# जीव जनन कैसे करते हैं\n\n1065CH08\n\nजीव जनन क्यों करते हैं 1065CH08?")
    assert "1065CH08" not in text and "जीव जनन क्यों करते हैं?" in text


def test_an_official_chapter_file_is_opened_without_searching_for_chapters(site, monkeypatch):
    def search(*a):
        raise AssertionError("searched")
    book = pdf(3)
    official(monkeypatch, book)
    monkeypatch.setattr(library, "from_bookmarks", search)
    monkeypatch.setattr(library, "from_contents", search)
    id = site.post("/api/books", files={"files": ("a.pdf", book)}, data={"title": "Light", "lang": "en"}).json()["id"]
    b = wait(lambda: site.get(f"/api/books/{id}").json(), lambda r: r["state"] == "ready")
    assert [(c["title"], c["from"], c["to"]) for c in b["chapters"]] == [("Light", 1, 3)] and b["sure"]


def test_numbers_in_words_are_the_same_numbers():
    from app import checks
    for a, b in (("सोलहवीं शताब्दी तक", "By the 16th century"), ("कक्षा आठवीं में", "in Class 8"), ("दो पिंड", "2 bodies"), ("पाँचवीं बार", "the fifth time")):
        assert not checks.numbers_changed(a, b), a
    for a, b in (("सोलहवीं शताब्दी", "15th century"), ("एकसमान", "1 thing"), ("सौर", "100 suns")):
        assert checks.numbers_changed(a, b), a


def test_a_caption_without_the_word_figure_leaves_the_sentence(tmp_path):
    import base64
    size = b"\xff\xd8\xff\xc0\x00\x11\x08" + (300).to_bytes(2, "big") * 2 + b"\x03" + bytes(12)
    pic = f"![x](data:image/jpeg;base64,{base64.b64encode(size).decode()})"
    text = library.without_pictures(library.take_figures(f"AB तथा CD ग्रह के द्वारा\n\n{pic}\n\n*1.4 ग्रह की कक्षा*\n\nतय की गई दूरियाँ हैं।", tmp_path, 1))
    assert "1.4" not in text and "तय की गई" in text
    assert library.read(tmp_path / "figures1.json")["101"]["caption"] == "1.4 ग्रह की कक्षा"


def test_line_names_are_not_words_but_half_words_are_caught():
    from app.checks import language_problems as say
    assert not say("किरण AN और AB की दूरी देखो", False)
    assert say("ab force लगाओ", False) and say("an object रखो", False)
    assert say("light सरल रेखा में gमन करता है", False) and not say("दो planetों की दूरी", False)


def test_the_page_offset_needs_few_pages_when_they_agree(monkeypatch, tmp_path):
    asked = []
    contents = "1. गति 1\n2. बल 16\n3. ऊष्मा 30"
    pages = ["cover"] * 9 + [contents] + [f"lesson\n{n}" for n in range(1, 51)]
    monkeypatch.setattr(library, "page_texts", lambda pdf, last: asked.append(last) or pages[:last])
    monkeypatch.setattr(library.sarvam, "read_pdf", lambda *a: contents)
    monkeypatch.setattr(library, "cut", lambda *a: b"")
    found, sure = library.from_contents(type("P", (), {"pages": pages}), tmp_path, "hi")
    assert [c["from"] for c in found] == [11, 26, 40] and sure and asked == [30]

import asyncio, json, logging, os, re, shutil, threading, time
from collections import defaultdict
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import catalog, library, prompts, sarvam, space, store


@asynccontextmanager
async def daily(_):
    """Books are deleted on time even when nobody visits."""
    async def clean():
        while True:
            try:
                await asyncio.to_thread(library.sweep)
            except Exception:
                logging.exception("could not delete old books")
            await asyncio.sleep(3600)
    store.unpack(library.ROOT / "shared")
    task = asyncio.create_task(clean())
    yield
    task.cancel()


app = FastAPI(title="Dheere", lifespan=daily)
CHAPTERS = Path("data/chapters")
LIMIT = int(os.getenv("DAILY_LIMIT") or 40)
TOTAL = int(os.getenv("DAILY_TOTAL") or 600)  # all visitors together
MAX_UPLOAD = library.MAX_BYTES
VISITOR = os.getenv("VISITOR_HEADER")  # the header in which the host puts a visitor's address
SPENT = space.DATA / ".library" / "spent.json"
_used: dict = defaultdict(int)
_count = threading.Lock()


def spent_today(day: int) -> int:
    """The day's total outlives a restart, or a host that restarts often would have no daily limit. No addresses are saved."""
    try:
        saved = json.loads(SPENT.read_text())
        return int(saved["total"]) if saved["day"] == day else 0
    except (OSError, ValueError, KeyError, TypeError):
        return 0


def spend(request: Request, cost: int = 1):
    """Protects your credits on a public link."""
    if not sarvam.live():
        raise HTTPException(503, "Server पर Sarvam key नहीं है।")
    day = int(time.time() // 86400)
    for k in [k for k in _used if k[0] != day]:
        del _used[k]
    who = VISITOR and request.headers.get(VISITOR) or (request.client.host if request.client else "?")
    key, everyone = (day, who), (day, "all")
    with _count:
        if everyone not in _used:
            _used[everyone] = spent_today(day)
        if _used[key] + cost > LIMIT or _used[everyone] + cost > TOTAL:
            raise HTTPException(429, "आज की limit पूरी हो गई। कल फिर कोशिश करो।")
        _used[key] += cost
        _used[everyone] += cost
        SPENT.parent.mkdir(parents=True, exist_ok=True)
        library.write(SPENT, {"day": day, "total": _used[everyone]})


def load(id: str) -> dict:
    path = CHAPTERS / f"{id}.json"
    if not re.fullmatch(r"[a-z0-9-]+", id) or not path.exists():
        raise HTTPException(404, "यह chapter नहीं मिला।")
    return json.loads(path.read_text(encoding="utf-8"))


def call(fn, *args):
    try:
        return fn(*args)
    except Exception:
        logging.exception("Sarvam call failed")
        raise HTTPException(502, "Sarvam से जवाब नहीं आया। थोड़ी देर में फिर कोशिश करो।")


def mark(user: str) -> dict:
    for _ in range(2):
        r = sarvam.chat_json(prompts.ANSWER, user, cache=False)
        if "exam_english" in r:
            return r
    raise ValueError("the reply had no exam_english")


def asked(chapter: str, n: int) -> tuple[str, str]:
    """The question a student is answering, and the part of the book that answers it."""
    if m := re.fullmatch(r"b/([0-9a-f]{32})/(\d+-\d+)/(\d+|exercises|e\d+)", chapter):
        id, key, part = m.groups()
        made = mine(library.find, id, key)[0] / key / (f"s{part}.json" if part.isdigit() else f"{part}.json")
        if not made.exists():
            raise HTTPException(404, "यह हिस्सा नहीं मिला।")
        c = library.read(made)
        if not part.isdigit():
            if n >= len(c):
                raise HTTPException(404, "यह सवाल नहीं मिला।")
            own = library.read(made.parent / "chapter.json")["lang"] or ("en" if c[n]["en"] else "hi")
            return c[n]["en"] or c[n]["hi"], library.passage_for(id, key, c[n][own])
    else:
        c = load(chapter)
    if not c.get("question"):
        raise HTTPException(404, "इस chapter में सवाल नहीं है।")
    return c["question"]["en"], " ".join(s.get("formula") or s["levels"][4] for p in c["paragraphs"] for s in p if "formula" in s or "levels" in s)


@app.middleware("http")
async def guard(request: Request, call_next):
    if int(request.headers.get("content-length") or 0) > MAX_UPLOAD + 100_000:
        return JSONResponse({"detail": f"{MAX_UPLOAD // 1_000_000} MB से छोटी file डालो।"}, 413)
    r = await call_next(request)
    r.headers["Referrer-Policy"] = "same-origin"  # a book's link is its key
    r.headers["X-Content-Type-Options"] = "nosniff"
    return r


@app.get("/api/health")
def health():
    return {"live": sarvam.live(), "max_mb": MAX_UPLOAD // 1_000_000, "keeps": space.KEEPS}


@app.get("/api/chapters/{id}")
def chapter(id: str):
    return load(id)


@app.post("/api/speak")
def speak(request: Request, text: str = Form(max_length=600), lang: str = Form(pattern="^(hi|en)-IN$")):
    spend(request)
    return Response(call(sarvam.speak, text, lang), media_type="audio/wav")


@app.post("/api/answer")
def answer(request: Request, chapter: str = Form(), text: str = Form("", max_length=1500),
           audio: UploadFile | None = File(None), n: int = Form(0, ge=0)):
    question, passage = asked(chapter, n)
    spend(request)
    said = text.strip()
    if audio:
        data = audio.file.read(5_000_001)
        if len(data) > 5_000_000:
            raise HTTPException(413, "Recording 30 seconds से छोटी रखो।")
        mime = (audio.content_type or "audio/webm").split(";")[0]
        said = call(sarvam.listen, data, "answer." + mime.split("/")[-1], mime).strip()
    if not said:
        raise HTTPException(422, "आवाज़ साफ़ नहीं आई। फिर से बोलो या लिख दो।")
    # Plain text on purpose: given JSON, the model repeats it back instead of answering.
    user = f"Question: {question}\nTextbook passage: {passage}\nThe student said: {said}"
    r = call(mark, user)
    return {"said": said, "exam_english": str(r.get("exam_english", "")), "fix": str(r.get("fix", "")),
            "got": [str(x) for x in r.get("got", [])][:5], "missed": [str(x) for x in r.get("missed", [])][:5]}


# ---------- a student's own book ----------
def mine(fn, *args):
    try:
        return fn(*args)
    except KeyError:
        raise HTTPException(404, "यह किताब नहीं मिली। शायद वह server से हट गई। PDF फिर से डालो।")
    except library.Problem as e:
        raise HTTPException(422, str(e))


@app.post("/api/books")
def add_book(request: Request, files: list[UploadFile] = File(max_length=library.MAX_FILES), title: str = Form(min_length=1, max_length=80), lang: str = Form(pattern="^(hi|en)$")):
    data, left = [], MAX_UPLOAD
    for f in files:
        data.append(f.file.read(left + 1))
        left -= len(data[-1])
        if left < 0:
            raise HTTPException(413, f"{MAX_UPLOAD // 1_000_000} MB से छोटी file डालो।")
    spend(request, 2)
    if all(d.startswith(b"\xff\xd8") for d in data):
        books = [("photos.pdf", mine(library.photos_to_pdf, data))]
    elif len(data) == 1 and data[0].startswith(b"PK"):
        books = mine(library.unzip, data[0])
    else:
        books = [(f.filename or "book.pdf", d) for f, d in zip(files, data)]
    return {"id": mine(library.add, books, title.strip() or "मेरी किताब", lang)}


@app.get("/api/library")
def digital_library():
    return {"books": catalog.shelf()}


@app.post("/api/library/{id}")
def open_library_book(id: str):
    return {"id": mine(catalog.open_book, id)}


@app.get("/api/books/{id}")
def book(id: str):
    return mine(library.view, id)


@app.get("/api/books/{id}/pdf")
def book_pdf(id: str):
    here = mine(library.folder, id)
    files = library.read(here / "book.json")["files"]
    if len(files) > 1:
        raise HTTPException(404, "यह किताब कई PDF में है। Chapter खोलकर उसका पन्ना देखो।")
    return FileResponse(here / files[0]["file"], media_type="application/pdf", content_disposition_type="inline")


@app.get("/api/books/{id}/{key}/pdf")
def chapter_pdf(id: str, key: str, p: int | None = None):
    """Only this chapter's pages, or one page of it, so a phone does not fetch the whole book."""
    here, _, c = mine(library.find, id, key)
    first, last = (c["from"], c["to"]) if p is None else (min(max(p, c["from"]), c["to"]),) * 2
    return Response(library.cut(here, first, last), media_type="application/pdf")


@app.get("/api/books/{id}/{key}/fig/{n}")
def figure(id: str, key: str, n: int):
    here, _, _ = mine(library.find, id, key)
    if not (here / key / f"fig{n}.jpg").exists():
        raise HTTPException(404, "यह चित्र नहीं मिला।")
    pic = (here / key / f"fig{n}.jpg").read_bytes()  # pictures from the private file are WebP inside
    return Response(pic, media_type="image/webp" if pic[8:12] == b"WEBP" else "image/jpeg", headers={"Cache-Control": "private, max-age=86400"})


@app.delete("/api/books/{id}")
def remove_book(id: str):
    shutil.rmtree(mine(library.folder, id))
    return {"ok": True}


class Row(BaseModel):
    title: str = Field(max_length=200)
    start: int
    end: int


@app.put("/api/books/{id}/chapters")
def edit_chapters(id: str, rows: list[Row]):
    mine(library.set_chapters, id, [{"title": r.title, "from": r.start, "to": r.end} for r in rows[:200]])
    return mine(library.view, id)


@app.post("/api/books/{id}/{key}/read")
def read_chapter(request: Request, id: str, key: str):
    here, _, c = mine(library.find, id, key)
    if library.state((id, key), here / key / "chapter.json")["state"] in ("none", "failed"):
        spend(request, 2)
        library.start((id, key), library.read_chapter, id, key)
    return mine(library.view, id)


def part(id: str, key: str, k: str):
    """One section or the exercises: its place in the chapter, and how far it is."""
    here, book, c = mine(library.find, id, key)
    path = here / key / "chapter.json"
    if not path.exists() or not re.fullmatch(r"\d{1,3}|exercises|e\d{1,3}", k):
        raise HTTPException(404, "पहले इस chapter को खोलो।")
    ch = library.read(path)
    number = None if k == "exercises" else int(k.removeprefix("e"))
    if not ch["exercises"] if number is None else number >= len(ch["sections"]) or k[0] == "e" and not ch["sections"][number].get("asked"):
        raise HTTPException(404, "यह हिस्सा नहीं मिला।")
    job = (id, key, number if k.isdigit() else k)
    made = here / key / (f"s{number}.json" if k.isdigit() else f"{k}.json")
    page = {"paged": True, "page": c["from"] + number, "asked": len(ch["sections"][number].get("asked", []))} if ch.get("pages") and number is not None else {}
    return job, made, page | {"book": book["title"], "title": c["title"], "of": len(ch["sections"]), "exercises": len(ch["exercises"])}, ch


@app.post("/api/books/{id}/{key}/{k}")
def make_part(request: Request, id: str, key: str, k: str):
    job, made, _, _ = part(id, key, k)
    if library.state(job, made)["state"] in ("none", "failed") and not library.borrow(*job):  # a page from the warehouse costs nothing
        spend(request)
        library.start(job, *((library.make_section, id, key, int(k)) if k.isdigit() else (library.make_exercises, id, key, None if k == "exercises" else int(k[1:]))))
    return library.state(job, made)


@app.get("/api/books/{id}/{key}/{k}")
def get_part(id: str, key: str, k: str):
    job, made, about, ch = part(id, key, k)
    s = library.state(job, made)
    if s["state"] != "ready":
        library._seen[library.same(job)] = time.monotonic()
        preview = [] if not k.isdigit() else [x.removeprefix("# ") for p in ch["sections"][int(k)]["paras"] for x in p if not x.startswith("⟦")]
        n, of = library._written.get(library.same(job), (0, 0))
        return JSONResponse(about | s | {"preview": preview, "written": n, "lines": of}, 202)
    data = library.read(made)
    return (data if k.isdigit() else {"questions": data}) | about | {"id": f"b/{id}/{key}/{k}"}


@app.post("/api/report")
def report(chapter: str = Form(max_length=80), line: int = Form(ge=0, le=999), level: int = Form(ge=0, le=4)):
    """A student says a line is wrong. Kept with the book."""
    m = re.fullmatch(r"b/([0-9a-f]{32})/(\d+-\d+)/(\d+)", chapter)
    if not m:
        raise HTTPException(404, "यह हिस्सा नहीं मिला।")
    path = mine(library.folder, m[1]) / "reports.jsonl"
    if not path.exists() or path.stat().st_size < 100_000:
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"section": f"{m[2]}/{m[3]}", "line": line, "level": level + 1}) + "\n")
    return {"ok": True}


app.mount("/", StaticFiles(directory="static", html=True), name="static")

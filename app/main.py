import json, logging, os, re, time
from collections import defaultdict
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

from . import prompts, sarvam

app = FastAPI(title="Dheere")
CHAPTERS = Path("data/chapters")
LIMIT = int(os.getenv("DAILY_LIMIT") or 40)
_used: dict = defaultdict(int)


def spend(request: Request):
    """Protects your credits on a public link. In memory, so it resets on restart."""
    if not sarvam.live():
        raise HTTPException(503, "Server पर Sarvam key नहीं है।")
    day = int(time.time() // 86400)
    for k in [k for k in _used if k[0] != day]:
        del _used[k]
    key = (day, request.client.host if request.client else "?")
    if _used[key] >= LIMIT:
        raise HTTPException(429, "आज की limit पूरी हो गई। कल फिर कोशिश करो।")
    _used[key] += 1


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


@app.get("/api/health")
def health():
    return {"live": sarvam.live()}


@app.get("/api/chapters/{id}")
def chapter(id: str):
    return load(id)


@app.post("/api/speak")
def speak(request: Request, text: str = Form(max_length=600), lang: str = Form(pattern="^(hi|en)-IN$")):
    spend(request)
    return Response(call(sarvam.speak, text, lang), media_type="audio/wav")


@app.post("/api/answer")
def answer(request: Request, chapter: str = Form(), text: str = Form("", max_length=1500),
           audio: UploadFile | None = File(None)):
    c = load(chapter)
    if not c.get("question"):
        raise HTTPException(404, "इस chapter में सवाल नहीं है।")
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
    passage = " ".join(s["formula"] if "formula" in s else s["levels"][4] for p in c["paragraphs"] for s in p if "heading" not in s)
    # Plain text on purpose: given JSON, the model repeats it back instead of answering.
    user = f"Question: {c['question']['en']}\nTextbook passage: {passage}\nThe student said: {said}"
    r = call(mark, user)
    return {"said": said, "exam_english": str(r.get("exam_english", "")), "fix": str(r.get("fix", "")),
            "got": [str(x) for x in r.get("got", [])][:5], "missed": [str(x) for x in r.get("missed", [])][:5]}


app.mount("/", StaticFiles(directory="static", html=True), name="static")

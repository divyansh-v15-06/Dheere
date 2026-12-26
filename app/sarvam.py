"""The only file that talks to Sarvam. Every paid result is cached on disk."""
import base64, hashlib, io, json, os, secrets, threading, time, urllib.request, zipfile
from functools import lru_cache
from pathlib import Path

from . import space

CACHE = space.DATA / ".cache"
_mine = threading.local()


def use(folder: Path | None) -> None:
    """Keep this thread's results in another folder, so an uploaded book can be deleted completely."""
    _mine.cache = folder


def live() -> bool:
    return bool(os.getenv("SARVAM_API_KEY"))


@lru_cache
def client():
    from sarvamai import SarvamAI
    return SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"], timeout=90)


GAP = 60 / 130  # the pay-as-you-go plan allows 150 requests a minute for each product
_turn, _next = threading.Lock(), {}


def patient(kind: str, make):
    """Space the calls out, and wait when Sarvam says there were too many."""
    from sarvamai.errors import TooManyRequestsError
    for wait in (2, 5, 10, 20, 30, None):
        with _turn:
            start = max(time.monotonic(), _next.get(kind, 0.0))
            _next[kind] = start + GAP
        time.sleep(max(0.0, start - time.monotonic()))
        try:
            return make()
        except TooManyRequestsError:
            if wait is None:
                raise
            time.sleep(wait)


def _cached(kind: str, key: bytes, make) -> bytes:
    path = (getattr(_mine, "cache", None) or CACHE) / kind / hashlib.sha256(key).hexdigest()
    if path.exists():
        return path.read_bytes()
    data = patient(kind, make)
    if (home := getattr(_mine, "cache", None)) and not home.parent.exists():
        return data  # the book was deleted while this was being written
    if not home and not space.fits(CACHE, len(data), .25):
        return data  # saved sound must not take the room that students' books need
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{secrets.token_hex(4)}")
    tmp.write_bytes(data)
    tmp.replace(path)  # a restart never leaves half a reply
    return data


def chat_json(system: str, user: str, cache: bool = True, effort: str = "low", room: int = 0) -> dict:
    """Sarvam 105B, JSON reply. room: the most tokens a short answer needs, so one that runs on is cut off after seconds and asked for again."""
    def make():
        r = client().chat.completions(
            model="sarvam-105b",
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=0.2, reasoning_effort=effort, max_tokens=room or (4000 if effort == "low" else 8000),
            response_format={"type": "json_object"},
        )
        text = r.choices[0].message.content or ""
        return json.dumps(json.loads(text[text.index("{"): text.rindex("}") + 1])).encode()
    if not cache:
        return json.loads(patient("chat", make))
    return json.loads(_cached("chat", (system + "\0" + user + ("" if effort == "low" else "\0" + effort)).encode(), make))


def same_meaning(original: str, versions: dict[str, str]) -> dict[str, float]:
    """Sarvam Prism: probability that each version keeps the original's meaning and adds nothing to it."""
    def make():
        r = client().decisions.create(
            model="sarvam-prism",
            state={"original": original, **versions},
            questions={q: {"type": "noul", "instructions": text} for k in versions for q, text in (
                (k, f"Does '{k}' state the same scientific facts as 'original', with nothing "
                    "wrong, reversed or missing? Simpler wording or another language is fine."),
                (k + "_adds", f"Does '{k}' make any claim, reason or definition that 'original' does not make?"),
                (k + "_grammar", f"Is '{k}' a complete sentence with correct grammar? Hindi with English science words is fine."
                    + (" It introduces a formula, so ending with a colon is correct." if original.rstrip().endswith(":") else "")),
            )},
        )
        score = {k: min(r.answers[k].noul, 1 - r.answers[k + "_adds"].noul) for k in versions}
        for k in versions:
            if (g := r.answers[k + "_grammar"].noul) < 0.5:
                score[k] = min(score[k], g)
        return json.dumps(score).encode()
    key = json.dumps(["adds+grammar", original, versions], ensure_ascii=False, sort_keys=True).encode()
    return json.loads(_cached("prism", key, make))


def choose(state: dict[str, str], ask: str, options: dict[str, str]) -> dict[str, float]:
    """Sarvam Prism: a probability for every option."""
    def make():
        r = client().decisions.create(model="sarvam-prism", state=state, questions={"q": {"type": "choice", "instructions": ask, "criteria": options}})
        return json.dumps(r.answers["q"].probabilities).encode()
    return json.loads(_cached("prism", json.dumps(["choose", state, ask, options], ensure_ascii=False).encode(), make))


def each(lines: list[str], ask: str) -> list[float]:
    """Sarvam Prism: one yes/no question about every line, in one call. '{}' in the question is the line's name."""
    def make():
        state = {f"line{i}": l for i, l in enumerate(lines)}
        r = client().decisions.create(model="sarvam-prism", state=state, questions={k: {"type": "noul", "instructions": ask.replace("{}", k)} for k in state})
        return json.dumps([r.answers[k].noul for k in state]).encode()
    return json.loads(_cached("prism", json.dumps(["each", lines, ask], ensure_ascii=False).encode(), make)) if lines else []


def answerable(passage: str, question: str) -> float:
    """Sarvam Prism: probability that the page itself answers the question."""
    def make():
        r = client().decisions.create(
            model="sarvam-prism", state={"passage": passage, "question": question},
            questions={"q": {"type": "noul", "instructions": "Does 'passage' itself state the full answer to 'question'?"}})
        return json.dumps(r.answers["q"].noul).encode()
    return json.loads(_cached("prism", f"answerable\0{passage}\0{question}".encode(), make))


def speak(text: str, lang: str) -> bytes:
    """Bulbul, returns WAV bytes."""
    def make():
        r = client().text_to_speech.convert(
            text=text, language_code=lang, model="bulbul:v3", speaker="priya", pace=0.9,
            output_audio_codec="wav")
        return base64.b64decode(r.audios[0])
    return _cached("tts", f"{lang}\0{text}".encode(), make)


def listen(audio: bytes, filename: str, mime: str) -> str:
    """Saaras, keeps the Hindi-English mix. Clips must be under 30 seconds. Not cached: it is a voice."""
    r = client().speech_to_text.transcribe(
        file=(filename, audio, mime), model="saaras:v4", mode="codemix", language_code="hi-IN")
    return r.transcript


def read_pdf(pdf: bytes, language: str = "en-IN") -> str:
    """Document AI Parse, returns Markdown."""
    def make():
        job = client().doc_ai.parse(
            file=[("chapter.pdf", pdf, "application/pdf")], language=language, output_format="md")
        for _ in range(150):
            status = client().doc_ai.get_status(job_id=job.job_id).status.lower()
            if status in {"completed", "partially_completed", "failed", "rejected"}:
                break
            time.sleep(4)
        else:
            raise RuntimeError("Document AI took longer than 10 minutes")
        if status != "completed":
            raise RuntimeError(f"Document AI could not read every page (status: {status})")
        url = client().doc_ai.get_download_url(job_id=job.job_id).url
        with urllib.request.urlopen(url, timeout=60) as res, zipfile.ZipFile(io.BytesIO(res.read())) as z:
            name = next(n for n in z.namelist() if n.endswith(".md"))
            return z.read(name)
    return _cached("doc", pdf if language == "en-IN" else language.encode() + pdf, make).decode()

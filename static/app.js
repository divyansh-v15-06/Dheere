"use strict";
const $ = id => document.getElementById(id);
const LEVELS = ["हिंदी, science के words English में", "हिंदी, आधे words English में", "आसान English, ऊपर हिंदी मतलब", "आसान English", "किताब की असली English"];
const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem("dheere:" + k)) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem("dheere:" + k, JSON.stringify(v)); } catch { /* private mode */ } },
};
let chapter, live = false, value = 0, sentences = [];
let unknown = new Set(store.get("unknown", []));
const base = w => w.toLowerCase();

/* ---------- text ---------- */
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }

function inked(parent, text) { // Hindi in blue ink, English in pencil grey
  for (const part of text.split(/([\u0900-\u097F]+(?:[\s,]+[\u0900-\u097F]+)*)/)) {
    if (!part) continue;
    parent.append(/[\u0900-\u097F]/.test(part) ? el("span", "hi", part) : part);
  }
}
function wordButton(word, meaning, showGloss) {
  const b = el("button", "w" + (showGloss ? " g" : ""));
  b.type = "button"; b.dataset.word = word; b.dataset.hi = meaning;
  if (showGloss) { const i = el("i"); i.append(el("span", "", meaning)); b.append(i); }
  b.append(showGloss ? el("u", "", word) : word);
  return b;
}
function fill(node, text, level, rx) {
  node.textContent = "";
  for (const part of text.split(/(\{[^{}|]+\|[^{}|]+\})/)) {
    const g = part.match(/^\{([^{}|]+)\|([^{}|]+)\}$/);
    if (g) { node.append(wordButton(g[1], g[2], true)); continue; }
    let last = 0;
    for (const m of part.matchAll(rx)) {
      inked(node, part.slice(last, m.index));
      const meaning = glossary.get(base(m[0]));
      node.append(wordButton(m[0], meaning, level >= 2 && unknown.has(base(m[0])) && meaning.length < 22));
      last = m.index + m[0].length;
    }
    inked(node, part.slice(last));
  }
}
let glossary = new Map(), rx = /$^/g;

function draw() {
  for (const s of sentences) s.vers.forEach((v, i) => { v.lang = i < 2 ? "hi" : "en"; fill(v, s.levels[i], i, rx); });
}
const share = t => { const p = t.replace(/\{([^|{}]+)\|[^}]+\}/g, "$1"); const en = (p.match(/[A-Za-z]+/g) || []).length, hi = (p.match(/[\u0900-\u097F]+/g) || []).filter(x => x !== "।").length; return [en, en + hi]; };

/* ---------- slider: sentences change one by one, top to bottom, as you drag ---------- */
function show(v) {
  value = v;
  const low = Math.min(3, Math.floor(v)), part = v - low, n = sentences.length;
  let en = 0, all = 0;
  sentences.forEach((s, i) => {
    const lv = part >= (i + 1) / n - 1e-9 ? low + 1 : low;
    if (s.level !== lv) {
      s.vers.forEach((e, k) => { e.classList.toggle("on", k === lv); e.setAttribute("aria-hidden", k !== lv); });
      s.level = lv;
    }
    const [a, b] = share(s.levels[lv]); en += a; all += b;
  });
  const near = Math.round(v);
  $("levelName").textContent = LEVELS[near];
  $("percent").textContent = Math.round(100 * en / all) + "% English";
  $("slider").setAttribute("aria-valuetext", LEVELS[near]);
}
let raf, goal = 0;
function glide(to) {
  goal = to;
  cancelAnimationFrame(raf);
  const from = value, t0 = performance.now(), ms = matchMedia("(prefers-reduced-motion:reduce)").matches ? 0 : 180 + 260 * Math.abs(to - from);
  const step = t => {
    const k = ms ? Math.min(1, Math.max(0, t - t0) / ms) : 1, v = k === 1 ? to : from + (to - from) * k;
    $("slider").value = v; show(v);
    if (k < 1) raf = requestAnimationFrame(step); else store.set("level", to);
  };
  raf = requestAnimationFrame(step);
}
$("slider").addEventListener("input", e => { cancelAnimationFrame(raf); show(+e.target.value); goal = Math.round(value); });
$("slider").addEventListener("change", e => glide(Math.round(+e.target.value)));
$("slider").addEventListener("keydown", e => {
  const d = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key];
  const to = e.key === "Home" ? 0 : e.key === "End" ? 4 : d ? Math.min(4, Math.max(0, goal + d)) : null;
  if (to !== null) { e.preventDefault(); glide(to); }
});

/* ---------- words and sound ---------- */
function setUnknown(w, on) { on ? unknown.add(base(w)) : unknown.delete(base(w)); store.set("unknown", [...unknown]); draw(); }
let picked;
$("page").addEventListener("click", e => {
  const w = e.target.closest(".w"), s = e.target.closest(".say");
  if (w) {
    picked = w.dataset.word; $("wordEn").textContent = picked; $("wordHi").textContent = w.dataset.hi;
    $("wordNote").hidden = !glossary.has(base(picked)) || w.dataset.hi.length >= 22;
    $("word").hidden = false; setUnknown(picked, true);
  } else if (s) {
    const x = sentences[+s.dataset.i];
    say(x.levels[x.level].replace(/\{([^|{}]+)\|[^}]+\}/g, "$1"), x.level < 2 ? "hi-IN" : "en-IN", s);
  }
});
$("wordClose").onclick = () => $("word").hidden = true;
$("wordKnown").onclick = () => { setUnknown(picked, false); $("word").hidden = true; };
$("wordSay").onclick = e => say(picked, "en-IN", e.currentTarget);
document.addEventListener("keydown", e => { if (e.key === "Escape") $("word").hidden = true; });

async function post(url, data) {
  const body = new FormData(); for (const k in data) body.append(k, data[k]);
  let r; try { r = await fetch(url, { method: "POST", body }); } catch { throw Error("Internet नहीं चल रहा। Connection देखकर फिर कोशिश करो।"); }
  if (!r.ok) { const j = await r.json().catch(() => ({})); throw Error(typeof j.detail === "string" ? j.detail : "कुछ गड़बड़ हुई। फिर कोशिश करो।"); }
  return r;
}
const player = new Audio();
async function say(text, lang, btn) {
  btn.disabled = true;
  try { player.src = URL.createObjectURL(await (await post("api/speak", { text, lang })).blob()); await player.play(); }
  catch (e) { $("wordEn").textContent = ""; $("wordHi").textContent = e.message; $("wordNote").hidden = true; $("word").hidden = false; }
  btn.disabled = false;
}

/* ---------- answer aloud ---------- */
function list(title, items) { const d = el("div"); d.append(el("h3", "", title)); const u = el("ul"); items.forEach(x => u.append(el("li", "", x))); d.append(u); return d; }
function result(r, sample) {
  const box = $("result"); box.textContent = ""; box.hidden = false;
  const a = el("div"); a.append(el("h3", "", sample ? "Sample: एक student ने यह बोला" : "तुमने यह कहा"), el("p", "", r.said));
  const b = el("div"); b.append(el("h3", "", "Exam में ऐसे लिखो")); const p = el("p", "en", r.exam_english); p.lang = "en"; b.append(p);
  box.append(a, b);
  if (r.fix) { const f = el("div"); f.append(el("h3", "", "यह ठीक करो"), el("p", "", r.fix)); box.append(f); }
  const pair = el("div", "pair");
  if (r.got.length) pair.append(list("ये points आ गए", r.got));
  if (r.missed.length) pair.append(list("यह छूट गया", r.missed));
  box.append(pair);
}
async function send(data) {
  $("answerStatus").textContent = "जवाब देख रहे हैं…"; $("rec").disabled = true;
  try { result(await (await post("api/answer", { chapter: chapter.id, ...data })).json()); $("answerStatus").textContent = ""; }
  catch (e) { $("answerStatus").textContent = e.message; }
  $("rec").disabled = false;
}
let recorder, timer;
$("rec").onclick = async () => {
  if (recorder?.state === "recording") return recorder.stop();
  let stream;
  try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
  catch { $("answerStatus").textContent = "Mic नहीं खुला। Browser में mic की permission दो, या नीचे लिख दो।"; return; }
  const chunks = []; recorder = new MediaRecorder(stream);
  recorder.ondataavailable = e => chunks.push(e.data);
  recorder.onstop = () => {
    clearInterval(timer); stream.getTracks().forEach(t => t.stop());
    $("rec").textContent = "फिर से बोलो"; $("rec").classList.remove("live");
    send({ audio: new Blob(chunks, { type: recorder.mimeType }) });
  };
  recorder.start(); let left = 28; $("rec").classList.add("live"); $("answerStatus").textContent = "";
  const tick = () => { $("rec").textContent = `बोल दिया (${left})`; if (left-- <= 0) recorder.stop(); };
  tick(); timer = setInterval(tick, 1000);
};
$("typed").onsubmit = e => { e.preventDefault(); const text = $("typedText").value.trim(); text ? send({ text }) : $("typedText").focus(); };
$("sample").onclick = () => { $("answerStatus").textContent = ""; result(chapter.question.sample, true); };

/* ---------- recall ---------- */
function recall(i = 0, score = 0) {
  const box = $("recallBody"), qs = chapter.recall; box.textContent = "";
  if (i === qs.length) {
    box.append(el("p", "cloze", `${qs.length} में से ${score} सही।`), el("p", "", score === qs.length ? "ये words अब पक्के हैं। Slider को एक level आगे ले जाओ।" : "जो छूटे, उनका मतलब अब English पन्ने पर ऊपर दिखेगा।"));
    const again = el("button", "btn quiet", "फिर से करो"); again.style.marginTop = "1rem"; again.onclick = () => recall(); box.append(again); return;
  }
  const q = qs[i], line = el("p", "cloze"); line.lang = "en";
  const [a, b] = q.text.split("___"); const m = el("b", "", q.word); m.style.fontWeight = 400; m.style.textDecoration = "underline"; line.append(a, m, b);
  const opts = el("div", "opts"), next = el("button", "btn", i + 1 === qs.length ? "नतीजा देखो" : "अगला word"); next.hidden = true;
  q.options.forEach((o, k) => {
    const x = el("button", "opt", o);
    x.onclick = () => {
      const ok = k === q.answer; [...opts.children].forEach((c, j) => { c.disabled = true; if (j === q.answer) c.classList.add("right"); });
      if (!ok) x.classList.add("wrong");
      setUnknown(q.word, !ok); if (ok) score++; next.hidden = false; next.focus();
    };
    opts.append(x);
  });
  next.onclick = () => recall(i + 1, score);
  box.append(el("p", "", `Word ${i + 1} / ${qs.length}: इसका मतलब क्या है?`), line, opts, next);
}

/* ---------- find my level ---------- */
$("openCheck").onclick = () => {
  const box = $("checkWords"); box.textContent = "";
  chapter.check.forEach(w => { const b = el("button", "opt", w); b.type = "button"; b.setAttribute("aria-pressed", "false"); b.onclick = () => b.setAttribute("aria-pressed", b.getAttribute("aria-pressed") !== "true"); box.append(b); });
  $("check").showModal();
};
$("checkCancel").onclick = () => $("check").close();
$("checkDone").onclick = () => {
  const all = [...$("checkWords").children], miss = all.filter(b => b.getAttribute("aria-pressed") === "true"), r = miss.length / all.length;
  all.forEach(b => miss.includes(b) ? unknown.add(base(b.textContent)) : unknown.delete(base(b.textContent)));
  store.set("unknown", [...unknown]); draw(); $("check").close(); scrollTo({ top: 0 });
  glide(r === 0 ? 4 : r <= .25 ? 3 : r <= .6 ? 2 : r < .9 ? 1 : 0);
};

/* ---------- start ---------- */
const SPEAKER = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16.5 8.5a5 5 0 0 1 0 7"/></svg>';
(async () => {
  const id = new URLSearchParams(location.search).get("chapter") || "resistance";
  try {
    if (window.DHEERE_CHAPTER) chapter = window.DHEERE_CHAPTER;
    else {
      const r = await fetch("api/chapters/" + encodeURIComponent(id)); if (!r.ok) throw 0; chapter = await r.json();
      live = (await (await fetch("api/health")).json()).live;
    }
  } catch { $("title").textContent = "यह chapter नहीं खुला"; $("meta").textContent = "Link जाँचो या page को फिर से खोलो।"; return; }
  glossary = new Map(Object.entries(chapter.glossary).map(([k, v]) => [base(k), v]));
  const keys = [...glossary.keys()].sort((a, b) => b.length - a.length).map(k => k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  if (keys.length) rx = new RegExp(`(?<![A-Za-z-])(?:${keys.join("|")})(?![A-Za-z-])`, "gi");
  $("title").textContent = chapter.title_hi || chapter.title;
  $("meta").textContent = [chapter.title, chapter.class && `कक्षा ${chapter.class}`, chapter.subject].filter(Boolean).join(", ");
  for (const p of chapter.paragraphs) {
    const para = el("div", "para");
    for (const s of p) {
      if (s.formula) { const f = el("p", "formula", s.formula); f.lang = "en"; para.append(f); continue; }
      const box = el("div", "sent"), vers = s.levels.map(() => { const v = el("p", "ver"); v.setAttribute("aria-hidden", "true"); return v; });
      box.append(...vers);
      if (live) { const b = el("button", "say"); b.innerHTML = SPEAKER; b.dataset.i = sentences.length; b.setAttribute("aria-label", "यह line सुनो"); box.append(b); }
      sentences.push({ levels: s.levels, vers, level: -1 }); para.append(box);
    }
    $("page").append(para);
  }
  draw(); $("wordSay").hidden = !live;
  const start = Math.min(4, Math.max(0, +store.get("level", 0) || 0)); $("slider").value = goal = start; show(start);
  if (chapter.question) {
    $("answer").hidden = false; $("qHi").textContent = chapter.question.hi; $("qEn").textContent = chapter.question.en;
    $("rec").hidden = !(live && window.MediaRecorder && navigator.mediaDevices); $("typed").hidden = !live; $("sample").hidden = !chapter.question.sample;
  }
  if (chapter.recall?.length) { $("recall").hidden = false; recall(); }
  $("openCheck").hidden = !chapter.check?.length;
})();

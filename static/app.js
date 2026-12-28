"use strict";
const $ = id => document.getElementById(id);
const LEVELS = ["हिंदी, ख़ास words English में", "हिंदी, आधे words English में", "आसान English, ऊपर हिंदी मतलब", "आसान English", "किताब की असली English"];
const FROM_HINDI = ["तुम्हारी हिंदी किताब", "हिंदी, ख़ास words English में", "हिंदी, आधे words English में", "आसान English, ऊपर हिंदी मतलब", "Exam वाली English"];
let names = LEVELS, hindiLevels = 2; // a Hindi book starts one level earlier
const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem("dheere:" + k)) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem("dheere:" + k, JSON.stringify(v)); } catch { /* private mode */ } },
};
const query = new URLSearchParams(location.search), own = query.get("book"); // own: a book the student put on the shelf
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
  if (showGloss) { const i = el("i"); i.append(el("span", "", meaning.split(",")[0])); b.append(i); }
  b.append(showGloss ? el("u", "", word) : word);
  return b;
}
function gloss(node, b) { // a meaning may hang over plain text, but not over the next meaning
  const last = node.lastChild, prev = last?.nodeType === 3 && last.length < 4 ? last.previousSibling : last;
  if (b.matches(".g") && prev?.matches?.(".g")) { b.classList.add("tight"); prev.classList.add("tight"); }
  node.append(b);
}
function fill(node, text, level, rx) {
  node.textContent = "";
  for (const part of text.split(/(\{[^{}|]+\|[^{}|]+\})/)) {
    const g = part.match(/^\{([^{}|]+)\|([^{}|]+)\}$/);
    if (g) { gloss(node, wordButton(g[1], g[2], true)); continue; }
    let last = 0;
    for (const m of part.matchAll(rx)) {
      inked(node, part.slice(last, m.index));
      const meaning = glossary.get(base(m[0]));
      gloss(node, wordButton(m[0], meaning, level >= hindiLevels && unknown.has(base(m[0])) && meaning.length < 22));
      last = m.index + m[0].length;
    }
    inked(node, part.slice(last));
  }
}
let glossary = new Map(), rx = /$^/g;

let ink = null, inkOf = new Map(); // a quantity such as current keeps one colour in the text, the formulas and the drawings
function colourful(node) {
  if (!ink) return;
  const texts = [], walk = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) if (!walk.currentNode.parentNode.closest("i")) texts.push(walk.currentNode);
  for (const t of texts) {
    const parts = t.data.split(ink); if (parts.length < 2) continue;
    t.replaceWith(...parts.map((x, i) => i % 2 ? el("b", "q q-" + inkOf.get(x.toLowerCase()), x) : x));
  }
}
const powers = t => t.replace(/\b(kg|m|s|K)[-–]([1-3])\b/g, (_, unit, n) => unit + "⁻" + "¹²³"[n - 1]); // m s-2 is set as m s⁻²
function lower(node) { // vmax, fs, µk and F1 get a real subscript
  const texts = [], walk = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) texts.push(walk.currentNode);
  for (const t of texts) {
    const parts = t.data.split(/(?<![A-Za-z])((?:[avθ)]max|v0|[µμf][sk]|[FTRV]\d{1,2}|p[gb])(?![A-Za-z\d]))/); if (parts.length < 2) continue;
    t.replaceWith(...parts.flatMap((x, i) => i % 2 ? [x[0], el("sub", "", x.slice(1))] : x));
  }
}
function draw() {
  for (const s of sentences) s.vers.forEach((v, i) => { v.lang = i < hindiLevels ? "hi" : "en"; fill(v, powers(s.levels[i]), i, rx); colourful(v); lower(v); together(v); });
}
function together(v) { // a full stop or a bracket stays beside its word
  for (const w of v.querySelectorAll(".w")) {
    const n = w.nextSibling, m = n?.nodeType === 3 && n.data.match(/^[^\s\w]+/), k = w.previousSibling, o = k?.nodeType === 3 && k.data.match(/[(\[“"]$/);
    if (!m && !o) continue;
    const box = el("span", "keep"); w.before(box); box.append(w);
    if (o) { k.data = k.data.slice(0, -1); box.prepend(o[0]); }
    if (m) { n.data = n.data.slice(m[0].length); box.append(m[0]); }
  }
}
function formula(text) { // a/b is set as a fraction, but not a unit such as m/s
  const f = el("p", "formula" + ((text.match(/[a-z\u0900-\u097F]{2,}/g) || []).length > 2 ? " says" : "")); f.lang = "en";
  text = text.replace(/\b([VIQR])([RQt])\b/g, "$1\u2009$2");
  text.split(/((?<![\d.]\s?)(?<![A-Za-z])(?:\d+|[A-Za-z][₀-ₜ']*)\s?\/\s?(?:\d+(?![\d.]|\s?[A-Za-zΩ])|[A-Za-z](?![A-Za-z])[₀-ₜ']*))/).forEach((part, k) => {
    if (k % 2) { const [a, b] = part.split("/"), x = el("span", "frac"); x.append(el("span", "", a.trim()), el("span", "over", "/"), el("span", "", b.trim())); f.append(x); }
    else part.split(/_\s?([A-Za-z0-9\u0900-\u097F]+)/).forEach((t, i) => f.append(i % 2 ? el("sub", "", t) : t));
  });
  for (const n of [...f.childNodes]) if (n.nodeType === 3 && /→\[/.test(n.data)) { // →[Heat]: what the reaction needs is written over its arrow
    n.replaceWith(...n.data.split(/→\[([^\]]+)\]/).map((t, k) => { if (!(k % 2)) return t; const a = el("span", "over-arrow"); a.append(el("small", "", t), el("span", "", "⟶")); return a; }));
  }
  colourful(f); lower(f); return f;
}

/* ---------- one line: tap it to hear it or make only that line easier ---------- */
let tapped = null;
const tools = el("div", "tools");
for (const [cls, text] of [["say", "सुनो"], ["easy", "आसान करो"], ["back", "↩ वापस"], ["bad", "गलत लगी?"], ["shut", "✕"]]) { const b = el("button", cls, text); b.type = "button"; tools.append(b); }
tools.lastChild.setAttribute("aria-label", "बंद करो");
function toolsFor(s) {
  const [hear, easy, back, bad] = tools.children;
  hear.hidden = !live; easy.hidden = s.level === 0; back.hidden = !s.down; bad.hidden = !own; bad.disabled = !!s.bad; bad.textContent = s.bad ? "बता दिया, शुक्रिया" : "गलत लगी?";
}
function tap(s, focus) {
  tapped?.box.classList.remove("tapped"); tapped = s; tools.remove();
  if (!s) return;
  s.box.classList.add("tapped"); toolsFor(s); s.box.append(tools);
  if (focus) tools.querySelector("button:not([hidden])").focus();
}

/* ---------- levels: the slider sets the page, a paragraph can step up, one line can step down ---------- */
const clamp = n => Math.min(4, Math.max(0, n));
const paraLevel = p => clamp(Math.round(value) + p.up);
let paras = [], alone = new Set(); // alone: original lines the student says they read without help
function show(v) {
  value = v;
  const low = Math.min(3, Math.floor(v)), part = v - low, n = sentences.length;
  sentences.forEach((s, i) => {
    const lv = clamp(clamp((part >= (i + 1) / n - 1e-9 ? low + 1 : low) + s.para.up) - s.down);
    s.box.classList.toggle("helped", s.down > 0);
    if (s.level !== lv) { s.vers.forEach((e, k) => e.classList.toggle("on", k === lv)); s.level = lv; }
  });
  const near = Math.round(v);
  $("levelName").textContent = names[near];
  $("slider").setAttribute("aria-valuetext", names[near]);
  paras.forEach(showStep); if (tapped) toolsFor(tapped);
  const read = sentences.filter(s => alone.has(s.levels[4])).length;
  $("progress").textContent = read ? `${read}/${n} lines बिना मदद के` : "";
  $("finish").hidden = !n || read < n;
}
function showStep(p) {
  const lv = paraLevel(p); p.labels.forEach(x => x.show(lv));
  const helped = p.done ? p.lines.filter(s => !alone.has(s.levels[4])).length : 0;
  p.where.textContent = p.done
    ? (helped ? `${p.lines.length} में से ${p.lines.length - helped} lines बिना मदद के। जो बचीं, उन्हें एक बार फिर पढ़ो।` : `यह हिस्सा तुमने ${names[4]} में पढ़ा।`)
    : names[lv];
  p.next.hidden = p.done && !helped;
  p.next.textContent = p.done ? "फिर से पढ़ो" : lv < 4 ? "समझ आ गया, एक step आगे" : "यह हिस्सा पढ़ लिया";
}
function fresh(p) { p.done = false; p.lines.forEach(s => { s.down = 0; s.helped = false; }); }
function step(p) {
  if (p.done) fresh(p);
  else if (paraLevel(p) < 4) { p.up++; fresh(p); }
  else {
    p.done = true;
    for (const s of p.lines) s.helped || s.down || s.vers[4].querySelector(".g") ? alone.delete(s.levels[4]) : alone.add(s.levels[4]);
    store.set("alone:" + chapter.id, [...alone]);
  }
  const least = Math.min(...paras.map(q => paraLevel(q))) - Math.round(value);
  if (least > 0) { // every paragraph has moved on, so the ruler moves too
    const now = paras.map(paraLevel);
    value = goal = Math.round(value) + least; $("slider").value = value; store.set("level", value);
    paras.forEach((q, i) => q.up = now[i] - value);
  }
  store.set("steps:" + chapter.id, paras.map(q => q.up));
  show(value);
}
function wholePage() { paras.forEach(p => { p.up = 0; fresh(p); }); store.set("steps:" + chapter.id, []); }
function help(s, by) { s.down = by ? s.down + by : 0; if (by) s.helped = true; show(value); }
let raf, goal = 0;
function glide(to) {
  goal = to;
  cancelAnimationFrame(raf); wholePage();
  const from = value, t0 = performance.now(), ms = matchMedia("(prefers-reduced-motion:reduce)").matches ? 0 : 180 + 260 * Math.abs(to - from);
  const step = t => {
    const k = ms ? Math.min(1, Math.max(0, t - t0) / ms) : 1, v = k === 1 ? to : from + (to - from) * k;
    $("slider").value = v; show(v);
    if (k < 1) raf = requestAnimationFrame(step); else store.set("level", to);
  };
  raf = requestAnimationFrame(step);
}
$("slider").addEventListener("input", e => { cancelAnimationFrame(raf); wholePage(); show(+e.target.value); goal = Math.round(value); });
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
  const at = c => e.target.closest(c), w = at(".w"), next = at(".next"), line = sentences[at(".sent")?.dataset.i];
  if (next) step(paras[+next.dataset.p]);
  else if (at(".back")) help(line, 0);
  else if (at(".easy")) help(line, 1);
  else if (at(".shut")) { const o = line.box.querySelector(".open-line"); tap(null); if (e.detail === 0) o.focus(); }
  else if (at(".bad")) {
    const b = at(".bad"); b.disabled = true;
    post("api/report", { chapter: chapter.id, line: sentences.indexOf(line), level: line.level }).then(() => { line.bad = true; if (tapped) toolsFor(tapped); }, x => { b.disabled = false; tell(x.message); });
  }
  else if (w) {
    line.helped = true; remember(w.dataset.word, w.dataset.hi, line.levels[4]);
    picked = w.dataset.word; $("wordEn").textContent = picked; $("wordHi").textContent = w.dataset.hi;
    $("wordNote").hidden = !glossary.has(base(picked)) || w.dataset.hi.length >= 22;
    $("word").hidden = false; setUnknown(picked, true);
  } else if (at(".say")) say(line.levels[line.level].replace(/\{([^|{}]+)\|[^}]+\}/g, "$1"), line.level < hindiLevels ? "hi-IN" : "en-IN", at(".say"));
  else if (at(".open-line")) tap(line, true);
  else if (at(".ver") && !String(getSelection())) tap(line === tapped ? null : line);
});
$("wordClose").onclick = () => $("word").hidden = true;
$("wordKnown").onclick = () => { setUnknown(picked, false); forget(picked); show(value); $("word").hidden = true; };
$("wordSay").onclick = e => say(picked, "en-IN", e.currentTarget);
document.addEventListener("keydown", e => { if (e.key === "Escape") $("word").hidden = true; });

async function post(url, data) {
  const body = new FormData(); for (const k in data) body.append(k, data[k]);
  let r; try { r = await fetch(url, { method: "POST", body }); } catch { throw Error("Internet नहीं चल रहा। Connection देखकर फिर कोशिश करो।"); }
  if (!r.ok) { const j = await r.json().catch(() => ({})); throw Error(typeof j.detail === "string" ? j.detail : "कुछ गड़बड़ हुई। फिर कोशिश करो।"); }
  return r;
}
function tell(text) { $("wordEn").textContent = ""; $("wordHi").textContent = text; $("wordNote").hidden = true; $("word").hidden = false; }
const player = new Audio();
async function say(text, lang, btn) {
  btn.disabled = true;
  try { player.src = URL.createObjectURL(await (await post("api/speak", { text, lang })).blob()); await player.play(); }
  catch (e) { tell(e.message); }
  btn.disabled = false;
}

/* ---------- answer aloud ---------- */
function list(title, items) { const d = el("div"); d.append(el("h3", "", title)); const u = el("ul"); items.forEach(x => u.append(el("li", "", x))); d.append(u); return d; }
function result(r, sample) {
  const box = $("result"); box.textContent = ""; box.hidden = false;
  const a = el("div"); a.append(el("h3", "", sample ? "Sample: एक student ने यह बोला" : "तुमने यह कहा"), el("p", "", r.said));
  const b = el("div"); b.append(el("h3", "", chapter?.work ? "English में ऐसे लिखो" : "Exam में ऐसे लिखो")); const p = el("p", "en", r.exam_english); p.lang = "en"; b.append(p);
  if (!r.exam_english) b.replaceChildren(el("p", "", "कोई बात नहीं। नीचे का point देखो, ऊपर वह line फिर से पढ़ो, और अपने शब्दों में बोलो।"));
  box.append(a, b);
  if (r.fix) { const f = el("div"); f.append(el("h3", "", "यह ठीक करो"), el("p", "", r.fix)); box.append(f); }
  const pair = el("div", "pair");
  if (r.got.length) pair.append(list("ये points आ गए", r.got));
  if (r.missed.length) pair.append(list("यह छूट गया", r.missed));
  box.append(pair);
}
async function send(data) {
  $("answerStatus").textContent = "जवाब देख रहे हैं…"; $("rec").disabled = true;
  try { result(await (await post("api/answer", { chapter: chapter.id, n: chapter.n || 0, ...data })).json()); $("answerStatus").textContent = ""; }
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

/* ---------- the student's own road (safar.html): where each chapter began and where it is now, kept in this browser only ---------- */
const STOP = { en: [0, 1, 2, 3, 4], hi: [0, 0, 1, 2, 4] }; // a Hindi book has one more Hindi level and no "easy English without meanings"
let settled, stayed = 0;
setInterval(() => { // a level counts after 20 seconds of reading, so sliding past it does not
  if (document.hidden || !sentences.length || asks) return;
  const lv = Math.min(...paras.map(p => p.done ? 4 : paraLevel(p)));
  stayed = lv === settled ? stayed + 1 : 0; settled = lv;
  if (stayed !== 4) return;
  const all = store.get("safar", {}), id = chapter.id, stop = STOP[chapter.source === "hi" ? "hi" : "en"][lv], u = new URLSearchParams(location.search); u.delete("lv");
  all[id] = { first: all[id]?.first || Date.now(), from: all[id]?.from ?? stop, at: stop, last: Date.now(), t: $("title").textContent, b: chapter.book ? `${chapter.book}${chapter.page ? `, पन्ना ${chapter.page}` : ""}` : "", u: "read.html" + (String(u) ? "?" + u : "") };
  store.set("safar", all);
}, 5000);

/* ---------- words come back: next day, then after 3 and 7 days ---------- */
const today = () => Math.floor((Date.now() - new Date().getTimezoneOffset() * 6e4) / 864e5);
const GAPS = [1, 3, 7];
let saved = store.get("words", {});
function remember(word, hi, line) {
  const k = base(word); saved[k] = { word: k, hi, line: saved[k]?.line || line, step: 0, due: today() + GAPS[0] }; store.set("words", saved);
}
function forget(word) { delete saved[base(word)]; store.set("words", saved); }
function dueQuestions() {
  const meanings = [...new Set([...Object.values(saved).map(w => w.hi), ...glossary.values()])].filter(m => m.length < 22);
  return Object.values(saved).filter(w => w.due <= today()).slice(0, 7).map(w => {
    const wrong = meanings.filter(m => m !== w.hi).sort(() => Math.random() - .5).slice(0, 2), answer = Math.floor(Math.random() * (wrong.length + 1));
    const options = [...wrong]; options.splice(answer, 0, w.hi);
    const at = w.line.toLowerCase().indexOf(w.word); // the simple-English words are not in the book's own line
    return { word: w.word, text: at < 0 ? "___" : w.line.slice(0, at) + "___" + w.line.slice(at + w.word.length), options, answer };
  }).filter(q => q.options.length === 3);
}
function reviewed(q, ok) {
  const w = saved[base(q.word)]; if (!w) return;
  w.step = ok ? w.step + 1 : 0;
  if (w.step >= GAPS.length) { store.set("won", { ...store.get("won", {}), [base(q.word)]: { word: w.word, hi: w.hi } }); return forget(q.word); }
  w.due = today() + GAPS[w.step]; store.set("words", saved);
}

/* ---------- recall ---------- */
function recall(box, qs, answered, again, i = 0, score = 0) {
  box.textContent = "";
  if (i === qs.length) {
    box.append(el("p", "cloze", `${qs.length} में से ${score} सही।`), el("p", "", score === qs.length ? "ये words याद हैं। अब पन्ने पर एक step आगे बढ़ो।" : "जो छूटे, वे कल फिर आएँगे।"));
    if (again) { const b = el("button", "btn quiet", "फिर से करो"); b.style.marginTop = "1rem"; b.onclick = () => recall(box, qs, answered, again); box.append(b); }
    return;
  }
  const q = qs[i], line = el("p", "cloze"); line.lang = "en";
  const [a, b] = q.text.split("___"); const m = el("b", "", q.word); m.style.fontWeight = 400; m.style.textDecoration = "underline"; line.append(a, m, b);
  const opts = el("div", "opts"), next = el("button", "btn", i + 1 === qs.length ? "नतीजा देखो" : "अगला word"); next.hidden = true;
  q.options.forEach((o, k) => {
    const x = el("button", "opt", o);
    x.onclick = () => {
      const ok = k === q.answer; [...opts.children].forEach((c, j) => { c.disabled = true; if (j === q.answer) c.classList.add("right"); });
      if (!ok) x.classList.add("wrong");
      setUnknown(q.word, !ok); answered(q, ok); show(value); if (ok) score++; next.hidden = false; next.focus({ preventScroll: true });
    };
    opts.append(x);
  });
  next.onclick = () => recall(box, qs, answered, again, i + 1, score);
  box.append(el("p", "", `Word ${i + 1} / ${qs.length}: इसका मतलब क्या है?`), line, opts, next);
}

/* ---------- Hindi book: the same science, its English name ---------- */
function showTerms(terms) {
  const box = $("termList");
  terms.forEach((t, i) => {
    const b = el("button", "term"), en = el("span", "termEn", "?"); en.lang = "en"; b.type = "button";
    b.append(el("span", "hi", t.hi), en);
    b.onclick = () => {
      en.textContent = t.en; b.classList.add("open");
      remember(t.en, t.hi, sentences.find(s => s.levels[4].toLowerCase().includes(base(t.en)))?.levels[4] || "");
      if (live) say(t.en, "en-IN", b);
    };
    b.hidden = i >= 8; box.append(b);
  });
  if (terms.length > 8) {
    const more = el("button", "btn quiet small", `बाकी ${terms.length - 8} नाम`); more.type = "button";
    more.onclick = () => { [...box.children].forEach(b => b.hidden = false); more.remove(); }; box.append(more);
  }
  $("terms").hidden = false;
}

/* ---------- find my level ---------- */
$("welcomeRead").onclick = () => { $("welcome").hidden = true; store.set("seen", true); };
$("welcomeCheck").onclick = () => $("openCheck").click();
$("openCheck").onclick = () => {
  const box = $("checkWords"); box.textContent = "";
  chapter.check.forEach(w => { const b = el("button", "opt", w); b.type = "button"; b.setAttribute("aria-pressed", "false"); b.onclick = () => b.setAttribute("aria-pressed", b.getAttribute("aria-pressed") !== "true"); box.append(b); });
  $("check").showModal();
};
$("checkCancel").onclick = () => $("check").close();
$("checkDone").onclick = () => {
  const all = [...$("checkWords").children], miss = all.filter(b => b.getAttribute("aria-pressed") === "true"), r = miss.length / all.length;
  all.forEach(b => miss.includes(b) ? unknown.add(base(b.textContent)) : unknown.delete(base(b.textContent)));
  store.set("unknown", [...unknown]); draw(); $("check").close(); $("welcomeRead").click(); scrollTo({ top: 0 });
  glide(r === 0 ? 4 : r <= .25 ? 3 : r <= .6 ? 2 : r < .9 ? 1 : 0);
};

/* ---------- start ---------- */
const CARD = { ask: ["सोचो", "सोचो: question", "Think"], idea: ["याद रखो", "Main idea", "Remember"], how: ["एक-एक कदम", "Step by step", "Step by step"], points: ["खास बातें", "Key points", "Key points"], steps: ["करके देखो", "Activity: try करो", "Try it"], example: ["सवाल और हल", "Example", "Example"], eg: ["उदाहरण", "Example", "Example"] };
const tidy = h => /[a-z\u0900-\u097F]/.test(h) ? h : h.replace(/[A-Z']{2,}|\b[A-Z]\b/g, (w, at) => /^(OF|AND|THE|IN|ON|A|TO|FOR|BY|WITH)$/.test(w) && at > 5 ? w.toLowerCase() : w[0] + w.slice(1).toLowerCase());
function cards(ps) { // a book that came without cards still gets them for its activities and examples
  if (!chapter.dressed && ps.some(p => p[0]?.block)) return ps;
  const out = [];
  for (let i = 0; i < ps.length; i++) {
    const h = ps[i].length === 1 && ps[i][0].heading || "", kind = /^(activity|क्रियाकलाप)/i.test(h) ? "do" : /^(example|उदाहरण)/i.test(h) ? "example" : "";
    out.push(ps[i]);
    if (!kind || !ps[i + 1] || ps[i + 1][0].heading || ps[i + 1][0].block || ps[i + 1][0].drawing) continue;
    const card = [{ block: kind }, ...ps[++i]];
    if (kind === "example" && /^(solution|हल)/i.test(ps[i + 1]?.[0].heading || "") && ps[i + 2] && !ps[i + 2][0].heading) { card.push(...ps[i + 1], ...ps[i + 2]); i += 2; }
    out.push(card);
  }
  return out;
}
CARD.do = CARD.steps;

/* ---------- a section of the student's own book ---------- */
const place = { c: query.get("c"), s: query.get("s") || "0" };
const asks = /^e/.test(place.s); // questions, of the chapter or of one page
const partUrl = s => `api/books/${encodeURIComponent(own)}/${encodeURIComponent(place.c)}/${encodeURIComponent(s)}`;
const goTo = (s, n) => `read.html?${new URLSearchParams({ book: own, c: place.c, s, ...(n ? { n } : {}) })}`;
// A free host sleeps when nobody asks it for anything, and would forget the book this student is still reading.
if (own) setInterval(() => { if (!document.hidden) fetch("api/health").catch(() => {}); }, 600000);
async function waitForPart() {
  let asked = false, shown = false;
  for (;;) {
    let r; try { r = await fetch(partUrl(place.s)); } catch { await new Promise(f => setTimeout(f, 3000)); continue; }
    const j = await r.json();
    if (r.status === 200) { $("writing").hidden = true; $("page").textContent = ""; return j; }
    if (!r.ok) throw Error(j.detail);
    if (!shown) {
      shown = true; $("title").textContent = j.title; $("meta").textContent = j.book; $("writing").hidden = false; document.body.classList.add("waiting");
      if (asks) $("writingText").textContent = "सवाल हिंदी और English, दोनों में लिखे जा रहे हैं। कुछ seconds रुको।";
    }
    if (j.preview.length && !$("page").firstChild) j.preview.forEach((t, i) => { const p = el("p", "sent ghost"); p.style.setProperty("--i", Math.min(i, 14)); inked(p, t); $("page").append(p); });
    if (j.paged && !asks) $("writingText").textContent = !j.preview.length ? `पन्ना ${j.page} पढ़ा जा रहा है…` : j.written ? `${j.lines} में से ${j.written} lines आसान हो गईं…` : "यह तुम्हारा पन्ना है। अब हर line के आसान levels लिखे जा रहे हैं।";
    if (j.state === "failed" && asked) throw Error(j.message);
    if (j.state !== "making") { asked = true; await post(partUrl(place.s), {}); }
    await new Promise(f => setTimeout(f, 1500));
  }
}
function around() { // where the student is in the chapter, and the next step
  const k = +place.s.replace("e", ""), nav = $("around"), back = el("a", "btn quiet", "Chapter की सूची"); nav.hidden = false; back.href = `library.html?book=${encodeURIComponent(own)}`;
  const link = (href, text) => { const a = el("a", "btn", text); a.href = href; return a; };
  const next = () => k + 1 < chapter.of && link(goTo(k + 1), chapter.paged ? `अगला पन्ना (${k + 2}/${chapter.of})` : `अगला हिस्सा (${k + 2}/${chapter.of})`);
  if (asks) {
    const n = chapter.n; nav.append(back);
    if (n > 0) { const p = link(goTo(place.s, n - 1), "पिछला सवाल"); p.classList.add("quiet"); nav.append(p); }
    if (n + 1 < chapter.questions.length) nav.append(link(goTo(place.s, n + 1), "अगला सवाल"));
    else if (chapter.paged && next()) nav.append(next());
    return;
  }
  nav.append(back);
  if (k + 1 < chapter.of) {
    if (chapter.asked) { const a = link(goTo("e" + k), `इस पन्ने के ${chapter.asked} सवाल`); a.classList.add("quiet"); nav.append(a); }
    nav.append(next());
    post(partUrl(k + 1), {}).catch(() => {}); // written while this one is being read
  } else if (chapter.asked) nav.append(link(goTo("e" + k), `इस पन्ने के ${chapter.asked} सवाल`));
  else if (chapter.exercises) nav.append(link(goTo("exercises"), `अभ्यास: ${chapter.exercises} सवाल`));
  const seen = store.get("read:" + own, {}); seen[place.c] = [...new Set([...(seen[place.c] || []), k])]; store.set("read:" + own, seen);
}
(async () => {
  const id = query.get("chapter") || "resistance";
  try {
    if (own) {
      chapter = await waitForPart(); document.body.classList.remove("waiting"); live = true;
      if (asks) {
        const n = Math.min(Math.max(0, +query.get("n") || 0), chapter.questions.length - 1), q = chapter.questions[n];
        document.body.classList.add("exercise");
        chapter = { ...chapter, n, paragraphs: [], glossary: {}, terms: [], check: [], question: { hi: powers(q.hi || q.en), en: q.hi ? powers(q.en) : "" } };
      }
    }
    else if (window.DHEERE_CHAPTER) chapter = window.DHEERE_CHAPTER;
    else {
      const r = await fetch("api/chapters/" + encodeURIComponent(id)); if (!r.ok) throw 0; chapter = await r.json();
      live = (await (await fetch("api/health")).json()).live;
    }
  } catch (e) {
    $("writing").hidden = true; $("title").textContent = "यह chapter नहीं खुला"; $("meta").textContent = own && e.message || "Link जाँचो या page को फिर से खोलो।";
    if (own) { document.body.classList.add("exercise"); const a = el("a", "btn", "किताबों की shelf पर जाओ"); a.href = "library.html"; $("around").append(a); $("around").hidden = false; }
    return;
  }
  if (chapter.ours) { // our own lesson, so no level is "the book's"
    names = [...LEVELS.slice(0, 4), FROM_HINDI[4]]; $("endName").textContent = names[4]; $("finish").firstElementChild.textContent = "यह पूरा पन्ना तुमने exam वाली English में, बिना मदद के पढ़ा।";
  }
  if (chapter.work) { // a page from someone's job, not from a school book
    names = [...LEVELS.slice(0, 4), "काम वाली English"]; $("endName").textContent = names[4]; $("finish").firstElementChild.textContent = "यह पूरा पन्ना तुमने काम वाली English में, बिना मदद के पढ़ा।";
    document.querySelector("#answer .how").textContent = "जैसे साथी को समझाते हो, वैसे बोलो। हम उसे साफ़ English में लिखना दिखाएँगे।";
  }
  if (chapter.source === "hi") {
    names = FROM_HINDI; hindiLevels = 3; $("endName").textContent = names[4]; $("written").hidden = false;
    $("finish").firstElementChild.textContent = "यह पूरा पन्ना तुमने exam वाली English में, बिना मदद के पढ़ा।";
    for (const t of chapter.terms) chapter.glossary[t.en] ??= t.hi;
  }
  glossary = new Map(Object.entries(chapter.glossary).map(([k, v]) => [base(k), v]));
  const keys = [...glossary.keys()].sort((a, b) => b.length - a.length).map(k => k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  if (keys.length) rx = new RegExp(`(?<![A-Za-z-])(?:${keys.join("|")})(?![A-Za-z-])`, "gi");
  $("title").textContent = chapter.title_hi || chapter.title;
  $("meta").textContent = [chapter.title, chapter.class && `कक्षा ${chapter.class}`, chapter.subject].filter(Boolean).join(", ");
  if (own) {
    $("meta").textContent = asks ? `${chapter.paged ? `पन्ना ${chapter.page}: ` : "अभ्यास: "}सवाल ${chapter.n + 1}/${chapter.questions.length}` : `${chapter.book}, ${chapter.paged ? "पन्ना" : "हिस्सा"} ${+place.s + 1}/${chapter.of}`;
    $("written").textContent = chapter.source === "hi" ? "हर level की English और मिली-जुली हिंदी AI ने लिखी है, किताब ने नहीं। गलती हो सकती है। शक हो तो अपनी किताब को सही मानो।"
      : "आसान levels AI ने लिखे हैं। गलती हो सकती है। शक हो तो आख़िरी level देखो, वह तुम्हारी किताब की अपनी line है।";
    $("realPage").hidden = false; $("realPage").firstChild.href = partUrl("pdf") + (chapter.paged ? `?p=${chapter.page}` : "");
    $("written").hidden = asks; if (!chapter.paged) $("finish").textContent = $("finish").textContent.replace("पूरा पन्ना", "पूरा हिस्सा"); around();
    if (chapter.paged && !asks && !chapter.paragraphs.some(p => p.some(s => s.levels))) {
      $("written").hidden = true; $("page").append(el("p", "sent", chapter.asked ? "इस पन्ने पर सिर्फ़ सवाल हैं। नीचे से उन्हें खोलो।" : "इस पन्ने पर पढ़ने लायक lines नहीं हैं। नीचे से असली पन्ना देखो या आगे बढ़ो।"));
    }
  }
  if (chapter.ink && Object.keys(chapter.ink).length) {
    const words = [];
    for (const [q, ws] of Object.entries(chapter.ink)) for (const w of ws) { words.push(w); inkOf.set(w.toLowerCase(), q); }
    const esc = w => w.length === 1 ? w : w.replace(/[A-Za-z]/g, c => `[${c.toLowerCase()}${c.toUpperCase()}]`); // a lone V or I only as a capital
    ink = new RegExp(`(?<![A-Za-z-])(${words.sort((a, b) => b.length - a.length).map(esc).join("|")})(?![A-Za-z])`);
  }
  let group = null, last = null, topic = 0;
  const label = (cls, tag, words) => { const e = el(tag, cls); e.dataset.t = words.join("|"); e.show = lv => showDrawing(e.parentNode, lv); return e; };
  const endGroup = () => {
    if (group?.lines.length) {
      const row = el("div", "step"); group.next.type = "button"; group.next.dataset.p = paras.length; group.where.setAttribute("role", "status");
      row.append(group.next, group.where); last.after(row); paras.push(group);
    } else if (group && paras.length) { paras.at(-1).labels.push(...group.labels); }
    group = null;
  };
  const drawnBefore = chapter.source === "hi" ? 1 : 0; // a Hindi book has one more Hindi level
  for (const p of cards(chapter.paragraphs)) {
    const head = p.length === 1 && p[0].heading, kind = p[0].block;
    if (group && !p[0].drawing && (head ? group.lines.length >= 5 : group.lines.length >= 9 && !kind)) endGroup();
    group ??= { up: 0, done: false, lines: [], labels: [], where: el("p", "where"), next: el("button", "btn quiet next") };
    const para = el(kind ? "section" : "div", "para" + (kind ? ` card card-${kind}` : head ? " head" : ""));
    if (head && /^(step|answer|solution|हल|चरण|उत्तर)/i.test(head)) para.classList.add("minor");
    else if (head) para.style.setProperty("--mark", `var(--mark${topic++ % 4})`);
    if (kind) { const c = label("tag", "p", CARD[kind]); para.append(c); group.labels.push(c); }
    if (p.some(s => s.levels) && !kind) para.classList.add("lines");
    for (const s of p) {
      if (s.block) continue;
      if (s.drawing) { const d = window.DRAWINGS_READY && makeDrawing(s.drawing, 0); if (d) { const by = d.show; group.labels.push({ show: lv => by(Math.max(0, lv - drawnBefore)) }); para.append(d); } continue; }
      if (s.heading) {
        const h = el("h2", "subhead"), names = s.names || [tidy(s.heading), tidy(s.heading), tidy(s.heading)];
        h.append(label("", "span", names)); para.append(h); group.labels.push(h.firstChild); showDrawing(h, 0); continue;
      }
      if (s.figure) {
        const f = el("figure", "drawing"), b = el("button", "zoom"), i = new Image(s.w, s.h), hi = s.caption_hi, cap = s.caption || "";
        i.src = `${partUrl("fig")}/${s.figure}`; i.loading = "lazy"; i.alt = hi || cap || "किताब का चित्र"; b.type = "button"; b.setAttribute("aria-label", `चित्र बड़ा करो: ${i.alt}`); b.append(i); i.onerror = () => f.remove();
        b.onclick = () => { const d = el("dialog", "big"), x = el("button", "btn", "बंद करो"); x.onclick = () => d.close(); d.onclose = () => d.remove(); d.onclick = e => { if (e.target === d) d.close(); }; const pan = el("div", "pan"), full = i.cloneNode(); if (s.h > s.w * .9) full.className = "tall"; pan.append(full); d.append(pan, x); document.body.append(d); d.showModal(); };
        f.append(b); if (hi || cap) { const c = el("figcaption"); c.append(label("", "span", [hi || cap, hi || cap, cap || hi])); f.append(c); group.labels.push(c.firstChild); }
        para.append(f); continue;
      }
      if (s.formula) {
        const f = formula(s.formula); para.append(f);
        if (s.names) group.labels.push({ show: lv => { const n = formula(s.names[Math.min(lv, 2)]); f.className = n.className; f.replaceChildren(...n.childNodes); } });
        continue;
      }
      const box = el("div", "sent" + (/^[([]/.test(s.levels[4]) ? " note" : "")), vers = s.levels.map(() => el("p", "ver")), open = el("button", "open-line", "इस line को सुनो या आसान करो");
      open.type = "button"; box.append(...vers, open); box.dataset.i = sentences.length;
      const line = { levels: s.levels, vers, box, para: group, level: -1, down: 0, helped: false };
      sentences.push(line); group.lines.push(line); para.append(box);
    }
    if (!para.childNodes.length) continue;
    $("page").append(para); last = para;
  }
  endGroup();
  if (chapter.credit) {
    const c = el("p", "credit", "मूल पाठ: "), a = el("a", "", chapter.credit.book); a.href = chapter.credit.url;
    c.append(a, `, ${chapter.credit.licence}. Dheere ने इसे अलग-अलग levels में दोबारा लिखा है। ये levels भी इसी licence पर हैं।`); $("page").append(c);
  }
  draw(); $("wordSay").hidden = !live;
  let first = +store.get("level", 0) || 0;
  if (own && query.has("lv") && !store.get("path:" + own, {})[place.c]) { // the first time a chapter opens, it starts at its place on the path
    first = +query.get("lv") || 0; store.set("path:" + own, { ...store.get("path:" + own, {}), [place.c]: 1 }); store.set("level", first);
  }
  const start = Math.min(4, Math.max(0, first));
  alone = new Set(store.get("alone:" + chapter.id, []));
  store.get("steps:" + chapter.id, []).forEach((u, i) => { if (paras[i]) paras[i].up = +u || 0; });
  $("slider").value = goal = start; show(start);
  if (chapter.source === "hi" && chapter.terms.length) showTerms(chapter.terms);
  if (chapter.question) {
    $("answer").hidden = false; $("qHi").textContent = chapter.question.hi; $("qEn").textContent = chapter.question.en;
    $("rec").hidden = !(live && window.MediaRecorder && navigator.mediaDevices); $("typed").hidden = !live; $("sample").hidden = !chapter.question.sample;
  }
  if (chapter.recall?.length) {
    $("recall").hidden = false;
    recall($("recallBody"), chapter.recall, (q, ok) => { if (!ok) remember(q.word, q.options[q.answer], sentences.find(s => s.levels[4].toLowerCase().includes(base(q.word)))?.levels[4] || ""); }, true);
  }
  const due = dueQuestions();
  if (due.length) { $("review").hidden = false; recall($("reviewBody"), due, reviewed, false); }
  $("welcome").hidden = store.get("seen", false); $("welcomeCheck").hidden = !chapter.check?.length;
  $("openCheck").hidden = !chapter.check?.length;
})();

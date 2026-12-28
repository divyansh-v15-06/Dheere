"use strict";
const $ = id => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem("dheere:" + k)) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem("dheere:" + k, JSON.stringify(v)); } catch { /* private mode */ } },
};
const LEVELS = ["हिंदी से शुरू", "आधी English", "आसान English", "लगभग पूरी English"];

/* ---------- covers: a cloth book with a paper label and one drawing in chalk ---------- */
const ART = {
  coil: '<path d="M6 40h12c0-26 14-26 14 0s14 26 14 0 14-26 14 0 14 26 14 0h20"/><path d="M26 8c-4-4 4-6 0-10M50 8c-4-4 4-6 0-10M74 8c-4-4 4-6 0-10"/>',
  slide: '<path d="M4 54h92M10 62l6-8M26 62l6-8M42 62l6-8M58 62l6-8M74 62l6-8"/><path d="M30 24h34v30H30zM66 36h24M83 30l8 6-8 6M28 48H10M16 43l-7 5 7 5"/>',
  apple: '<path d="M50 24c-12-10-28 0-24 18 3 14 14 22 24 16 10 6 21-2 24-16 4-18-12-28-24-18zM50 24c0-8 2-12 8-16M54 14c6-6 14-4 16-2-4 6-10 6-16 2"/><path d="M12 14v18M7 27l5 6 5-6M90 30v18M85 43l5 6 5-6"/>',
  atom: '<ellipse cx="50" cy="32" rx="40" ry="12"/><ellipse cx="50" cy="32" rx="40" ry="12" transform="rotate(60 50 32)"/><ellipse cx="50" cy="32" rx="40" ry="12" transform="rotate(120 50 32)"/><circle cx="50" cy="32" r="4"/>',
  wave: '<path d="M4 34c8-30 16-30 24 0s16 30 24 0 16-30 24 0 14 26 20 6M4 34h92"/>',
  flask: '<path d="M40 4h20M44 4v20L24 56c-2 4 0 8 5 8h42c5 0 7-4 5-8L56 24V4M33 44h34"/><circle cx="46" cy="54" r="3"/><circle cx="58" cy="52" r="2"/>',
  spoon: '<ellipse cx="50" cy="22" rx="19" ry="25"/><path d="M50 47v18M41 30a4 4 0 0 0 0-1M59 30a4 4 0 0 0 0-1M41 14q9-7 18 0"/>',
  eye: '<path d="M6 34Q50-10 94 34 50 78 6 34z"/><circle cx="50" cy="34" r="15"/><circle cx="50" cy="34" r="5"/>',
  fan: '<circle cx="50" cy="34" r="6"/><path d="M50 28C40 8 56-4 66 4 70 16 58 24 54 30M56 37c22-6 32 8 24 18-12 4-22-6-27-12M45 38C30 56 14 50 14 38c8-10 22-8 30-5"/>',
  shirt: '<path d="M36 6L14 20l8 16 10-5v33h36V31l10 5 8-16L64 6q-14 12-28 0zM44 36q6-8 12 0t-2 12-10-2 0-10"/>',
  heart: '<path d="M50 62C20 42 16 28 20 18c6-14 24-12 30 2 6-14 24-16 30-2 4 10 0 24-30 44zM10 38h22l6-10 8 20 6-10h38"/>',
  leaf: '<path d="M20 58C16 26 40 6 80 8c2 38-20 58-52 46M14 66c10-20 26-34 46-42M36 42l2-16M48 32l18 0"/>',
  helmet: '<path d="M18 46C18 8 82 8 82 46M8 46h84v8H8zM42 18v-6h16v6M42 18v18M58 18v18"/>',
  letter: '<path d="M24 0h40l14 14v52H24zM64 0v14h14M34 24h32M34 34h32M34 44h18"/><path d="M50 58c6-10 8 4 12-2s6 2 8-2"/>',
  message: '<path d="M14 6h72v42H46L30 62V48H14zM28 20h44M28 32h28"/>',
  maths: '<path d="M10 60h80M14 64V6M14 56C34 56 40 12 84 10M60 60V22M52 60a10 10 0 0 1 8-8"/>',
};
const CLOTH = ["#1b3fb5", "#1f4a3f", "#a8324f", "#6b3f1d", "#4a3b8f"];
function cover({ title, sub, art, color, tag = "a", lean = 0, tall = 0 }) {
  const b = el(tag, "book"); b.style.setProperty("--c", color); b.style.setProperty("--lean", lean + "deg"); b.style.setProperty("--tall", tall + "rem");
  if (tag === "button") b.type = "button";
  const label = el("span", "name"); label.append(el("b", "", title), el("small", "", sub));
  const pic = el("span", "art"); pic.innerHTML = `<svg viewBox="0 -8 100 80" aria-hidden="true">${ART[art]}</svg>`;
  b.append(label, pic); return b;
}
const pick = (s, list) => list[[...s].reduce((n, c) => n + c.codePointAt(0), 0) % list.length];

/* ---------- the shelf ---------- */
const LESSONS = [ // our own lessons: no PDF needed
  { title: "बारिश में छूटी साइकिल", sub: "Chemical Reactions", art: "flask", color: "#a8324f", href: "read.html?chapter=reactions", tall: .5 },
  { title: "हल्दी का दाग़ लाल क्यों हुआ?", sub: "Acids and Bases", art: "shirt", color: "#b0641a", href: "read.html?chapter=acids", tall: .6 },
  { title: "तुम सोते हो, तो कौन जागता है?", sub: "Life Processes", art: "heart", color: "#2f6b4f", href: "read.html?chapter=life" },
  { title: "चम्मच में उल्टा चेहरा", sub: "Light", art: "spoon", color: "#1b3fb5", href: "read.html?chapter=light" },
  { title: "मीना को board नहीं दिखता", sub: "Human Eye", art: "eye", color: "#1f4a3f", href: "read.html?chapter=eye", tall: .7 },
  { title: "घर की बिजली", sub: "Electricity", art: "coil", color: "#6b3f1d", href: "read.html?chapter=electricity", tall: .3 },
  { title: "पंखा घूमता कैसे है?", sub: "Magnetic Effects", art: "fan", color: "#4a3b8f", href: "read.html?chapter=magnet" },
];
const WORK = [ // the same bridge, for people who already know their job
  { title: "Machine के पास लगा notice", sub: "Safety notice", art: "helmet", color: "#8a5a12", href: "read.html?chapter=safety", tall: .4 },
  { title: "Sign करने से पहले पढ़ लो", sub: "Job letter", art: "letter", color: "#1f4a6b", href: "read.html?chapter=letter", tall: .6 },
  { title: "वो message, जो तुम लिखकर मिटा देते हो", sub: "Message to a manager", art: "message", color: "#7a2f5a", href: "read.html?chapter=message", tall: .5 },
];
const OPEN = [
  { title: "घर्षण", sub: "Sample, हिंदी से", art: "slide", color: "#1f4a3f", href: "read.html?chapter=gharshan" },
  { title: "तार गर्म क्यों होता है?", sub: "Sample, English से", art: "atom", color: "#a8324f", href: "read.html?chapter=resistance", lean: -1.5 },
  { title: "न्यूटन के गति के नियम", sub: "Sample, Wikibooks", art: "apple", color: "#1b3fb5", href: "read.html?chapter=newton", tall: .7 },
];
const SCHOOL = [
  ["भौतिकी", "कक्षा 11", "apple", "hi"], ["Physics", "Class 11", "wave", "en"], ["रसायन विज्ञान", "कक्षा 11", "flask", "hi"], ["जीव विज्ञान", "कक्षा 11", "leaf", "hi"],
  ["गणित", "कक्षा 11", "maths", "hi"], ["विज्ञान", "कक्षा 10", "coil", "hi"], ["Science", "Class 10", "atom", "en"], ["विज्ञान", "कक्षा 9", "slide", "hi"],
];
let slot, maxMb = 120, keeps = true;
fetch("api/health").then(r => r.json()).then(h => { maxMb = h.max_mb || maxMb; if ($("maxMb")) $("maxMb").textContent = maxMb; if (h.keeps === false) { keeps = false; if ($("gone")) $("gone").textContent = "server के रुकने पर हट जाती है, इसलिए अपनी PDF संभालकर रखो"; if (book?.state === "ready") drawBook(); } }).catch(() => {});
/* ---------- the digital library. A public site has only the names: a book there is in pencil until the student brings its PDF ---------- */
const LOOK = { Science: ["atom", 4], Physics: ["wave", 0], Chemistry: ["flask", 2], Biology: ["leaf", 1], Mathematics: ["maths", 3] };
const RACKS = [["Science और Maths", s => LOOK[s]], ["बाकी विषय", s => !LOOK[s]]];
async function drawLibrary() {
  let all; try { const r = await fetch("api/library"); all = (await r.json()).books; } catch { return; }
  if (!all?.length) return;
  $("digital").hidden = false; $("schoolBox").hidden = true;
  const want = { class: 10, lang: "hi", ...store.get("rack", {}) };
  const tabs = (box, key, list) => { $(box).replaceChildren(...list.map(([v, t]) => { const b = el("button", "tab", t); b.type = "button"; b.setAttribute("aria-pressed", want[key] === v); b.onclick = () => { want[key] = v; store.set("rack", want); draw(); }; return b; })); };
  const draw = () => {
    tabs("classes", "class", [...new Set(all.map(b => b.class))].map(c => [c, `कक्षा ${c}`])); tabs("langs", "lang", [["hi", "हिंदी की किताबें"], ["en", "English की किताबें"]]);
    const here = all.filter(b => b.class === want.class && b.lang === want.lang);
    $("digitalNote").textContent = here[0]?.here ? `${here.length} किताबें। कोई भी chapter खोलो, Dheere उसे छोटे हिस्सों में तैयार करेगा।` : `${here.length} किताबें। अपनी किताब चुनो और उसकी PDF डालो। NCERT की PDF ncert.nic.in पर मुफ़्त मिलती है।`; $("racks").replaceChildren();
    for (const [name, fits] of RACKS) {
      const some = here.filter(b => fits(b.subject)); if (!some.length) continue;
      const row = el("div", "shelf"); $("racks").append(el("h3", "rack", name), row);
      some.forEach((b, i) => {
        const [art, cloth] = LOOK[b.subject] || [pick(b.subject, ["slide", "coil", "apple", "wave"]), [...b.subject].length % CLOTH.length];
        const subject = b.name || b.subject, sub = b.title.startsWith(subject.slice(0, 6)) ? `${b.chapters} chapters` : `${subject}, ${b.chapters} chapters`, title = `${b.title}, ${b.lang === "hi" ? "कक्षा" : "Class"} ${b.class}`;
        if (!b.here) {
          const c = pencil(b.title, sub, art, e => ask({ title, lang: b.lang, art, from: e.currentTarget, ready: b.ready }));
          c.classList.add("listed"); c.classList.toggle("long", b.title.length > 26 || b.title.split(" ").some((w) => w.length > 10)); c.style.setProperty("--tone", CLOTH[cloth]);
          if (b.ready.length) c.querySelector(".name").append(el("em", "ready", `${b.ready.length} तैयार`));
          return row.append(c);
        }
        const c = cover({ title: b.title, sub, art, color: CLOTH[cloth], tag: "button", lean: i % 4 === 2 ? -1.5 : 0, tall: i % 3 * .35 });
        c.onclick = async () => {
          c.disabled = true; c.classList.add("opening"); $("digitalNote").textContent = `${b.title} खुल रही है…`;
          try { const r = await fetch(`api/library/${b.id}`, { method: "POST" }), j = await r.json(); if (!r.ok) throw Error(j.detail); location.href = `library.html?book=${j.id}`; }
          catch (e) { c.disabled = false; c.classList.remove("opening"); $("digitalNote").textContent = e.message || "किताब नहीं खुली। फिर कोशिश करो।"; }
        };
        row.append(c);
      });
    }
  };
  draw();
}
function drawShelf() {
  $("shelfView").hidden = false;
  const mine = store.get("books", []);
  mine.forEach((b, i) => {
    const c = cover({ title: b.title, sub: b.lang === "hi" ? "हिंदी" : "English", art: b.art || pick(b.title, ["atom", "wave", "apple", "coil"]), color: b.color, lean: i % 3 === 1 ? -1.5 : 0, tall: i % 2 * .5 });
    c.href = `library.html?book=${b.id}`; $("mine").append(c);
  });
  slot = pencil("अपनी किताब", "PDF या photo", null, () => ask({})); slot.classList.add("slot"); $("mine").append(slot);
  for (const b of LESSONS) { const c = cover(b); c.href = b.href; $("lessons").append(c); }
  for (const b of WORK) { const c = cover(b); c.href = b.href; $("work").append(c); }
  for (const b of OPEN) { const c = cover(b); c.href = b.href; $("mine").append(c); }
  drawLibrary();
  SCHOOL.forEach(([t, s, art, lang]) => $("school").append(pencil(t, s, art, e => ask({ title: `${t}, ${s}`, lang, art, from: e.currentTarget }))));
}
function pencil(title, sub, art, onclick) {
  const b = cover({ title, sub, art: art || "atom", color: "transparent", tag: "button" }); b.classList.add("pencil"); b.onclick = onclick;
  if (!art) b.querySelector(".art").innerHTML = '<svg viewBox="0 -8 100 80" aria-hidden="true"><path d="M50 10v44M28 32h44"/></svg>';
  return b;
}

/* ---------- put a book on the shelf ---------- */
let want = {}, files = [];
function ask(w) {
  want = w; files = []; $("addForm").reset(); $("addError").textContent = ""; showFiles();
  $("readyNote").hidden = !w.ready?.length; $("readyNote").textContent = w.ready?.length ? `पहले से तैयार: ${w.ready.join(", ")}। इनमें से किसी एक chapter की NCERT PDF डालो, वह तुरंत खुलेगा।` : "";
  $("name").value = w.title || ""; document.querySelector(`[name=lang][value=${w.lang || "hi"}]`).checked = true; $("add").showModal();
}
function showFiles() {
  $("dropName").textContent = !files.length ? "PDF, zip या पन्नों की photo चुनो" : files.length === 1 ? files[0].name : `${files.length} ${files[0].type.startsWith("image/") ? "photo" : "PDF"}`;
  $("drop").classList.toggle("has", files.length > 0);
}
function take(list) {
  const all = [...list], pdfs = all.filter(f => f.type === "application/pdf" || /\.pdf$/i.test(f.name)).slice(0, 40), pdf = all.find(f => /\.zip$/i.test(f.name)) || pdfs[0];
  files = pdf ? (pdf === pdfs[0] ? pdfs : [pdf]) : all.filter(f => f.type.startsWith("image/")).sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true })).slice(0, 12);
  $("addError").textContent = files.length ? "" : "PDF, zip या photo ही चल सकती है।"; showFiles();
  if (files.length === 1 && pdf && !$("name").value) $("name").value = pdf.name.replace(/\.(pdf|zip)$/i, "").replace(/[_-]+/g, " ").slice(0, 80);
}
$("file").onchange = e => take(e.target.files);
for (const t of ["dragover", "dragleave", "drop"]) $("drop").addEventListener(t, e => { e.preventDefault(); $("drop").classList.toggle("over", t === "dragover"); if (t === "drop") take(e.dataTransfer.files); });
$("addNo").onclick = () => $("add").close();
async function small(photo) { // a phone photo is far bigger than the reader needs
  let img; try { img = await createImageBitmap(photo, { imageOrientation: "from-image" }); } catch { throw Error(`${photo.name} नहीं खुली। JPG या PNG photo डालो।`); }
  const k = Math.min(1, 2200 / Math.max(img.width, img.height)), c = el("canvas"); c.width = img.width * k; c.height = img.height * k;
  const g = c.getContext("2d"); g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height); g.drawImage(img, 0, 0, c.width, c.height);
  return new Promise(f => c.toBlob(f, "image/jpeg", .85));
}
$("addForm").onsubmit = async e => {
  e.preventDefault();
  if (!files.length) { $("addError").textContent = "पहले PDF या photo चुनो।"; return; }
  if (!files[0].type.startsWith("image/") && files.reduce((n, f) => n + f.size, 0) > maxMb * 1e6) { $("addError").textContent = `कुल ${maxMb} MB तक की files डालो।`; return; }
  const title = $("name").value.trim(), lang = document.querySelector("[name=lang]:checked").value, color = pick(title, CLOTH), target = want.from || slot, body = new FormData();
  $("addGo").disabled = true;
  try {
    for (const f of files) body.append("files", files[0].type.startsWith("image/") ? await small(f) : f, f.name);
    body.append("title", title || "मेरी किताब"); body.append("lang", lang); $("add").close();
    target.style.setProperty("--c", color); target.classList.add("inking"); target.scrollIntoView({ block: "center", behavior: "smooth" });
    const id = await new Promise((ok, no) => { // XHR, because fetch cannot report upload progress
      const x = new XMLHttpRequest(); x.open("POST", "api/books");
      x.upload.onprogress = p => target.style.setProperty("--p", p.loaded / p.total * 100 + "%");
      x.onerror = () => no(Error("Internet नहीं चल रहा। Connection देखकर फिर कोशिश करो।"));
      x.onload = () => { let j = {}; try { j = JSON.parse(x.responseText); } catch { /* a proxy page */ } x.status === 200 ? ok(j.id) : no(Error(typeof j.detail === "string" ? j.detail : "किताब नहीं पहुँची। फिर कोशिश करो।")); };
      x.send(body);
    });
    store.set("books", [{ id, title, lang, color, art: want.art }, ...store.get("books", [])]);
    target.style.setProperty("--p", "100%"); setTimeout(() => location.href = `library.html?book=${id}`, matchMedia("(prefers-reduced-motion:reduce)").matches ? 0 : 500);
  } catch (x) { target.classList.remove("inking"); target.style.removeProperty("--p"); $("addError").textContent = x.message; if (!$("add").open) $("add").showModal(); }
  $("addGo").disabled = false;
};

/* ---------- one book: its contents page ---------- */
const id = new URLSearchParams(location.search).get("book"), api = `api/books/${encodeURIComponent(id)}`;
let book, openKey, timer, editing = false;
async function call(url, options) {
  let r; try { r = await fetch(url, options); } catch { throw Error("Internet नहीं चल रहा। Connection देखकर फिर कोशिश करो।"); }
  const j = await r.json().catch(() => ({})); if (!r.ok) { const e = Error(typeof j.detail === "string" ? j.detail : "कुछ गड़बड़ हुई। फिर कोशिश करो।"); e.gone = r.status === 404; throw e; } return j;
}
async function refresh() {
  clearTimeout(timer);
  try { book = await call(api); drawBook(); } catch (e) {
    $("bookStatus").textContent = e.message;
    if (e.gone) { $("bookTitle").textContent = "किताब नहीं मिली"; store.set("books", store.get("books", []).filter(b => b.id !== id)); return; }
  }
  if (!book || book.state === "looking" || book.chapters.some(c => c.state === "making" || c.sections?.some(s => s.state === "making"))) timer = setTimeout(refresh, 1500);
}
function drawBook() {
  $("bookTitle").textContent = book.title; $("bookMeta").textContent = `${book.pages} पन्ने`; document.title = `${book.title}: Dheere`;
  const shelf = store.get("books", []);  // a book opened from its link belongs on this shelf too
  if (!shelf.some(b => b.id === id)) store.set("books", [{ id, title: book.title, lang: book.lang, color: pick(book.title, CLOTH) }, ...shelf]);
  const looking = book.state === "looking", seen = store.get("read:" + id, {});
  $("bookStatus").classList.toggle("busy", looking);
  $("bookStatus").textContent = looking ? "किताब के chapters ढूँढ रहे हैं…" : book.sure ? "" : book.how === "whole"
    ? "इस किताब के chapters अपने आप नहीं मिले। \"Chapters ठीक करो\" दबाकर उनके नाम और पन्ने लिख दो।" : "पन्नों के numbers हमारा अंदाज़ा हैं। पढ़ने से पहले एक बार मिला लो।";
  $("tools").hidden = looking || editing; $("keep").hidden = looking; $("keep").textContent = `${keeps ? `यह किताब ${book.days} दिन बाद server से हट जाएगी।` : "Server रुकने पर यह किताब हट जाएगी, इसलिए अपनी PDF संभालकर रखो।"} यह सिर्फ़ इसी browser की shelf पर दिखती है।`;
  if (editing) return;
  const list = $("chapters"), n = book.chapters.length, had = document.activeElement?.closest?.("[data-key]")?.dataset.key; list.textContent = "";
  book.chapters.forEach((c, i) => {
    const li = el("li"), b = el("button", "chap"), level = n > 2 ? Math.min(3, Math.floor(i * 4 / n)) : null, done = seen[c.key] || []; b.type = "button"; b.dataset.key = c.key; b.setAttribute("aria-expanded", c.key === openKey);
    b.append(el("span", "no", i + 1), el("span", "t", c.title), el("span", "dots"), el("span", "pg", `पन्ने ${c.from}–${c.to}`));
    b.onclick = () => { openKey = openKey === c.key ? null : c.key; if (openKey && (c.state === "none" || c.state === "failed")) begin(c); drawBook(); };
    li.append(b);
    if (level !== null) { const p = el("span", "help"); p.style.setProperty("--h", 1 - level * .28); p.append(el("i"), el("small", "", LEVELS[level])); li.append(p); }
    if (c.key === openKey) li.append(inside(c, level, done));
    list.append(li); if (had === c.key) b.focus({ preventScroll: true });
  });
}
function inside(c, level, done) {
  const box = el("div", "inside");
  if (c.state === "failed") { box.append(el("p", "", c.message)); const b = el("button", "btn quiet small", "फिर से कोशिश करो"); b.type = "button"; b.onclick = () => begin(c); box.append(b); return box; }
  if (c.state !== "ready") { box.append(el("p", "busy", `पन्ने ${c.from} से ${c.to} पढ़ रहे हैं…`)); return box; }
  if (c.paged) return pages(c, level, done, box);
  const next = c.sections.findIndex((_, k) => !done.includes(k)), row = el("div", "parts");
  const card = (cls, href, head, text, note) => { const a = el("a", "part " + cls); a.href = href; a.append(el("b", "", head), el("span", "", text), el("small", "", note)); row.append(a); };
  const partUrl = k => `read.html?${new URLSearchParams({ book: id, c: c.key, s: k, ...(level !== null ? { lv: level } : {}) })}`;
  if (c.sections.length > 6) { // a real chapter: its topics, each with small numbered parts
    let topic = null, parts; const map = el("div", "topics");
    c.sections.forEach((s, k) => {
      if (s.topic !== topic) { topic = s.topic; parts = el("span", "steps"); const t = el("div", "topic"); t.append(el("span", "", topic || "शुरुआत"), parts); map.append(t); }
      const a = el("a", done.includes(k) ? "done" : k === next ? "next" : s.state === "making" ? "making" : "", k + 1), what = done.includes(k) ? "खोल चुके हो" : k === next ? "यहाँ से पढ़ो" : `${s.lines} lines`;
      a.href = partUrl(k); a.title = `${s.title}: ${what}`; a.setAttribute("aria-label", `हिस्सा ${k + 1}, ${s.title}, ${what}`); parts.append(a);
    });
    if (next >= 0) { const go = el("a", "btn link", done.length ? `आगे पढ़ो: हिस्सा ${next + 1}` : "पढ़ना शुरू करो"); go.href = partUrl(next); box.append(go); }
    box.append(map);
  } else c.sections.forEach((s, k) => card(done.includes(k) ? "done" : k === next ? "next" : "", partUrl(k),
    `हिस्सा ${k + 1}`, s.title || `${s.lines} lines`, done.includes(k) ? "खोल चुके हो" : s.state === "ready" ? "तैयार है" : s.state === "making" ? "लिखा जा रहा है…" : `${s.lines} lines`));
  if (c.exercises) card("ex", `read.html?${new URLSearchParams({ book: id, c: c.key, s: "exercises" })}`, "अभ्यास", `${c.exercises} सवाल`, "पहले खुद जवाब दो");
  box.append(row); const a = el("a", "pdf", "किताब का असली पन्ना देखो"); a.href = `${api}/${c.key}/pdf`; a.target = "_blank"; a.rel = "noopener"; box.append(a); return box;
}
function pages(c, level, done, box) { // one tile for each page of the book; a page is prepared when the student opens it
  const url = s => `read.html?${new URLSearchParams({ book: id, c: c.key, s, ...(level !== null ? { lv: level } : {}) })}`, next = c.sections.findIndex((_, k) => !done.includes(k)), grid = el("div", "pages");
  if (next >= 0) { const go = el("a", "btn link", done.length ? `आगे पढ़ो: पन्ना ${c.from + next}` : "पहला पन्ना पढ़ो"); go.href = url(next); box.append(go); }
  box.append(el("p", "under", "एक पन्ना पढ़ो, तब तक अगला तैयार होता है। कोई भी पन्ना सीधे खोल सकते हो।"));
  c.sections.forEach((s, k) => {
    const how = done.includes(k) ? "done" : s.state === "ready" ? "ready" : s.state === "making" ? "making" : "", a = el("a", `leaf ${how}${k === next ? " next" : ""}`), note = { done: "पढ़ लिया", ready: "तैयार", making: "बन रहा है" }[how] || "";
    a.href = url(k); a.append(el("i"), el("b", "", c.from + k), el("small", "", note)); a.setAttribute("aria-label", `पन्ना ${c.from + k}${s.title ? `, ${s.title}` : ""}${note ? `, ${note}` : ""}`); if (s.title) a.title = s.title; grid.append(a);
  });
  const real = el("a", "pdf", "किताब का असली पन्ना देखो"); real.href = `${api}/${c.key}/pdf`; real.target = "_blank"; real.rel = "noopener"; box.append(grid, real); return box;
}
async function begin(c) {
  c.state = "making"; drawBook();
  try { book = await call(`${api}/${c.key}/read`, { method: "POST" }); } catch (e) { c.state = "failed"; c.message = e.message; }
  drawBook(); if (c.state !== "failed") { clearTimeout(timer); timer = setTimeout(refresh, 1200); }
}

/* ---------- the student corrects the chapters ---------- */
function editRow(c = { title: "", from: "", to: "" }) {
  const r = el("div", "erow"), mk = (cls, value, label, type) => { const i = el("input", cls); i.value = value; i.setAttribute("aria-label", label); i.required = true; if (type) { i.type = type; i.min = 1; i.max = book.pages; } else i.maxLength = 120; return i; };
  const x = el("button", "btn quiet small", "✕"); x.type = "button"; x.setAttribute("aria-label", "यह chapter हटाओ"); x.onclick = () => r.remove();
  r.append(mk("et", c.title, "Chapter का नाम"), mk("en", c.from, "पहला पन्ना", "number"), el("span", "", "से"), mk("en", c.to, "आख़िरी पन्ना", "number"), x); return r;
}
$("fix").onclick = () => {
  editing = true; const f = $("edit"); f.textContent = ""; f.hidden = false; $("chapters").hidden = true; $("tools").hidden = true;
  const rows = el("div"), more = el("button", "btn quiet small", "एक chapter जोड़ो"), a = el("a", "pdf", "PDF खोलकर पन्ने देखो"), err = el("p", "err"), row = el("div", "row"), ok = el("button", "btn", "ठीक है"), no = el("button", "btn quiet", "रहने दो");
  book.chapters.forEach(c => rows.append(editRow(c))); more.type = no.type = "button"; a.href = `${api}/pdf`; a.target = "_blank"; a.rel = "noopener"; a.hidden = book.files > 1; err.setAttribute("role", "alert");
  more.onclick = () => { const r = editRow(); rows.append(r); r.firstChild.focus(); }; no.onclick = stopEdit; row.append(ok, no, more);
  f.append(el("p", "", "यहाँ PDF के पन्नों की गिनती लिखो, किताब पर छपा number नहीं।"), a, rows, err, row); rows.querySelector("input").focus();
  f.onsubmit = async e => {
    e.preventDefault(); ok.disabled = true;
    const data = [...rows.children].map(r => { const [t, a, b] = r.querySelectorAll("input"); return { title: t.value, start: +a.value, end: +b.value }; });
    try { book = await call(`${api}/chapters`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) }); stopEdit(); } catch (x) { err.textContent = x.message; ok.disabled = false; }
  };
};
function stopEdit() { editing = false; $("edit").hidden = true; $("chapters").hidden = false; drawBook(); $("fix").focus(); }
let sure = false;
$("remove").onclick = async () => {
  if (!sure) { sure = true; $("remove").textContent = "पक्का? फिर दबाओ"; setTimeout(() => { sure = false; $("remove").textContent = "Shelf से हटाओ"; }, 4000); return; }
  try { await call(api, { method: "DELETE" }); } catch (e) { if (!e.gone) { $("bookStatus").textContent = e.message; return; } }
  store.set("books", store.get("books", []).filter(b => b.id !== id)); location.href = "library.html";
};

if (id) {
  $("bookView").hidden = false; $("toShelf").hidden = false; refresh();
  addEventListener("pageshow", e => { if (e.persisted) refresh(); });
} else drawShelf();

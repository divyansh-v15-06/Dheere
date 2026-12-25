"use strict";
// One sentence, hand-written at five levels. {word|meaning} puts the Hindi above the word.
const STEPS = [
  ["hi", "हिंदी किताब", "चीनी गरम चाय में जल्दी घुलती है, क्योंकि चाय के कण तेज़ चलते हैं।"],
  ["hi", "science के नाम English में", "चीनी गरम चाय में जल्दी dissolve होती है, क्योंकि चाय के particles तेज़ चलते हैं।"],
  ["hi", "थोड़ी और English", "Sugar hot tea में जल्दी dissolve होती है, क्योंकि tea के particles fast चलते हैं।"],
  ["en", "आसान English, ऊपर हिंदी मतलब", "Sugar {dissolves|घुलती है} faster in hot tea because the tea {particles|कण} move faster."],
  ["en", "English किताब। Science वही रही, बस नाम बदले।", "Sugar dissolves more rapidly in hot tea because the particles of the tea move faster."],
];
const line = document.getElementById("line"), slider = document.getElementById("slider"), stepName = document.getElementById("stepName");
function show() {
  const [lang, name, text] = STEPS[+slider.value];
  line.lang = lang; line.textContent = "";
  for (const part of text.split(/(\{[^}]+\}|[\u0900-\u097F]+(?:\s+[\u0900-\u097F]+)*)/)) {
    const g = part.match(/^\{(.+)\|(.+)\}$/), e = document.createElement("span");
    if (g) {
      e.className = "w g"; const i = document.createElement("i"), m = document.createElement("span"), u = document.createElement("u");
      m.textContent = g[2]; u.textContent = g[1]; i.append(m); e.append(i, u);
    } else { e.textContent = part; if (/[\u0900-\u097F]/.test(part)) e.className = "hi"; }
    line.append(e);
  }
  stepName.textContent = name; slider.setAttribute("aria-valuetext", name);
}
show();

const still = matchMedia("(prefers-reduced-motion:reduce)").matches;
const $ = id => document.getElementById(id);

/* ---------- opening: write, print, join ---------- */
const anims = [];
function play(el, frames, delay, duration, easing = "ease-out") { // before its turn an element holds its first frame; after, its normal look
  const a = el.animate(frames, { delay, duration, easing, fill: "backwards" }); anims.push(a); return a;
}
const fade = [{ opacity: 0 }, { opacity: 1 }], rise = [{ opacity: 0, transform: "translateY(.6rem)" }, { opacity: 1, transform: "none" }];
const wipe = [{ clipPath: "inset(-20% 100% -20% 0)" }, { clipPath: "inset(-20% -5% -20% 0)" }];

function drawLinks() { // one highlighter stroke from each Hindi word to the same word in English
  const svg = $("links"), box = $("pair").getBoundingClientRect(); svg.textContent = "";
  svg.setAttribute("viewBox", `0 0 ${box.width} ${box.height}`);
  return [1, 2, 3, 4].map(k => {
    const a = $("lineA").querySelector(`[data-k="${k}"]`).getBoundingClientRect(), b = $("lineB").querySelector(`[data-k="${k}"]`).getBoundingClientRect();
    const x1 = a.left + a.width / 2 - box.left, y1 = a.bottom - box.top, x2 = b.left + b.width / 2 - box.left, y2 = b.top - box.top, m = (y1 + y2) / 2;
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("d", `M${x1} ${y1}C${x1} ${m} ${x2} ${m} ${x2} ${y2}`); path.setAttribute("pathLength", 1); svg.append(path);
    return path;
  });
}
function opening() {
  anims.splice(0).forEach(a => a.cancel());
  const paths = drawLinks(), box = $("pair").getBoundingClientRect(), pen = $("pen");
  play($("h1a"), wipe, 100, 700); play($("whenA"), fade, 500, 300);
  let t = 900;
  const words = [...$("lineA").children], from = t;
  const spots = words.flatMap(w => { // the pen follows each word as it is written
    const r = w.getBoundingClientRect(), d = 90 + r.width * 1.7, y = r.bottom - box.top - r.height * .3 - 34, s = t;
    play(w, wipe, t, d, "linear"); t += d + 45;
    return [[s, r.left - box.left, y], [s + d, r.right - box.left, y]];
  });
  const span = t - from;
  play(pen, [{ opacity: 0, transform: `translate(${spots[0][1]}px,${spots[0][2] - 20}px)`, offset: 0 },
    ...spots.map(([s, x, y], i) => ({ opacity: 1, transform: `translate(${x}px,${y + (i % 2 ? -3 : 3)}px)`, offset: Math.min(.97, .01 + (s - from) / span * .96) })),
    { opacity: 0, transform: `translate(${spots.at(-1)[1] + 30}px,${spots.at(-1)[2] - 30}px)`, offset: 1 }], from, span, "linear");
  play($("thinkA"), rise, t + 100, 400); t += 900;
  play($("h1b"), wipe, t, 800); t += 700;
  play($("whenB"), fade, t, 300);
  [...$("lineB").children].forEach((w, i) => play(w, fade, t + i * 60, 120)); t += 900;
  play($("thinkB"), rise, t, 400); t += 1300;
  paths.forEach((p, i) => {
    const k = i + 1, mark = [{ backgroundSize: "0% 100%" }, { backgroundSize: "100% 100%" }];
    play($("lineA").querySelector(`[data-k="${k}"]`), mark, t, 220);
    play(p, [{ strokeDashoffset: 1 }, { strokeDashoffset: 0 }], t + 180, 420, "ease-in-out");
    play($("lineB").querySelector(`[data-k="${k}"]`), mark, t + 560, 220);
    const label = $("circuit").querySelector(`[data-l="${k}"]`); // the drawing changes its language with the line
    if (label) { play(label.querySelector(".lh"), [{ opacity: 1 }, { opacity: 0 }], t + 560, 250); play(label.querySelector(".le"), fade, t + 700, 300); }
    t += 620;
  });
  play($("turn"), rise, t + 300, 500); play($("gist"), fade, t + 700, 600);
  document.documentElement.classList.remove("wait");
}
const finish = () => anims.forEach(a => a.finish());
if (still) { document.fonts.ready.then(drawLinks); $("again").hidden = true; }
else Promise.race([document.fonts.ready, new Promise(r => setTimeout(r, 1500))]).then(opening);
$("again").onclick = () => { opening(); $("open").scrollIntoView({ behavior: "smooth" }); };
$("open").addEventListener("click", e => { if (!e.target.closest("a,button")) finish(); }); // tap to skip
let wide = innerWidth;
addEventListener("resize", () => { if (innerWidth !== wide) { wide = innerWidth; finish(); drawLinks(); } });

/* ---------- further down: each part plays once, when it is seen ---------- */
function whenSeen(el, run, part = .5) {
  new IntersectionObserver((seen, o) => { if (seen.some(s => s.isIntersecting)) { o.disconnect(); run(); } }, { threshold: part }).observe(el);
}
let demo;
const change = () => { show(); if (!still) line.animate(rise, { duration: 260, easing: "ease-out" }); };
["pointerdown", "keydown"].forEach(e => slider.addEventListener(e, () => clearInterval(demo)));
slider.addEventListener("input", change);
if (!still) {
  whenSeen($("try"), () => {
    if (+slider.value) return;
    demo = setInterval(() => { slider.value = +slider.value + 1; change(); if (+slider.value === 4) clearInterval(demo); }, 1500);
  });
  document.querySelectorAll(".chit").forEach(c => whenSeen(c, () => {
    const tilt = `rotate(${getComputedStyle(c).getPropertyValue("--r")})`, grow = (e, from, delay = 350) => e.animate([from, {}], { delay, duration: 900, easing: "cubic-bezier(.2,.8,.2,1)", fill: "backwards" });
    c.animate([{ opacity: 0, transform: `translateY(-2.5rem) rotate(${c.matches(":nth-child(odd)") ? -7 : 7}deg)` }, { opacity: 1, transform: tilt }], { duration: 520, easing: "cubic-bezier(.2,1.3,.4,1)", fill: "backwards" });
    c.querySelectorAll(".cells i").forEach((e, k) => e.animate([{ transform: "scale(0)" }, { transform: "scale(1)" }], { delay: 300 + k * 16, duration: 220, easing: "ease-out", fill: "backwards" }));
    c.querySelectorAll(".hundred li").forEach((l, k) => l.animate(rise, { delay: 300 + [500, 850, 1500][k], duration: 350, easing: "ease-out", fill: "backwards" }));
    c.querySelectorAll(".bar i").forEach((e, k) => grow(e, { width: "0%" }, 350 + k * 250));
    c.querySelectorAll(".cols i").forEach((e, k) => grow(e, { height: "0%" }, 350 + k * 300));
    c.querySelectorAll(".fill").forEach(e => grow(e, { transform: "scaleY(0)" }));
  }, .25));
  document.querySelectorAll(".doodles").forEach(d => whenSeen(d, () => {
    d.querySelectorAll("svg *").forEach((e, k) => e.hasAttribute("stroke-dasharray") || e.animate([{ strokeDashoffset: 1 }, { strokeDashoffset: 0 }], { delay: k * 90, duration: 900, easing: "ease-in-out", fill: "backwards" }));
    d.querySelectorAll("span").forEach((e, k) => e.animate(wipe, { delay: 300 + k * 250, duration: 700, fill: "backwards" }));
  }, .2));
  document.querySelectorAll(".leg").forEach((l, n) => whenSeen(l, () => l.querySelectorAll("li").forEach((e, i) => e.animate([{ opacity: 0, transform: "translateY(-2rem)" }, { opacity: 1, transform: "none" }], { delay: n * 180 + i * 130, duration: 480, easing: "cubic-bezier(.2,1.2,.4,1)", fill: "backwards" })), .2));
  whenSeen($("fadehelp"), () => $("fadehelp").querySelectorAll("i").forEach((e, k) => e.animate([{ height: "0%" }, {}], { delay: k * 160, duration: 600, easing: "ease-out", fill: "backwards" })), .4);
}

/* ---------- Ravi's story: scrolling is walking. Everything below is a function of one number, t ---------- */
const saga = $("beats"), stage = $("stage"), hero = $("hero"), ravi = hero.firstElementChild, dog = $("dog"), bricks = [...stage.querySelectorAll(".brick")];
const T = 13, REST = [.5, 1.5, 2.4, 3.4, 4.7, 6.45, 8.25, 9.4, 11.4, 12.6]; // T: length of the story. REST: the stills shown when motion is turned off
const WALK = [[0, 0], [1, 30], [2.8, 30], [4, 137], [5, 137], [5.7, 171], [9.4, 171], [11, 277], [T, 277]]; // [t, where Ravi stands]
const SAY = [[1, 1.85], [1.95, 2.85], [4.05, 4.95], [6.05, 6.7], [7.9, 8.7], [11, 11.75], [11.85, T + 1]], NOTE = [[-9, .95], [2.95, 3.95], [4.2, 5.2], [5.35, 6.45], [6.55, 8.45], [8.75, 10.6], [12.05, T + 1]];
const says = [...stage.querySelectorAll(".say-b")], notes = [...stage.querySelectorAll(".note")];
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), part = (t, a, b) => clamp((t - a) / (b - a)), ease = k => k * k * (3 - 2 * k), mix = (a, b, k) => a + (b - a) * k;
const bounce = k => k < .7 ? (k / .7) ** 2 : 1 - .07 * Math.sin((k - .7) / .3 * Math.PI);
function place(t) { // slow start, slow stop
  let i = 0; while (i < WALK.length - 2 && t > WALK[i + 1][0]) i++;
  const [a, x] = WALK[i], [b, y] = WALK[i + 1]; return mix(x, y, ease(part(t, a, b)));
}
const kept = new Map(), put = (el, prop, v) => { let o = kept.get(el); if (!o) kept.set(el, o = {}); if (o[prop] !== v) { o[prop] = v; el.style[prop] = v; } }; // touch only what changes
const bit = q => ravi.querySelector(q), turn = (el, deg, x, y) => { const v = `rotate(${deg.toFixed(1)} ${x} ${y})`; if (el.getAttribute("transform") !== v) el.setAttribute("transform", v); };
const limbs = { lf: bit(".leg-f"), lb: bit(".leg-b"), sf: bit(".leg-f .shin"), sb: bit(".leg-b .shin"), af: bit(".arm-f"), ab: bit(".arm-b"), fore: bit(".fore") }, paws = [dog.querySelector(".d1"), dog.querySelector(".d2")];

const props = [...$("world").querySelectorAll(".prop")].map(el => ({ el, x: parseFloat(el.style.left), w: parseFloat(el.style.width) }));
let across = 100, em = 10, hx = 12, top0 = 0, travel = 1, at = null, ticking = false, lastTick = 0;
saga.classList.add("live");
function measure() {
  em = parseFloat(getComputedStyle(stage).fontSize); const w = stage.clientWidth;
  across = w / em + 4; hx = Math.max(12, w / em * .36); top0 = saga.getBoundingClientRect().top + scrollY; travel = saga.offsetHeight - stage.offsetHeight;
  for (const s of says) { // each bubble sits above its speaker, but never leaves the screen
    const tail = (hx + +(s.dataset.who || 1)) * em, bw = s.offsetWidth, left = clamp(tail - bw * .4, 16, w - bw - 16);
    s.style.left = left + "px"; s.style.bottom = `calc(var(--floor) + ${(s.dataset.up || 21.5) * em + 14}px)`; s.style.setProperty("--tail", clamp(tail - left, 26, bw - 26) + "px");
  }
}
const moment = () => clamp((scrollY - top0) / travel, 0, 1) * T;
function paint() {
  const t = still ? REST.reduce((a, b) => Math.abs(b - at) < Math.abs(a - at) ? b : a) : at;
  const X = place(t), D = place(t - .1), pace = clamp((place(t + .04) - place(t - .04)) * .4), trot = clamp((D - place(t - .16)) * .5);
  // the camera, with far things moving slower
  const pan = Math.sin(t * 1.7) * 1.4; // a slow sway, so the picture is alive while he stands still
  const shift = v => `translate3d(${(v * em).toFixed(1)}px,0,0)`;
  put($("world"), "transform", shift(hx + pan - X)); put($("wall"), "transform", shift(hx + pan - X)); put($("far"), "transform", shift(-20 + pan * .3 - X * .18)); put($("near"), "transform", shift(-10 + pan * .6 - X * .45));
  // light
  const night = part(t, 5, 6.2) * (1 - part(t, 7.9, 9.6));
  const glow = (el, v) => { put(el, "opacity", v.toFixed(3)); put(el, "visibility", v ? "visible" : "hidden"); }; // what cannot be seen is not drawn
  glow($("grey"), t > 8.2 ? 0 : part(t, 3.2, 4.4)); glow($("dawn"), part(t, 7.6, 8.2)); glow($("night"), night); glow($("dusk"), night * .5);
  for (const p of props) { const l = p.x + hx + pan - X; put(p.el, "visibility", l < across && l + p.w > -4 ? "visible" : "hidden"); }
  put($("sun"), "transform", `translate3d(0,${mix(18, -3, ease(part(t, 8.4, 11.6))).toFixed(2)}em,0)`);
  // Ravi
  const step = Math.sin(X * .52), lift = Math.cos(X * .52), hop = part(t, 7.9, 8.05) * (1 - part(t, 8.05, 8.2));
  put(hero, "transform", `translate3d(${((hx + pan) * em).toFixed(1)}px,${(-(Math.abs(lift) * .5 * pace + hop * 3) * em).toFixed(1)}px,0)`);
  turn(limbs.lf, -step * 30 * pace, 57, 126); turn(limbs.lb, step * 30 * pace, 57, 126);
  turn(limbs.sf, Math.max(0, lift) * 42 * pace, 57, 158); turn(limbs.sb, Math.max(0, -lift) * 42 * pace, 57, 158);
  const point = Math.max(part(t, 1.9, 2.05) * (1 - part(t, 2.7, 2.85)), part(t, 7.8, 7.95) * (1 - part(t, 8.6, 8.9)), part(t, 11.8, 11.95)), itch = part(t, 4, 4.2) * (1 - part(t, 4.9, 5.05));
  turn(limbs.af, step * 28 * pace - 72 * point + 152 * itch, 57, 90); turn(limbs.fore, -14 * pace - 48 * point + 12 * itch, 57, 109); turn(limbs.ab, -step * 28 * pace, 57, 90);
  const mood = t > 4 && t < 5.5 ? "lost" : t >= 5.5 && t < 7.8 && !bricks.every(b => b.tapped) ? "sad" : "happy"; if (ravi.dataset.mood !== mood) ravi.dataset.mood = mood;
  // the dog trots behind him
  const paw = Math.sin(D * .9) * 26 * trot; put(dog, "transform", `translate3d(${((hx + pan - 10 + D - X) * em).toFixed(1)}px,${(-Math.abs(Math.cos(D * .9)) * .5 * trot * em).toFixed(1)}px,0)`);
  turn(paws[0], paw * .5, 42, 36); turn(paws[1], -paw * .5, 46, 36);
  put($("sugar"), "transform", `scale(${mix(1, .12, part(t, 2, 2.75)).toFixed(3)})`);
  // the words: they fall, they turn over, they become the bridge
  bricks.forEach((b, i) => {
    const fall = part(t, 5.2 + i * .17, 5.5 + i * .17), fly = ease(part(t, 8.6 + i * .13, 9 + i * .13));
    const x = mix(182, 196 + i * 13, fly), y = mix(mix(85, i * 4.6, bounce(fall)), -4.6, fly) + Math.sin(fly * Math.PI) * 12, lean = mix((i % 2 ? 1 : -1) * mix(14, 1.2, fall), 0, fly);
    put(b, "transform", `translate3d(${(x * em).toFixed(1)}px,${(-y * em).toFixed(1)}px,0) rotate(${lean.toFixed(2)}deg)`); put(b, "visibility", fall ? "visible" : "hidden");
    b.classList.toggle("flip", b.tapped || t > 7.5 + i * .09);
  });
  stage.classList.toggle("hint", t > 6.5 && t < 8);
  // words on screen
  const reveal = (els, when, frame) => els.forEach((e, i) => { const k = ease(part(t, when[i][0], when[i][0] + .13)) * (1 - part(t, when[i][1] - .1, when[i][1])); put(e, "opacity", k.toFixed(3)); put(e, "visibility", k ? "visible" : "hidden"); put(e, "transform", frame(k)); });
  reveal(says, SAY, k => `scale(${mix(.6, 1, k).toFixed(3)})`); reveal(notes, NOTE, k => `translate(-50%,${mix(-2, 0, k).toFixed(2)}rem)`);
}
function follow(now) {
  const want = moment(), gap = want - at, dt = Math.min(50, now - lastTick || 16); lastTick = now;
  at = still || Math.abs(gap) < .0008 ? want : at + gap * (1 - Math.exp(-dt / 120));
  paint();
  if (at === want) ticking = false; else requestAnimationFrame(follow);
}
function wake() { if (!ticking && moment() !== at) { ticking = true; lastTick = performance.now(); requestAnimationFrame(follow); } }
bricks.forEach(b => b.onclick = () => { b.tapped = true; paint(); });
measure(); at = moment(); paint();
addEventListener("scroll", wake, { passive: true });
new ResizeObserver(() => { measure(); paint(); wake(); }).observe(document.body); new ResizeObserver(() => { measure(); paint(); }).observe(stage);
document.fonts.ready.then(() => { measure(); paint(); });

// Ravi also waits at the bridge that is still being built
const visitor = document.createElement("div"); visitor.className = "visitor"; visitor.append(ravi.cloneNode(true)); visitor.firstChild.dataset.mood = "happy"; visitor.querySelectorAll("[transform]").forEach(e => e.removeAttribute("transform"));
document.querySelector(".span").before(visitor);

/* ---------- circuit: heat goes up, electrons slow down, the needle climbs ---------- */
const wire = $("wire"), len = wire.getTotalLength(), DOTS = 16, path = Array.from({ length: 401 }, (_, i) => wire.getPointAtLength(len * i / 400));
const dots = Array.from({ length: DOTS }, () => { const c = document.createElementNS("http://www.w3.org/2000/svg", "circle"); c.setAttribute("r", 5); $("dots").append(c); return c; });
let shift = 0, before = 0, watching = false;
function heatUp(heat, now) {
  dots.forEach((c, i) => { const p = path[Math.floor(((i / DOTS + shift) % 1) * 400)]; c.setAttribute("cx", p.x); c.setAttribute("cy", p.y); });
  $("coil").style.stroke = `color-mix(in oklab, #1b3fb5, #d8481c ${Math.round(heat * 100)}%)`;
  $("coil").setAttribute("transform", `translate(${Math.sin(now / 23) * 2.2 * heat} ${Math.cos(now / 17) * 2.2 * heat})`);
  $("flame").setAttribute("transform", `translate(240 178) scale(${.35 + heat * .75 + Math.sin(now / 90) * .03} ${.35 + heat * .75 + Math.sin(now / 70) * .05}) translate(-240 -178)`);
  $("needle").setAttribute("transform", `rotate(${-62 + heat * 124} 240 300)`);
}
function run(now) {
  if (!watching) return;
  const heat = (1 - Math.cos(now / 1600)) / 2, dt = Math.min(50, now - before); before = now;
  shift = (shift + dt * .00016 / (1 + 2.2 * heat)) % 1;
  heatUp(heat, now); requestAnimationFrame(run);
}
heatUp(.7, 0);
if (!still) new IntersectionObserver(([e]) => { const was = watching; watching = e.isIntersecting; if (watching && !was) requestAnimationFrame(run); }).observe($("circuit"));

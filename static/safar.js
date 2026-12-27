"use strict";
/* Everything here comes from this browser's own storage. The reader (app.js) writes it; nothing is sent anywhere. */
const $ = id => document.getElementById(id);
const get = (k, d) => { try { return JSON.parse(localStorage.getItem("dheere:" + k)) ?? d; } catch { return d; } };
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
const STOPS = ["हिंदी", "आधी हिंदी, आधी English", "आसान English, ऊपर मतलब", "आसान English", "Exam वाली English"];
const trips = Object.entries(get("safar", {})).map(([id, t]) => ({ id, ...t })).filter(t => t.t && t.at >= 0).sort((a, b) => a.first - b.first);
const lines = Object.keys(localStorage).filter(k => k.startsWith("dheere:alone:")).reduce((n, k) => n + get(k.slice(7), []).length, 0);
const words = Object.values(get("words", {})), won = Object.values(get("won", {}));
const from = trips.length ? trips[0].from : -1, last = [...trips].sort((a, b) => b.last - a.last)[0], at = last ? last.at : -1;

$("say").textContent = !trips.length
  ? "अभी सफ़र शुरू नहीं हुआ। कोई भी lesson खोलो और जिस level पर आसान लगे, वहाँ से पढ़ो। तुम कहाँ से चले और कहाँ पहुँचे, यह यहाँ दिखेगा।"
  : at === 4 && from < 4 ? `तुमने ${STOPS[from]} से शुरू किया था। अब तुम Exam वाली English पढ़ रहे हो। यही Dheere का मक़सद है: एक दिन तुम्हें इसकी ज़रूरत न रहे।`
  : at > from ? `तुमने ${STOPS[from]} से शुरू किया था। अब ${STOPS[at]} तक आ गए हो।`
  : at === 4 ? "तुम Exam वाली English में पढ़ रहे हो। अब कोई नया chapter भी सीधे इसी में खोलकर देखो।"
  : at < from ? `इस बार तुम ${STOPS[at]} पर पढ़ रहे हो। नया chapter मुश्किल हो, तो पीछे से शुरू करना ठीक है।`
  : `अभी तुम ${STOPS[at]} पर हो। जब यह आसान लगने लगे, तो ruler को एक step आगे ले जाओ।`;
$("start").hidden = trips.length > 0;

/* the road, wide on a laptop and a list of stops on a phone */
const X = [70, 270, 470, 670, 870], Y = [150, 105, 150, 105, 150];
const d = X.reduce((s, x, i) => s + (i ? ` C${x - 100} ${Y[i - 1]} ${x - 100} ${Y[i]} ${x} ${Y[i]}` : `M${x} ${Y[0]}`), "");
const label = ["हिंदी", "आधी-आधी", "आसान + मतलब", "आसान English", "Exam English"];
$("road").innerHTML = `<svg class="road" viewBox="0 0 940 230" role="img" aria-label="${at < 0 ? "पाँच पड़ाव, हिंदी से Exam वाली English तक" : `शुरू: ${STOPS[from]}। अब: ${STOPS[at]}।`}"><path class="base" d="${d}"/>${at > 0 ? `<path class="walked" d="${d.split(" C").slice(0, at + 1).join(" C")}"/>` : ""}<path class="lane" d="${d}"/>${
  X.map((x, i) => `<g class="${i <= at ? "on" : ""}"><circle cx="${x}" cy="${Y[i]}" r="13"/><text x="${x}" y="${Y[i] + 48}">${label[i]}</text>${i === from && from !== at ? `<text class="small" x="${x}" y="${Y[i] - 32}">यहाँ से चले</text>` : ""}${
    i === at ? `<g class="flag"><path d="M${x} ${Y[i] - 12}V${Y[i] - 62}l34 11-34 12"/><text x="${x}" y="${Y[i] - 74}">तुम यहाँ हो</text></g>` : ""}</g>`).join("")}</svg>`;
const stops = el("ol", "stops");
STOPS.forEach((s, i) => { const li = el("li", i <= at ? "on" : "", s); if (i === at) li.append(el("em", "", "तुम यहाँ हो")); else if (i === from) li.append(el("em", "from", "यहाँ से चले")); stops.append(li); });
$("road").append(stops);

if (trips.length || lines || words.length || won.length) {
  $("tally").hidden = false;
  for (const [n, t] of [[lines, "lines Exam वाली English में, बिना मदद के पढ़ीं"], [won.length, "words पक्के याद हो गए"], [trips.length, trips.length === 1 ? "chapter या पन्ना खोला" : "chapters या पन्ने खोले"]].filter(x => x[0])) {
    const p = el("p"); p.append(el("b", "", n), t); $("tally").append(p);
  }
}
if (trips.length) {
  $("chaptersBox").hidden = false;
  [...trips].sort((a, b) => b.last - a.last).slice(0, 30).forEach(t => {
    const li = el("li"), name = el("div"), a = el("a", "", t.t), how = el("div"), bar = el("div", "track"); a.href = t.u; name.append(a); if (t.b) name.append(el("small", "", t.b));
    STOPS.forEach((_, i) => bar.append(el("i", i === t.at ? "here" : i >= t.from && i < t.at ? "past" : "")));
    how.append(bar, el("small", "", t.at === t.from ? STOPS[t.at] : `${STOPS[t.from]} से ${STOPS[t.at]} तक`)); li.append(name, how); $("chapters").append(li);
  });
}
if (words.length || won.length) {
  $("wordsBox").hidden = false;
  const today = Math.floor((Date.now() - new Date().getTimezoneOffset() * 6e4) / 864e5), due = words.filter(w => w.due <= today).length;
  $("wordsSay").textContent = due ? `आज ${due} ${due === 1 ? "word दोहराना है" : "words दोहराने हैं"}। कोई भी chapter खोलो, सबसे ऊपर मिलेंगे।` : "मतलब पहले खुद सोचो, फिर word को दबाकर देखो।";
  for (const [title, list, cls] of [["अभी याद कर रहे हो", words, ""], ["पक्के याद हैं", won, " won"]]) {
    if (!list.length) continue;
    const box = el("div", "words"); $("words").append(el("h3", "", title), box);
    list.slice(-40).reverse().forEach(w => {
      const b = el("button", "word1" + cls, w.word), hi = el("span", "", " = " + w.hi); b.type = "button"; b.lang = "en"; hi.lang = "hi"; b.append(hi); b.setAttribute("aria-expanded", "false");
      b.onclick = () => b.setAttribute("aria-expanded", b.getAttribute("aria-expanded") !== "true"); box.append(b);
    });
  }
}

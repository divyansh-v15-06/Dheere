"use strict";
/* Dheere's own drawings. Every label has three wordings: Hindi, mixed, English. showDrawing() picks one for the level.
   Current is always orange, potential difference purple, resistance green and charge pink, here and in the text. */
const DRAWINGS = (() => {
  const INK = "#2a2f3a", I = "#c2410c", V = "#6d28d9", R = "#0f766e", Q = "#be185d";
  const say = (hi, mix, en) => `data-t="${[hi, mix, en].join("|")}"`;
  const T = (x, y, hi, mix, en, more = "") => `<text x="${x}" y="${y}" ${more} ${say(hi, mix, en)}></text>`;
  const N = (x, y, t, more = "") => `<text x="${x}" y="${y}" ${more}>${t}</text>`;
  const mid = 'text-anchor="middle"';
  const svg = (h, body, tint = "#eef5ff") => `<svg viewBox="0 0 400 ${h}" role="img"><rect class="bg" width="400" height="${h}" rx="14" fill="${tint}"/>${body}</svg>`;
  const wire = d => `<path class="wire" d="${d}"/>`;
  const flow = (d, more = "") => `<path class="flow" d="${d}" ${more}/>`;
  const cell = (x, y, flip) => `<g transform="translate(${x} ${y})${flip ? " scale(-1 1)" : ""}"><rect x="-26" y="-13" width="50" height="26" rx="4" fill="#3b4252"/><path d="M8-13h12a4 4 0 0 1 4 4V9a4 4 0 0 1-4 4H8z" fill="#f3c83b"/><rect x="24" y="-6" width="6" height="12" rx="2" fill="#9aa5b8"/></g>${N(x + (flip ? -16 : 16), y + 6, "+", `${mid} class="mark" fill="#3b2c05"`)}${N(x + (flip ? 16 : -16), y + 6, "−", `${mid} class="mark" fill="#fff"`)}`;
  const bulb = (x, y, s = 1) => `<g transform="translate(${x} ${y}) scale(${s})"><circle class="glow" r="42" fill="#ffd84d"/><path d="M-9 14c0-8-13-12-13-27a22 22 0 0 1 44 0c0 15-13 19-13 27z" class="glass"/><path d="M-6 13l-4-22 5 7 5-7 5 7 5-7-4 22" class="fil"/><path d="M-10 14h20v5h-20zM-8 20h16v5H-8z" fill="#8b95a8"/></g>`;
  const meter = (x, y, letter, color, id = "") => `<g transform="translate(${x} ${y})"><circle r="25" fill="#fff" stroke="${color}" stroke-width="4"/><path d="M-15-6A16 16 0 0 1 15-6" fill="none" stroke="#c5cede" stroke-width="3"/><path ${id && `id="${id}"`} class="needle" d="M0 4V-15" stroke="${color}"/><text y="19" ${mid} class="mark" fill="${color}">${letter}</text></g>`;
  const arrow = (x, y, a, color) => `<path d="M-9-8L7 0-9 8z" fill="${color}" transform="translate(${x} ${y}) rotate(${a})"/>`;
  const coil = (x, y) => `<path class="coil" d="M${x - 45} ${y}q5-20 10 0t10 0 10 0 10 0 10 0 10 0 10 0 10 0 10 0"/>`;
  const zig = (x, y, bg, w = 70) => `<rect x="${x - w / 2}" y="${y - 12}" width="${w}" height="24" fill="${bg}"/><path d="M${x - w / 2} ${y}${`l${w / 16}-11 ${w / 8} 22 ${w / 16}-11`.repeat(4)}" fill="none" stroke="${R}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>`;
  const btn = (k, hi, mix, en) => `<button type="button" data-k="${k}" aria-pressed="false" ${say(hi, mix, en)}></button>`;
  const sign = { // the symbols of Table 11.1
    cell: "M4 25h31M35 8v34M45 16v18M45 25h31", battery: "M4 25h18M22 8v34M31 16v18M31 25h6M43 25h6M49 8v34M58 16v18M58 25h18",
    open: "M4 25h22M54 25h22M30 12q-9 13 0 26M50 12q9 13 0 26", closed: "M4 25h22M54 25h22M30 12q-9 13 0 26M50 12q9 13 0 26",
    joint: "M4 25h72M40 5v40", cross: "M4 25h28a8 8 0 0 1 16 0h28M40 3v42", bulb: "M4 25h20M56 25h20M24 25a16 16 0 1 0 32 0 16 16 0 1 0-32 0M30 30q4-14 10-3 6-11 10 3",
    resistor: "M4 25h14l4-9 7 18 7-18 7 18 7-18 7 18 4-9h15", variable: "M4 25h14l4-9 7 18 7-18 7 18 7-18 7 18 4-9h15M22 44L58 6M58 6l-10 2M58 6l-3 10",
    ammeter: "M4 25h20M56 25h20M24 25a16 16 0 1 0 32 0 16 16 0 1 0-32 0", voltmeter: "M4 25h20M56 25h20M24 25a16 16 0 1 0 32 0 16 16 0 1 0-32 0",
  };
  const symbol = (k, hi, mix, en) => `<li><svg viewBox="0 0 80 50" aria-hidden="true"><path d="${sign[k]}"/>${k === "closed" || k === "joint" ? `<circle cx="40" cy="25" r="4.5" fill="${INK}"/>` : ""}${k === "ammeter" ? N(40, 31, "A", mid) : k === "voltmeter" ? N(40, 31, "V", mid) : ""}${k === "cell" || k === "battery" ? N(k === "cell" ? 27 : 14, 15, "+", mid) + N(k === "cell" ? 55 : 68, 15, "−", mid) : ""}</svg><span ${say(hi, mix, en)}></span></li>`;
  const press = (root, k) => root.querySelectorAll("button[data-k]").forEach(b => b.setAttribute("aria-pressed", b.dataset.k === String(k)));
  const EXAMPLE = `<p class="small" ${say("ये नंबर सिर्फ़ उदाहरण हैं। असली प्रयोग में अपनी reading लिखना।", "ये readings सिर्फ़ example हैं। अपने experiment में अपनी readings लिखना।", "These readings are only an example. Write your own in the real activity.")}></p>`;

  const loop = "M206 170H345V55H55V170H120"; // from the + end of the cells, all the way round to the − end
  window.KIT = { INK, say, T, N, mid, svg, wire, flow, cell, meter, arrow, btn, press }; // for the other drawings-*.js files
  return {
    torch: {
      title: ["टॉर्च के अंदर: रास्ता पूरा, तो रोशनी", "Torch के अंदर: circuit पूरा, तो bulb जलता है", "Inside a torch: a closed circuit lights the bulb"],
      html: svg(215, wire("M206 170H345V55H55V95M55 140V170H120") + flow(loop) + cell(140, 170) + cell(192, 170) + bulb(200, 48) +
        `<path class="lever" d="M55 140V95" stroke="${I}"/><circle cx="55" cy="140" r="6" fill="${INK}"/><circle cx="55" cy="95" r="6" fill="${INK}"/>` +
        T(82, 122, "स्विच (switch)", "switch", "switch") + T(166, 205, "सेल (cells)", "cells", "cells", mid) + T(250, 38, "बल्ब (bulb)", "bulb", "bulb")) +
        `<div class="ctl">${btn("on", "Switch दबाओ", "Switch on करो", "Turn the switch on")}</div><p class="tellit"></p>`,
      start(root, relabel) {
        let on = false; const b = root.querySelector("button"), p = root.querySelector(".tellit");
        const draw = () => {
          root.classList.toggle("off", !on); b.setAttribute("aria-pressed", on);
          b.dataset.t = on ? "Switch बंद करो|Switch off करो|Turn the switch off" : "Switch दबाओ|Switch on करो|Turn the switch on";
          p.dataset.t = on ? "रास्ता पूरा हो गया। Current बह रहा है और bulb जल रहा है।|Circuit closed है। Current flow कर रहा है और bulb glow कर रहा है।|The circuit is closed. Current flows and the bulb glows."
            : "रास्ता टूटा हुआ है। Current नहीं बहता, इसलिए bulb बुझा है।|Circuit broken है। Current flow नहीं करता, इसलिए bulb glow नहीं करता।|The circuit is broken. No current flows, so the bulb does not glow.";
          relabel();
        };
        b.onclick = () => { on = !on; draw(); }; draw();
      },
    },
    river: {
      title: ["नदी में पानी बहता है, तार में charge", "River में water का flow, wire में charge का flow", "Water flows in a river. Charge flows in a wire."],
      html: svg(250, `<path d="M0 14H386a14 14 0 0 1 14 14V120H0z" fill="#bfe3b4"/><path d="M0 40Q100 20 200 42T400 38V104Q300 120 200 100T0 106z" fill="#5fb4e8"/><path class="wave" d="M0 60Q100 42 200 62T400 58M0 84Q100 70 200 84T400 80"/><g class="boat"><path d="M60 66h46l-9 15H69z" fill="#a4582a"/><path d="M82 64V36l20 24z" fill="#fff" stroke="${INK}" stroke-width="2"/></g>` +
        T(385, 30, "पानी का बहना", "Water का flow", "Water current", 'text-anchor="end"') +
        `<rect x="0" y="162" width="400" height="44" fill="#e2a06b"/><path d="M0 170h400" stroke="#f3c7a1" stroke-width="6"/>` + [40, 105, 170, 235, 300, 365, -25].map(x => `<g class="drift"><circle cx="${x}" cy="186" r="12" fill="${Q}"/>${N(x, 192, "Q", `${mid} class="mark" fill="#fff"`)}</g>`).join("") +
        T(200, 150, "तार में charge (Q) का बहना = electric current", "Wire में charge (Q) का flow = electric current", "Flow of charge (Q) in a wire = electric current", mid) + T(200, 234, "धातु का तार (metallic wire)", "metallic wire", "metal wire", mid)),
    },
    cross: {
      title: ["Current नापना: एक जगह खड़े होकर charge गिनो", "Current = एक cross-section से हर second कितना charge", "Current: how much charge crosses one place each second"],
      html: svg(236, `<rect x="20" y="72" width="360" height="76" fill="#f0bd92"/><ellipse cx="380" cy="110" rx="13" ry="38" fill="#e2a06b"/><ellipse cx="20" cy="110" rx="13" ry="38" fill="#f0bd92"/>` +
        [[70, 95], [135, 128], [200, 92], [265, 126], [330, 98]].map(([x, y]) => `<g class="drift back"><circle cx="${x}" cy="${y}" r="12" fill="#2563a8"/><path d="M${x - 5} ${y}h10" stroke="#fff" stroke-width="3"/></g>`).join("") +
        `<ellipse cx="200" cy="110" rx="13" ry="38" fill="${Q}33" stroke="${Q}" stroke-width="3" stroke-dasharray="6 5"/><path d="M90 44H300" stroke="${I}" stroke-width="4"/>` + arrow(304, 44, 0, I) + T(200, 32, "Current (I) की दिशा", "Current (I) की direction", "Direction of current (I)", `${mid} fill="${I}"`) +
        `<path d="M310 172H120" stroke="#2563a8" stroke-width="4"/>` + arrow(114, 172, 180, "#2563a8") + T(212, 194, "Electrons उल्टी तरफ़ चलते हैं", "Electrons opposite direction में", "Electrons move the opposite way", `${mid} fill="#1f5590"`) +
        T(200, 222, "बीच वाला गोला: कटा हुआ हिस्सा (cross-section)", "बीच में: cross-section", "The dotted ring is the cross-section", `${mid} class="small"`)),
    },
    circuit: {
      title: ["चित्र 11.1: एक पूरा circuit", "Fig. 11.1: एक complete circuit", "Fig. 11.1: a complete electric circuit"],
      html: svg(262, wire("M214 215H345V62H55V215H158") + flow("M214 215H345V62H55V215H158") + cell(184, 215) + bulb(200, 56) + meter(55, 135, "A", I) +
        `<g transform="translate(300 215)"><rect x="-22" y="-14" width="44" height="28" rx="5" fill="#b98146"/><path d="M0-32v26" stroke="${INK}" stroke-width="7"/><circle cy="-34" r="8" fill="none" stroke="${INK}" stroke-width="4"/></g>` +
        arrow(345, 140, -90, I) + arrow(120, 62, 180, I) + arrow(100, 215, 0, I) + T(184, 250, "सेल (cell)", "cell", "cell", mid) + T(300, 250, "चाबी (plug key)", "plug key", "plug key", mid) + T(200, 108, "बल्ब (bulb)", "bulb", "bulb", mid) + T(90, 132, "Ammeter:", "Ammeter:", "Ammeter:") + T(90, 151, "current नापता है", "current measure करता है", "measures current") + T(330, 134, "I", "I", "I", `text-anchor="end" fill="${I}"`)) +
        `<p class="tellit" ${say("Current, + सिरे से निकलता है, घूमकर − सिरे पर लौट आता है।", "Current, + terminal से − terminal तक flow करता है।", "Current goes from the + terminal, round the circuit, to the − terminal.")}></p>`,
    },
    tank: {
      title: ["पानी कब बहता है? जब दबाव अलग हो", "Water कब flow करता है? जब pressure difference हो", "When does water flow? When the pressure is different."],
      html: svg(300, `<rect x="70" y="46" width="260" height="26" rx="13" fill="#5fb4e8" stroke="${INK}" stroke-width="3"/>` + T(200, 30, "सीधी नली: दोनों तरफ़ बराबर दबाव", "Horizontal tube: दोनों ends पर same pressure", "Flat tube: the same pressure at both ends", mid) + T(200, 98, "पानी रुका हुआ है", "Water flow नहीं करता", "Water does not flow", `${mid} fill="#a3271f"`) +
        `<path d="M20 116H380" stroke="#b9c5d8" stroke-width="2" stroke-dasharray="4 7"/><path d="M40 140v78h26v-14h250v-24H124v-40z" fill="#5fb4e8"/><path d="M40 130v88h26v44M66 204h250M124 130v50h192M98 218v44" fill="none" stroke="${INK}" stroke-width="3"/><path d="M52 262h60" stroke="${INK}" stroke-width="5"/>` + flow("M82 140V192H330", 'style="--dot:#fff"') + `<path class="fall" d="M318 192q34 2 36 70"/>` +
        T(222, 146, "टंकी ऊँची है, दबाव ज़्यादा", "Tank higher level पर, more pressure", "Higher tank, more pressure", mid) + T(215, 246, "पानी बहने लगा!", "Water flow करने लगा!", "Water flows!", `${mid} fill="#17633a"`)) +
        `<p class="tellit" ${say("तार में यही काम battery करती है। उसके बनाए \"दबाव के फ़र्क़\" का नाम है potential difference।".replaceAll('"', "&quot;"), "Wire में यही काम battery करती है। इस electric pressure difference को potential difference कहते हैं।", "In a wire, a battery does this job. The difference it makes is called potential difference.")}></p>`,
    },
    volt: {
      title: ["1 volt का मतलब", "1 volt का meaning", "What 1 volt means"],
      html: svg(178, `<path d="M40 110H360" stroke="#e2a06b" stroke-width="16" stroke-linecap="round"/><circle cx="70" cy="110" r="9" fill="${INK}"/><circle cx="330" cy="110" r="9" fill="${INK}"/>${N(70, 146, "A", mid)}${N(330, 146, "B", mid)}<g class="carry"><circle cx="104" cy="82" r="21" fill="${Q}"/>${N(104, 88, "1 C", `${mid} fill="#fff"`)}</g><path d="M136 56H292" stroke="${R}" stroke-width="5"/>` + arrow(298, 56, 0, R) + T(210, 40, "ले जाने में 1 joule work लगा", "Move करने में 1 joule work", "1 joule of work moves it", `${mid} fill="${R}"`) + T(200, 160, "तो A और B के बीच 1 volt है", "तो A और B के बीच 1 volt है", "So there is 1 volt between A and B", `${mid} fill="${V}"`), "#f4f0ff"),
    },
    symbols: {
      title: ["Table 11.1: circuit के निशान", "Table 11.1: circuit के symbols", "Table 11.1: symbols used in circuit diagrams"],
      html: `<ul class="signs">${[["cell", "सेल (electric cell)", "electric cell", "an electric cell"], ["battery", "बैटरी: कई cells साथ", "battery, यानी cells का combination", "a battery, or a set of cells"], ["open", "खुली चाबी: current बंद", "plug key या switch (open)", "plug key or switch (open)"], ["closed", "लगी हुई चाबी: current चालू", "plug key या switch (closed)", "plug key or switch (closed)"], ["joint", "तार जुड़े हुए", "wire joint", "a wire joint"], ["cross", "तार ऊपर से गुज़रता, जुड़ा नहीं", "wires crossing, join नहीं", "wires crossing without joining"], ["bulb", "बल्ब (bulb)", "electric bulb", "electric bulb"], ["resistor", "Resistor: resistance R", "resistor, resistance R", "a resistor of resistance R"], ["variable", "Resistance जिसे बदल सकते हैं", "variable resistance या rheostat", "variable resistance or rheostat"], ["ammeter", "Ammeter: current नापता है", "ammeter", "ammeter"], ["voltmeter", "Voltmeter: potential difference नापता है", "voltmeter", "voltmeter"]].map(a => symbol(...a)).join("")}</ul>`,
    },
    ohm: {
      title: ["खुद करो: cells बढ़ाओ, देखो क्या होता है", "Try करो: cells add करो और readings देखो", "Try it: add cells and watch the readings"],
      html: `<div class="ctl">${[1, 2, 3, 4].map(n => btn(n, `${n} cell`, `${n} cell${n > 1 ? "s" : ""}`, `${n} cell${n > 1 ? "s" : ""}`)).join("")}</div>` +
        svg(258, wire("M310 44H350V160H55V44H100") + `<path class="wire" d="M100 44H310"/>` + flow("M310 44H350V160H55V44H100", 'id="run"') + [120, 176, 232, 288].map(x => `<g class="cellN">${cell(x, 44)}</g>`).join("") + meter(55, 104, "A", I, "nA") + wire("M150 160V222H250V160") + meter(200, 222, "V", V, "nV") + `<rect x="140" y="142" width="120" height="36" fill="#eef5ff"/>${coil(200, 164)}${wire("M140 160h16M244 160h16")}${N(136, 150, "X", mid)}${N(264, 150, "Y", mid)}` +
        T(200, 132, "Nichrome का तार", "Nichrome wire", "Nichrome wire", mid) + `<text id="rA" x="88" y="110" fill="${I}" class="read"></text><text id="rV" x="236" y="240" fill="${V}" class="read"></text>`) +
        `<svg viewBox="0 0 400 270" role="img" class="plot"><path d="M62 14V224H384" class="wire"/>${[1.5, 3, 4.5, 6].map(v => `<path class="gridline" d="M62 ${224 - v * 32}H384"/>${N(54, 230 - v * 32, v, 'text-anchor="end"')}`).join("")}${[.3, .6, .9, 1.2].map(a => `<path class="gridline" d="M${62 + a * 250} 224V20"/>${N(62 + a * 250, 243, a, mid)}`).join("")}${N(54, 240, "0", 'text-anchor="end"')}<path id="line" d="M62 224L380 20.5" stroke="${V}" stroke-width="4"/>${[1, 2, 3, 4].map(n => `<circle class="pt" cx="${62 + n * 75}" cy="${224 - n * 48}" r="8" fill="${V}" stroke="#fff" stroke-width="2"/>`).join("")}` +
        T(74, 24, "Potential difference V (volt)", "Potential difference V (volt)", "Potential difference V (volt)", `fill="${V}"`) + T(384, 264, "Current I (ampere)", "Current I (ampere)", "Current I (ampere)", `text-anchor="end" fill="${I}"`) + "</svg>" +
        `<p class="tellit" aria-live="polite"></p>${EXAMPLE}`,
      start(root, relabel) {
        const seen = new Set(), at = s => root.querySelector(s);
        const pick = n => {
          seen.add(n); press(root, n); const v = (1.5 * n).toFixed(1), i = (.3 * n).toFixed(1);
          root.querySelectorAll(".cellN").forEach((c, k) => c.style.opacity = k < n ? 1 : 0);
          root.querySelectorAll(".pt").forEach((c, k) => c.classList.toggle("on", seen.has(k + 1)));
          at("#line").classList.toggle("on", seen.size === 4);
          at("#nA").style.transform = at("#nV").style.transform = `rotate(${-60 + 28 * n}deg)`; at("#run").style.setProperty("--s", `${3.2 / n}s`);
          at("#rA").textContent = `${i} A`; at("#rV").textContent = `${v} V`;
          const sum = `V/I = ${v}/${i} = 5`;
          at(".tellit").dataset.t = seen.size < 4 ? `${sum}. अब बाकी cells भी लगाकर देखो।|${sum}. अब बाकी cells भी try करो।|${sum}. Now try the other cells too.`
            : `चारों बार V/I = 5 आया! सारे points एक सीधी रेखा पर हैं। यही Ohm's law है।|हर बार V/I = 5, यानी constant! Graph एक straight line है। यही Ohm's law है।|V/I is 5 every time! The graph is a straight line. This is Ohm's law.`;
          relabel();
        };
        root.querySelectorAll("button").forEach(b => b.onclick = () => pick(+b.dataset.k)); pick(1);
      },
    },
    vir: {
      title: ["तीन दोस्त: V, I और R", "तीन quantities: V, I और R", "Three quantities: V, I and R"],
      html: `<div class="vir"><div style="--c:${V}"><b>V</b><span ${say("Potential difference: धक्का", "Potential difference", "Potential difference")}></span><em>volt (V)</em></div><i>=</i><div style="--c:${I}"><b>I</b><span ${say("Current: बहाव", "Current", "Current")}></span><em>ampere (A)</em></div><i>×</i><div style="--c:${R}"><b>R</b><span ${say("Resistance: रुकावट", "Resistance", "Resistance")}></span><em>ohm (Ω)</em></div></div>`,
    },
    half: {
      title: ["रुकावट दोगुनी, तो current आधा", "Resistance double, तो current half", "Double the resistance, half the current"],
      html: `<div class="ctl">${btn(1, "Resistance: 3 Ω", "Resistance: 3 Ω", "Resistance: 3 Ω")}${btn(2, "दोगुना: 6 Ω", "Double: 6 Ω", "Double it: 6 Ω")}</div>` +
        svg(170, wire("M20 80H110M290 80H380") + flow("M20 80H110", 'id="f1"') + flow("M290 80H380", 'id="f2"') + `<path id="res" d="" fill="none" stroke="${R}" stroke-width="6" stroke-linejoin="round"/><text id="rR" x="200" y="40" ${mid} fill="${R}" class="read"></text><text id="rI" x="200" y="146" ${mid} fill="${I}" class="read"></text>`, "#ecfaf6") + `<p class="tellit" aria-live="polite"></p>${EXAMPLE}`,
      start(root, relabel) {
        const pick = n => {
          press(root, n); const at = s => root.querySelector(s), k = n * 5, w = 180 / k;
          at("#res").setAttribute("d", `M110 80${Array.from({ length: k }, () => `l${w / 4}-16 ${w / 2} 32 ${w / 4}-16`).join("")}`);
          for (const f of ["#f1", "#f2"]) at(f).style.setProperty("--s", `${n * 1.4}s`);
          at("#rR").textContent = `R = ${3 * n} Ω`; at("#rI").textContent = `I = 6 V / ${3 * n} Ω = ${2 / n} A`;
          at(".tellit").dataset.t = n === 1 ? "Battery 6 V की है। Current 2 A बह रहा है।|Battery 6 V की है और current 2 A है।|The battery gives 6 V. The current is 2 A."
            : "Battery वही है, रुकावट दोगुनी हुई। Current 2 A से घटकर 1 A रह गया।|Battery same है, resistance double है। Current 2 A से 1 A, यानी half हो गया।|The battery is the same but the resistance is double. The current fell from 2 A to 1 A."; relabel();
        };
        root.querySelectorAll("button").forEach(b => b.onclick = () => pick(+b.dataset.k)); pick(1);
      },
    },
    gap: {
      title: ["खाली जगह XY में क्या लगाओगे?", "Gap XY में क्या connect करोगे?", "What will you put in the gap XY?"],
      html: `<div class="ctl">${btn("wire", "Nichrome का तार", "Nichrome wire", "Nichrome wire")}${btn("torch", "Torch का bulb", "Torch bulb", "Torch bulb")}${btn("ten", "10 W का bulb", "10 W bulb", "10 W bulb")}</div>` +
        svg(236, wire("M296 190H350V70H252M148 70H55V190H84") + `<path class="wire" d="M84 190H296"/>` + flow("M296 190H350V70H55V190H84") + [110, 164, 218, 272].map(x => cell(x, 190)).join("") + meter(55, 130, "A", I) + `<circle cx="148" cy="70" r="6" fill="${INK}"/><circle cx="252" cy="70" r="6" fill="${INK}"/>${N(140, 54, "X", mid)}${N(260, 54, "Y", mid)}<g id="item"></g>` + T(90, 136, "Current कितना? खुद देखो", "Current कितना? Read करो", "How much current? Read it.") + T(191, 226, "1.5 V के चार cells", "1.5 V के four cells", "four cells of 1.5 V", mid)) +
        `<p class="tellit" ${say("तीनों बारी-बारी से लगाओ। सोचो: किसमें current सबसे कम होगा? असली जवाब तुम्हारा ammeter देगा।", "तीनों को one by one connect करो। Guess करो: किसमें current सबसे कम होगा? असली answer ammeter देगा।", "Connect them one by one. Guess which one lets the least current pass. Your ammeter will give the real answer.")}></p>`,
      start(root) {
        const items = { wire: wire("M148 70h8M244 70h8") + coil(200, 74), torch: wire("M148 70H252") + bulb(200, 58, .7), ten: wire("M148 70H252") + bulb(200, 50, 1.15) };
        const pick = k => { press(root, k); root.querySelector("#item").innerHTML = items[k]; };
        root.querySelectorAll("button").forEach(b => b.onclick = () => pick(b.dataset.k)); pick("wire");
      },
    },
    atoms: {
      title: ["तार के अंदर: भीड़ में से निकलते electrons", "Wire के अंदर: atoms के बीच electrons", "Inside a wire: electrons among atoms"],
      html: svg(216, `<rect x="14" y="44" width="372" height="124" rx="30" fill="#f6d2b3"/>` + [[70, 76], [150, 76], [230, 76], [310, 76], [110, 134], [190, 134], [270, 134], [350, 134], [30, 134]].map(([x, y], k) => `<g class="atom" style="animation-delay:-${k * .13}s"><circle cx="${x}" cy="${y}" r="19" fill="#e2873e" stroke="#a4582a" stroke-width="2.5"/>${N(x, y + 6, "+", `${mid} class="mark" fill="#fff"`)}</g>`).join("") +
        flow("M390 106L340 100 322 112 270 98 250 112 192 100 170 112 110 98 90 110 14 104", 'style="--dot:#2563a8;--s:2.4s"') + T(200, 30, "Atoms electrons को अपनी तरफ़ खींचते हैं", "Atoms का attraction electrons को रोकता है", "Atoms attract the electrons", mid) + T(200, 196, "यही रुकावट resistance है", "यही रुकावट resistance है", "This is resistance", `${mid} fill="${R}"`), "#fff6ec"),
    },
    wires: {
      title: ["चार तार, एक-एक करके लगाओ", "Four wires, one by one connect करो", "Four wires to connect, one by one"],
      html: svg(230, [["1", 46, 180, 6, R, "Nichrome, लंबाई l", "Nichrome, length l", "Nichrome, length l"], ["2", 96, 302, 6, R, "Nichrome, दोगुना लंबा: 2l", "Nichrome, double length: 2l", "Nichrome, twice as long: 2l"], ["3", 146, 180, 15, R, "Nichrome, मोटा, लंबाई l", "Nichrome, thicker, length l", "Nichrome, thicker, length l"], ["4", 196, 180, 6, "#c26a2e", "ताँबा (copper), लंबाई l", "Copper, length l", "Copper, length l"]].map(([n, y, x2, w, c, ...t]) => `<circle cx="26" cy="${y}" r="14" fill="${INK}"/>${N(26, y + 6, n, `${mid} class="mark" fill="#fff"`)}<path d="M58 ${y}H${x2}" stroke="${c}" stroke-width="${w}" stroke-linecap="round"/>` + T(n === "2" ? 58 : 200, n === "2" ? y - 14 : y + 6, ...t)).join("")),
    },
    length: {
      title: ["तार बदलो, current देखो", "Wire change करो, current देखो", "Change the wire and watch the current"],
      html: `<div class="ctl">${btn("l", "लंबाई l", "Length l", "Length l")}${btn("2l", "दोगुना लंबा", "Double length", "Twice as long")}${btn("thick", "मोटा तार", "Thicker wire", "Thicker wire")}</div>` +
        svg(200, wire("M200 162H350V56H50V162H148") + flow("M200 162H350V56H50V162H148", 'id="run"') + cell(174, 162) + meter(50, 110, "A", I, "nA") + `<rect x="80" y="36" width="240" height="40" fill="#eef5ff"/><path id="ww" stroke="${R}" stroke-linecap="round" fill="none"/>` + wire("M50 56H92M308 56H350") + `<text id="amt" x="200" y="112" ${mid} class="read" fill="${I}"></text>`) + `<p class="tellit" aria-live="polite"></p>`,
      start(root, relabel) {
        const at = s => root.querySelector(s), kinds = {
          l: ["M92 56H308", 6, 1.8, 0, "पहले जितना current|पहले जितना current|The current to start with", "इस तार का current याद रखो, अब बाकी तार लगाओ।|इस wire का current याद रखो, अब बाकी wires try करो।|Remember this current. Now try the other wires."],
          "2l": ["M92 56q12-26 24 0t24 0 24 0 24 0 24 0 24 0 24 0 24 0 24 0", 6, 3.6, -34, "Current: आधा|Current: half|Current: half", "रास्ता लंबा, रुकावट दोगुनी, इसलिए current आधा।|Length double, resistance double, इसलिए current half।|Twice the length means twice the resistance, so half the current."],
          thick: ["M92 56H308", 20, .9, 34, "Current: ज़्यादा|Current: more|Current: more", "रास्ता चौड़ा, रुकावट कम, इसलिए current ज़्यादा।|Wire thicker, resistance less, इसलिए current more।|A thicker wire has less resistance, so more current."] };
        const pick = k => { const [d, w, s, a, amt, why] = kinds[k]; press(root, k); at("#ww").setAttribute("d", d); at("#ww").setAttribute("stroke-width", w); at("#run").style.setProperty("--s", s + "s"); at("#nA").style.transform = `rotate(${a}deg)`; at("#amt").dataset.t = amt; at(".tellit").dataset.t = why; relabel(); };
        root.querySelectorAll("button").forEach(b => b.onclick = () => pick(b.dataset.k)); pick("l");
      },
    },
    resistivity: {
      title: ["Table 11.2: किसमें कितनी रुकावट? (20°C पर resistivity)", "Table 11.2: 20°C पर electrical resistivity", "Table 11.2: Electrical resistivity of some substances at 20°C"],
      html: `<div class="rho">${[["#dcf5e6", "Conductors: बिजली आसानी से जाती है", "Conductors", "Conductors", [["चाँदी (silver)", "Silver", "1.60 × 10⁻⁸"], ["ताँबा (copper)", "Copper", "1.62 × 10⁻⁸"], ["Aluminium", "Aluminium", "2.63 × 10⁻⁸"], ["Tungsten", "Tungsten", "5.20 × 10⁻⁸"], ["Nickel", "Nickel", "6.84 × 10⁻⁸"], ["लोहा (iron)", "Iron", "10.0 × 10⁻⁸"], ["Chromium", "Chromium", "12.9 × 10⁻⁸"], ["पारा (mercury)", "Mercury", "94.0 × 10⁻⁸"], ["Manganese", "Manganese", "1.84 × 10⁻⁶"]]],
        ["#fff1bd", "Alloys: धातुओं के मेल", "Alloys", "Alloys", [["Constantan", "Constantan", "49 × 10⁻⁶"], ["Manganin", "Manganin", "44 × 10⁻⁶"], ["Nichrome", "Nichrome", "100 × 10⁻⁶"]]],
        ["#ffe6ea", "Insulators: बिजली लगभग नहीं जाती", "Insulators", "Insulators", [["काँच (glass)", "Glass", "10¹⁰ – 10¹⁴"], ["सख़्त रबर", "Hard rubber", "10¹³ – 10¹⁶"], ["Ebonite", "Ebonite", "10¹⁵ – 10¹⁷"], ["हीरा (diamond)", "Diamond", "10¹² – 10¹³"], ["सूखा काग़ज़", "Paper (dry)", "10¹²"]]]]
        .map(([c, hi, mix, en, rows]) => `<table style="--c:${c}"><thead><tr><th ${say(hi, mix, en)}></th><th>Ω m</th></tr></thead><tbody>${rows.map(([h, e, v]) => `<tr><td ${say(h, e, e)}></td><td>${v}</td></tr>`).join("")}</tbody></table>`).join("")}</div>`,
    },
    bulbheater: {
      title: ["एक ही 220 V, पर current अलग", "Same 220 V, different current", "The same 220 V, but different currents"],
      html: svg(206, `<path d="M200 14V192" stroke="#b9c5d8" stroke-width="2" stroke-dasharray="4 7"/>` + wire("M20 150H180M220 150H380") + flow("M20 150H180", 'style="--s:4s"') + flow("M220 150H380", 'style="--s:.6s"') + bulb(100, 66) + `<rect x="232" y="30" width="136" height="76" rx="10" fill="#8b95a8"/><path d="M246 50q8-14 16 0t16 0 16 0 16 0 16 0 16 0M246 84q8-14 16 0t16 0 16 0 16 0 16 0 16 0" fill="none" stroke="#ff7a3d" stroke-width="6" stroke-linecap="round"/>` +
        N(100, 126, "1200 Ω", `${mid} fill="${R}"`) + N(300, 130, "100 Ω", `${mid} fill="${R}"`) + N(100, 184, "0.18 A", `${mid} class="read" fill="${I}"`) + N(300, 184, "2.2 A", `${mid} class="read" fill="${I}"`)) +
        `<p class="tellit" ${say("Heater की रुकावट कम है, इसलिए उसमें current ज़्यादा बहता है।", "Heater का resistance कम है, इसलिए उसका current ज़्यादा है।", "The heater has less resistance, so more current flows in it.")}></p>`,
    },
    cut: {
      title: ["आधा लंबा और दोगुना मोटा तार", "Half length, double area", "Half as long, twice the area"],
      html: svg(210, `<rect x="40" y="46" width="320" height="16" rx="6" fill="#e2a06b"/><rect x="120" y="126" width="160" height="32" rx="6" fill="#e2a06b"/>` + N(200, 34, "l , A", mid) + N(200, 90, "R₁ = 4 Ω", `${mid} class="read" fill="${R}"`) + N(200, 116, "l/2 , 2A", mid) + T(200, 190, "R₂ = ? सोचो, फिर आगे देखो", "R₂ = ? पहले guess करो", "R₂ = ? Guess first", `${mid} class="read" fill="${R}"`), "#ecfaf6"),
    },
    joins: {
      title: ["Series और parallel: फ़र्क़ देखो", "Series और parallel का difference", "Series and parallel: see the difference"],
      html: svg(330, T(200, 28, "Series: एक ही रास्ता, सब एक के पीछे एक", "Series: एक ही path, end to end", "Series: only one path, end to end", mid) + wire("M20 70H380") + flow("M20 70H380") + [90, 200, 310].map((x, k) => zig(x, 70, "#eef5ff") + N(x, 104, "R" + "₁₂₃"[k], `${mid} fill="${R}"`)).join("") + `<path d="M20 126H380" stroke="#b9c5d8" stroke-width="2" stroke-dasharray="4 7"/>` +
        T(200, 154, "Parallel: X से Y तक तीन रास्ते", "Parallel: X से Y तक three paths", "Parallel: three paths from X to Y", mid) + wire("M20 236H80M80 186V286M320 186V286M320 236H380M80 186H320M80 236H320M80 286H320") + flow("M20 236H80V186H320V236H380") + flow("M80 236H320") + flow("M80 236V286H320V236") + [186, 236, 286].map((y, k) => zig(200, y, "#eef5ff") + N(256, y - 9, "R" + "₁₂₃"[k], `${mid} fill="${R}"`)).join("") + N(68, 226, "X", mid) + N(334, 226, "Y", mid)),
    },
    series: {
      title: ["Ammeter को कहीं भी लगाओ", "Ammeter की position change करो", "Move the ammeter anywhere"],
      html: `<div class="ctl">${btn(0, "यहाँ: 1", "Position 1", "Place 1")}${btn(1, "यहाँ: 2", "Position 2", "Place 2")}${btn(2, "यहाँ: 3", "Position 3", "Place 3")}</div>` +
        svg(220, wire("M226 180H370V70H30V180H174") + flow("M226 180H370V70H30V180H174") + cell(200, 180) + N(200, 212, "6 V", mid) + [[80, "1 Ω"], [200, "2 Ω"], [320, "3 Ω"]].map(([x, v]) => zig(x, 70, "#eef5ff", 56) + N(x, 40, v, `${mid} fill="${R}"`)).join("") + `<g id="am">${meter(0, 0, "A", I)}</g><text id="ar" class="read" fill="${I}" ${mid}>1 A</text>`) + `<p class="tellit" aria-live="polite"></p>${EXAMPLE}`,
      start(root, relabel) {
        const seen = new Set(), at = s => root.querySelector(s), pos = [[30, 126], [140, 70], [260, 70]];
        const pick = k => { seen.add(k); press(root, k); at("#am").setAttribute("transform", `translate(${pos[k]})`); at("#ar").setAttribute("x", k ? pos[k][0] : 78); at("#ar").setAttribute("y", k ? 116 : 133);
          at(".tellit").dataset.t = seen.size < 3 ? "Ammeter 1 A दिखा रहा है। अब इसे दूसरी जगह लगाकर देखो।|Ammeter 1 A show कर रहा है। अब position change करो।|The ammeter shows 1 A. Now move it." : "तीनों जगह 1 A! Series में हर जगह current एक जैसा होता है।|Three positions, same 1 A! Series में current हर जगह same है।|1 A in all three places! In series, the current is the same everywhere."; relabel(); };
        root.querySelectorAll("button").forEach(b => b.onclick = () => pick(+b.dataset.k)); pick(0);
      },
    },
    seriesv: {
      title: ["V कैसे बँटता है?", "V कैसे divide होता है?", "How is V shared?"],
      html: svg(250, wire("M20 66H380") + flow("M20 66H380") + [[80, 1], [200, 2], [320, 3]].map(([x, v], k) => zig(x, 66, "#eef5ff", 60) + N(x, 38, `${v} Ω`, `${mid} fill="${R}"`) + wire(`M${x - 42} 66V126H${x - 24}M${x + 24} 126H${x + 42}V66`) + meter(x, 126, "V", V) + N(x, 172, "V" + "₁₂₃"[k] + ` = ${v} V`, `${mid} fill="${V}"`)).join("") + `<g>${[[20, 60, "1"], [80, 120, "2"], [200, 180, "3"]].map(([x, w, v], k) => `<rect x="${x + 0}" y="194" width="${w - 4}" height="34" rx="6" fill="${["#d9c8fb", "#b99af2", "#9669e6"][k]}"/>${N(x + w / 2 - 2, 217, v + " V", mid)}`).join("")}</g>`, "#f4f0ff") +
        `<p class="tellit" ${say("1 V + 2 V + 3 V = 6 V. तीनों को जोड़ो, तो battery का पूरा V मिल जाता है।", "1 V + 2 V + 3 V = 6 V. तीनों का sum, battery के total V के equal है।", "1 V + 2 V + 3 V = 6 V. Add them up and you get the whole V of the battery.")}></p>${EXAMPLE}`,
    },
    lamp: {
      title: ["सवाल का चित्र: bulb और conductor, series में", "Example का circuit: lamp और conductor series में", "The circuit: a lamp and a conductor in series"],
      html: svg(210, wire("M226 172H360V74H40V172H174") + flow("M226 172H360V74H40V172H174") + cell(200, 172) + N(200, 204, "6 V", mid) + bulb(130, 66) + zig(270, 74, "#eef5ff", 64) + N(130, 118, "20 Ω", `${mid} fill="${R}"`) + N(270, 118, "4 Ω", `${mid} fill="${R}"`) + T(270, 48, "चालक (conductor)", "conductor", "conductor", mid) + T(74, 26, "बल्ब (lamp)", "lamp", "lamp", `text-anchor="middle"`)),
    },
    parallel: {
      title: ["तीनों पर एक जैसा V, सबका अपना current", "Same V, अपना-अपना current", "The same V for all, but each has its own current"],
      html: svg(300, wire("M226 262H370V150H320M80 150H30V262H174M80 60V240M320 60V240M80 60H320M80 120H320M80 180H320") + `<path d="M80 184V244M320 184V244" stroke="#eef5ff" stroke-width="8"/>` + flow("M226 262H370V150H320V60H80V150H30V262H174") + flow("M320 120H80") + flow("M320 150V180H80V150") + [60, 120, 180].map((y, k) => zig(200, y, "#eef5ff") + N(200, y - 20, "R" + "₁₂₃"[k], `${mid} fill="${R}"`) + arrow(120, y, 180, I) + N(120, y - 12, "I" + "₁₂₃"[k], `${mid} fill="${I}"`)).join("") + arrow(30, 215, 90, I) + N(48, 220, "I", `fill="${I}"`) + cell(200, 262) + N(66, 140, "Y", mid) + N(336, 140, "X", mid) + T(200, 226, "X और Y के बीच सब पर V", "X और Y के across same V", "The same V between X and Y", `${mid} fill="${V}"`)),
    },
    roads: {
      title: ["ज़्यादा रास्ते, कम भीड़", "More paths, less resistance", "More roads, less crowding"],
      html: `<div class="ctl">${[1, 2, 3].map(n => btn(n, `${n} रास्ता`.replace(/^([23]) रास्ता/, "$1 रास्ते"), `${n} path${n > 1 ? "s" : ""}`, `${n} path${n > 1 ? "s" : ""}`)).join("")}</div>` +
        svg(190, [1, 2, 3].map(n => { const y = 95 + [0, -52, 52][n - 1]; return `<g class="road" id="road${n}"><path d="M40 95C80 95 80 ${y} 120 ${y}H280C320 ${y} 320 95 360 95" fill="none" stroke="#4b5568" stroke-width="30"/><path class="flow" d="M40 95C80 95 80 ${y} 120 ${y}H280C320 ${y} 320 95 360 95"/></g>`; }).join("") + `<circle cx="38" cy="95" r="20" fill="#f3c83b"/><circle cx="362" cy="95" r="20" fill="#f3c83b"/>${N(38, 101, "X", mid)}${N(362, 101, "Y", mid)}`, "#ecfaf6") + `<p class="tellit" aria-live="polite"></p>`,
      start(root, relabel) {
        const pick = n => { press(root, n); [1, 2, 3].forEach(k => root.querySelector("#road" + k).style.opacity = k <= n ? 1 : .12); root.querySelectorAll(".road .flow").forEach((f, k) => f.style.display = k < n ? "" : "none");
          root.querySelector(".tellit").dataset.t = ["एक ही रास्ता है, सारा current यहीं से जाता है। अब रास्ते बढ़ाओ।|एक ही path है, पूरा current यहीं से flow करता है। अब paths बढ़ाओ।|There is only one path for all the current. Now add more.", "दूसरा रास्ता खुला, तो कुल current बढ़ गया।|Second path खुला, total current increase हुआ।|A second path opens, so the total current goes up.", "I = I₁ + I₂ + I₃. रास्ते बढ़े, तो कुल रुकावट घट गई।|I = I₁ + I₂ + I₃. Paths बढ़े, तो total resistance decrease हुआ।|I = I₁ + I₂ + I₃. More paths mean less total resistance."][n - 1]; relabel(); };
        root.querySelectorAll("button").forEach(b => b.onclick = () => pick(+b.dataset.k)); pick(1);
      },
    },
    branches: {
      title: ["12 V, और तीन रास्ते", "12 V और three branches", "12 V across three branches"],
      html: svg(236, wire("M20 118H70M330 118H380M70 50V186M330 50V186M70 50H330M70 118H330M70 186H330") + [[50, 5, "2.4", .7], [118, 10, "1.2", 1.4], [186, 30, "0.4", 4.2]].map(([y, r, a, s], k) => flow(`M70 ${y}H330`, `style="--s:${s}s"`) + zig(170, y, "#eef5ff") + N(170, y - 18, `R${"₁₂₃"[k]} = ${r} Ω`, `${mid} fill="${R}"`) + `<text x="272" y="${y - 12}" ${mid} class="read hide" fill="${I}">${a} A</text>`).join("") + T(200, 222, "रुकावट जितनी कम, current उतना ज़्यादा", "Resistance जितना कम, current उतना ज़्यादा", "Less resistance, more current", mid)) + `<div class="ctl">${btn("show", "पहले सोचो, फिर current देखो", "Guess करो, फिर current देखो", "Guess first, then show the currents")}</div>`,
      start(root) { root.querySelector("button").onclick = e => { const on = root.classList.toggle("shown"); e.currentTarget.setAttribute("aria-pressed", on); }; },
    },
    mixed: {
      title: ["बड़े circuit को छोटा करो", "Circuit को step by step simple करो", "Make the circuit simpler, step by step"],
      html: `<div class="ctl">${btn(1, "पूरा circuit", "Full circuit", "Full circuit")}${btn(2, "थोड़ा छोटा", "Step 2", "Step 2")}${btn(3, "बस एक resistor", "Only one resistor", "One resistor")}</div>` + svg(210, `<g id="st"></g>`, "#ecfaf6") + `<p class="tellit" aria-live="polite"></p>`,
      start(root, relabel) {
        const r = (x, y, t) => zig(x, y, "#ecfaf6", 60) + N(x, y - 16, t, `${mid} fill="${R}"`), views = {
          1: wire("M16 110H50M150 110H215M335 110H384M50 70V150H150V70ZM215 50V170H335V50ZM215 110H335") + r(100, 70, "10 Ω") + r(100, 150, "40 Ω") + r(275, 50, "30 Ω") + r(275, 110, "20 Ω") + r(275, 170, "60 Ω"),
          2: wire("M16 110H384") + r(120, 110, "R' = 8 Ω") + r(280, 110, "R'' = 10 Ω"), 3: wire("M16 110H384") + r(200, 110, "R = 18 Ω") };
        const pick = n => { press(root, n); root.querySelector("#st").innerHTML = views[n]; root.querySelector(".tellit").dataset.t = ["बाएँ दो resistors parallel में हैं, दाएँ तीन। पहले इन्हें अलग-अलग मिलाओ।|Left में two resistors parallel हैं, right में three। पहले इन्हें combine करो।|Two resistors are in parallel on the left, and three on the right. Combine each group first.", "अब सिर्फ़ दो बचे, और वे series में हैं। बस जोड़ दो।|अब two resistors series में हैं। Add करो।|Now there are only two, in series. Just add them.", "8 + 10 = 18 Ω. पाँच resistors की जगह एक!|8 + 10 = 18 Ω. Five resistors की जगह one!|8 + 10 = 18 Ω. One resistor in place of five!"][n - 1]; relabel(); };
        root.querySelectorAll("button").forEach(b => b.onclick = () => pick(+b.dataset.k)); pick(1);
      },
    },
    fairy: {
      title: ["एक bulb फ़्यूज़ करके देखो", "एक bulb fuse करके देखो", "Break one bulb and see"],
      html: svg(270, T(200, 26, "Series में", "Series में", "In series", mid) + wire("M20 100H380") + `<g class="sline">${flow("M20 100H380")}</g>` + [75, 158, 242, 325].map((x, k) => `<g class="lb s${k}">${bulb(x, 88, .75)}</g>`).join("") + `<path d="M20 128H380" stroke="#b9c5d8" stroke-width="2" stroke-dasharray="4 7"/>` + T(200, 152, "Parallel में", "Parallel में", "In parallel", mid) + wire("M20 172H380M20 250H380") + flow("M20 172H380") + [75, 158, 242, 325].map((x, k) => wire(`M${x} 172V250`) + `<g class="lb p${k}">${bulb(x, 212, .75)}</g>`).join("")) + `<div class="ctl">${btn("x", "एक bulb फ़्यूज़ करो", "एक bulb fuse करो", "Break one bulb")}</div><p class="tellit" aria-live="polite"></p>`,
      start(root, relabel) {
        let dead = false; const b = root.querySelector("button");
        const draw = () => { b.setAttribute("aria-pressed", dead); root.classList.toggle("fused", dead); b.dataset.t = dead ? "नया bulb लगाओ|Bulb replace करो|Put in a new bulb" : "एक bulb फ़्यूज़ करो|एक bulb fuse करो|Break one bulb";
          root.querySelector(".tellit").dataset.t = dead ? "Series की सारी lights बुझ गईं! Parallel में बाकी सब जल रही हैं।|Series की सारी lights off! Parallel में बाकी bulbs glow कर रहे हैं।|All the series lights went off! In parallel, the others still glow." : "अभी दोनों में सब bulb जल रहे हैं।|अभी दोनों circuits में सब bulbs glow कर रहे हैं।|Every bulb glows in both circuits."; relabel(); };
        b.onclick = () => { dead = !dead; draw(); }; draw();
      },
    },
    energy: {
      title: ["Battery की energy कहाँ गई?", "Battery की energy कहाँ गई?", "Where did the energy go?"],
      html: svg(216, `<g transform="translate(20 0)">${cell(44, 104)}</g>` + T(64, 146, "Battery की energy", "Battery की energy", "Battery energy", mid) + `<path d="M108 92C170 92 176 56 226 56" fill="none" stroke="#3f9a63" stroke-width="16"/><path d="M108 112C170 112 176 160 226 160" fill="none" stroke="#ef6c3a" stroke-width="26"/><path d="M222 38l26 18-26 18z" fill="#3f9a63"/><path d="M222 134l30 26-30 26z" fill="#ef6c3a"/><g transform="translate(318 56)"><g class="spin">${[0, 120, 240].map(a => `<path d="M0 0C10-14 8-34 0-38-12-34-10-12 0 0" fill="#5b7bd0" transform="rotate(${a})"/>`).join("")}</g><circle r="6" fill="${INK}"/></g><path class="heat" d="M296 190q-10-14 0-28t0-28M320 190q-10-14 0-28t0-28M344 190q-10-14 0-28t0-28"/>` + T(204, 22, "काम: पंखा घूमा", "Useful work: fan घूमा", "Useful work: the fan turns", mid) + T(204, 208, "गर्मी (heat)", "Heat", "Heat", mid), "#fff6ec"),
    },
    joule: {
      title: ["Current बढ़ाओ, गर्मी देखो", "Current increase करो, heat देखो", "Raise the current and watch the heat"],
      html: `<div class="ctl">${[1, 2, 3].map(n => btn(n, `${n} A`, `${n} A`, `${n} A`)).join("")}</div>` + svg(220, `<path d="M40 180H360" class="wire"/>` + [2, 8, 18].map((h, k) => `<rect class="hb" x="${70 + k * 100}" y="${180 - h * 8}" width="60" height="${h * 8}" rx="4" fill="#ef6c3a"/><text class="ht read" x="${100 + k * 100}" y="${170 - h * 8}" ${mid} fill="#a83a12">${h} J</text>${N(100 + k * 100, 204, k + 1 + " A", `${mid} fill="${I}"`)}`).join(""), "#fff6ec") + `<p class="tellit" aria-live="polite"></p><p class="small" ${say("उदाहरण: R = 2 Ω, समय 1 second", "Example: R = 2 Ω, time 1 second", "Example: R = 2 Ω, time 1 second")}></p>`,
      start(root, relabel) {
        const pick = n => { press(root, n); for (const c of [".hb", ".ht"]) root.querySelectorAll(c).forEach((b, k) => b.classList.toggle("on", k < n)); const sum = `H = I²Rt = ${n} × ${n} × 2 × 1 = ${2 * n * n} J`;
          root.querySelector(".tellit").dataset.t = [`${sum}|${sum}|${sum}`, `${sum}. Current दोगुना, पर गर्मी चार गुना!|${sum}. Current double, heat four times!|${sum}. Twice the current gives four times the heat!`, `${sum}. Current तीन गुना, गर्मी नौ गुना!|${sum}. Current three times, heat nine times!|${sum}. Three times the current gives nine times the heat!`][n - 1]; relabel(); };
        root.querySelectorAll("button").forEach(b => b.onclick = () => pick(+b.dataset.k)); pick(1);
      },
    },
    filament: {
      title: ["Bulb के अंदर", "Bulb के अंदर क्या है", "Inside a bulb"],
      html: svg(250, `<circle class="glow" cx="140" cy="100" r="92" fill="#ffd84d"/><path d="M112 178c0-26-46-40-46-88a74 74 0 0 1 148 0c0 48-46 62-46 88z" class="glass"/><path d="M124 178l-14-74M156 178l14-74" stroke="${INK}" stroke-width="4" fill="none"/><path d="M110 104q6-22 12 0t12 0 12 0 12 0 12 0" class="fil" style="stroke-width:5"/><path d="M110 180h60v12h-60zM114 196h52v10h-52zM122 210h36v12h-36z" fill="#8b95a8"/><path d="M172 98H232M186 60L232 48M160 150H232" stroke="${INK}" stroke-width="2"/>` +
        T(238, 94, "Tungsten का filament,", "Tungsten filament,", "Tungsten filament:") + T(238, 113, "3380°C तक नहीं पिघलता", "melting point 3380°C", "melts at 3380°C") + T(238, 44, "Nitrogen और", "Nitrogen और", "Nitrogen and") + T(238, 63, "argon गैस", "argon gas", "argon gas") + T(238, 156, "सहारा (support)", "support", "support"), "#eaf1ff"),
    },
    fuse: {
      title: ["5 A का fuse: ज़्यादा सामान लगाओ", "5 A का fuse: load बढ़ाओ", "A 5 A fuse: switch on more things"],
      html: `<div class="ctl">${btn(1, "एक पंखा", "One fan", "A fan")}${btn(2, "साथ में iron", "+ iron", "+ an iron")}${btn(3, "और heater भी", "+ heater", "+ a heater")}</div>` + svg(170, wire("M20 90H120M280 90H380") + flow("M20 90H120") + flow("M280 90H380") + `<rect x="116" y="58" width="168" height="64" rx="14" fill="#fff" stroke="#8b95a8" stroke-width="4"/><rect x="104" y="66" width="22" height="48" rx="4" fill="#8b95a8"/><rect x="274" y="66" width="22" height="48" rx="4" fill="#8b95a8"/><path id="fw" d="M126 90H274" fill="none" stroke-width="5" stroke-linecap="round"/><text id="fa" x="200" y="40" ${mid} class="read" fill="${I}"></text>` + N(200, 150, "Fuse: 5 A", mid)) + `<p class="tellit" aria-live="polite"></p><p class="small" ${say("ये current सिर्फ़ उदाहरण हैं। Fuse पिघल जाए, तो उसकी जगह वैसा ही नया लगता है।", "ये currents सिर्फ़ example हैं। Melt हुए fuse को same rating के new fuse से replace करते हैं।", "These currents are only examples. A melted fuse is replaced by a new one of the same rating.")}></p>`,
      start(root, relabel) {
        const at = s => root.querySelector(s), pick = n => { press(root, n); const gone = n === 3; root.classList.toggle("cutoff", gone); at("#fw").setAttribute("d", gone ? "M126 90H176M224 90H274" : "M126 90H274"); at("#fw").setAttribute("stroke", ["#8b95a8", "#ef9a3a", "#d8361c"][n - 1]); at("#fa").textContent = ["0.5 A", "5 A", "15 A"][n - 1];
          at(".tellit").dataset.t = ["Current कम है। Fuse का तार ठंडा है।|Current low है। Fuse wire cool है।|The current is small. The fuse wire stays cool.", "Current हद के बराबर है। तार गर्म है, पर टिका हुआ है।|Current limit पर है। Wire warm है, पर safe है।|The current is at the limit. The wire is warm but holds.", "Current हद से बहुत ज़्यादा था! तार पिघला, circuit टूटा, और सामान बच गया।|Current limit से बहुत ज़्यादा था! Fuse wire melt हुआ, circuit break हुआ, appliances safe हैं।|The current was far too high! The wire melted, the circuit broke, and the appliances are safe."][n - 1]; relabel(); };
        root.querySelectorAll("button").forEach(b => b.onclick = () => pick(+b.dataset.k)); pick(1);
      },
    },
    pvi: {
      title: ["1 watt = 1 volt × 1 ampere", "1 watt = 1 volt × 1 ampere", "1 watt = 1 volt × 1 ampere"],
      html: `<div class="vir"><div style="--c:#a04a00"><b>P</b><span ${say("Power: energy कितनी तेज़ी से", "Power", "Power")}></span><em>watt (W)</em></div><i>=</i><div style="--c:${V}"><b>V</b><span ${say("Potential difference: धक्का", "Potential difference", "Potential difference")}></span><em>volt (V)</em></div><i>×</i><div style="--c:${I}"><b>I</b><span ${say("Current: बहाव", "Current", "Current")}></span><em>ampere (A)</em></div></div>`,
    },
    unit: {
      title: ["बिजली के बिल की 1 unit", "Electricity bill की 1 unit", "1 unit on the electricity bill"],
      html: `<div class="ctl">${btn(10, "10 W का LED bulb", "10 W LED bulb", "10 W LED bulb")}${btn(100, "100 W का bulb", "100 W bulb", "100 W bulb")}${btn(1000, "1000 W का heater", "1000 W heater", "1000 W heater")}</div><p class="huge" aria-live="polite"><b></b><span></span></p>`,
      start(root, relabel) {
        const pick = w => { press(root, w); const h = 1000 / w; root.querySelector(".huge b").textContent = `${w} W × ${h} h = 1000 W h`; root.querySelector(".huge span").dataset.t = `${h} घंटे चलाओ, तो 1 unit (1 kW h) ख़र्च होगी।|${h} hour${h > 1 ? "s" : ""} चलाओ, तो 1 unit (1 kW h) use होगी।|Run it for ${h} hour${h > 1 ? "s" : ""} to use 1 unit (1 kW h).`; relabel(); };
        root.querySelectorAll("button").forEach(b => b.onclick = () => pick(+b.dataset.k)); pick(1000);
      },
    },
  };
})();

function showDrawing(root, level) { root.querySelectorAll("[data-t]").forEach(e => { const t = e.dataset.t.split("|")[Math.min(level, 2)]; if (e.textContent !== t) { e.textContent = t; e.lang = /[\u0900-\u097F]/.test(t) ? "hi" : "en"; } }); }
function makeDrawing(name, level) {
  const d = DRAWINGS[name]; if (!d) return null;
  const f = document.createElement("figure"); f.className = "mine mine-" + name;
  f.innerHTML = `<figcaption data-t="${d.title.join("|")}"></figcaption>${d.html}`;
  f.querySelectorAll("svg[role=img]").forEach(s => s.setAttribute("aria-label", d.title[2]));
  f.level = level; f.show = lv => { f.level = lv; showDrawing(f, lv); };
  d.start?.(f, () => showDrawing(f, f.level)); f.show(level);
  return f;
}
window.DRAWINGS_READY = true;

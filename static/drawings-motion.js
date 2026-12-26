"use strict";
/* Dheere's own drawings for force and motion. Forces are orange arrows, friction is green, velocity is blue. */
Object.assign(DRAWINGS, (({ INK, T, mid, svg, btn, press }) => {
  const F = "#c2410c", R = "#0f766e", W = "#6d28d9", V = "#1a3fb8";
  const push = (x, y, dx, dy, color, more = "") => { const a = Math.atan2(dy, dx) * 180 / Math.PI; return `<g ${more}><path d="M${x} ${y}l${dx} ${dy}" stroke="${color}" stroke-width="7" stroke-linecap="round"/><path d="M-4-12L16 0-4 12z" fill="${color}" transform="translate(${x + dx} ${y + dy}) rotate(${a})"/></g>`; };
  const ground = (y, color = "#8fbf6a") => `<path d="M0 ${y}H400V400H0z" fill="${color}"/><path d="M0 ${y}H400" stroke="${INK}" stroke-width="3"/>`;
  const wheel = (x, y, r = 13) => `<circle cx="${x}" cy="${y}" r="${r}" fill="#3b4252"/><circle cx="${x}" cy="${y}" r="${r * .4}" fill="#cfd6e2"/>`;
  const tell = `<p class="tellit" aria-live="polite"></p>`;
  const pick = (title, body, choices, told, first = 0) => ({ // one button for each state; the drawing gets the class "s0", "s1" ...
    title, html: body + `<div class="ctl">${choices.map((c, k) => btn(k, ...c)).join("")}</div>` + tell,
    start(root, relabel) {
      const draw = n => { choices.forEach((_, k) => root.classList.toggle(`s${k}`, k === n)); press(root, n); root.querySelector(".tellit").dataset.t = told[n].join("|"); relabel(); };
      root.querySelectorAll("button[data-k]").forEach(b => b.onclick = () => draw(+b.dataset.k)); draw(first);
    },
  });
  const only = (n, body) => `<g class="only on${n}">${body}</g>`;
  const person = `<g stroke="${INK}" stroke-width="7" stroke-linecap="round" fill="none"><path d="M0 0L-7-34M0 0M12 0L4-34"/><g class="lean"><path d="M-2-34V-72" stroke="#3b6fd4" stroke-width="17"/><path d="M-2-66L16-48"/><circle cx="-2" cy="-94" r="13" fill="#c98d5e" stroke-width="3"/><path d="M-14-98q12-18 24 0" stroke-width="6"/></g></g>`;

  return {
    football: pick(["रुकी गेंद, और बाहर से लगा force", "Rest पर ball, और external force", "A ball at rest, and an external force"],
      svg(190, ground(150) + `<g class="slide" style="--s1:190px;--s2:190px"><g><circle cx="110" cy="124" r="25" fill="#fff" stroke="${INK}" stroke-width="3"/><path d="M110 113l10 8-4 12h-12l-4-12z" fill="${INK}"/><path d="M110 113V100M120 121l13-4M116 133l8 11M104 133l-8 11M100 121l-13-4" stroke="${INK}" stroke-width="3"/></g></g>` +
        only(1, push(30, 124, 34, 0, F) + T(18, 98, "Kick का force", "Kick का force", "Force of the kick", `fill="${F}"`)) + only(2, push(382, 124, -34, 0, F) + T(384, 82, "रोकने वाला force", "रोकने वाला force", "Stopping force", `text-anchor="end" fill="${F}"`)) + only(0, T(110, 84, "रुकी हुई", "Rest पर", "At rest", mid))),
      [["रुकी गेंद", "Rest", "At rest"], ["Kick मारो", "Kick करो", "Kick it"], ["रोको", "Stop करो", "Stop it"]],
      [["किसी ने धक्का नहीं दिया, इसलिए गेंद वहीं पड़ी है।", "Net external force zero है, इसलिए ball rest पर है।", "No one pushes the ball, so it stays at rest."], ["बाहर से force लगा, तो गेंद चल पड़ी।", "External force लगा, तो ball move करने लगी।", "An external force makes the ball move."], ["रोकने के लिए भी force चाहिए, motion की उल्टी दिशा में।", "Stop करने के लिए भी external force चाहिए, motion की opposite direction में।", "Stopping it also needs a force, opposite to its motion."]]),

    toycar: pick(["खिलौना कार क्यों रुकती है?", "Toy car rest पर क्यों आती है?", "Why does the toy car stop?"],
      svg(200, ground(150, "#e3cfae") + `<g class="slide" style="--s0:0px;--s1:-34px;--s2:44px"><path d="M130 134v-24h26l14-22h44l16 22h20v24z" fill="#e2574c" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/><path d="M176 94h16v16h-26zM198 94h14l10 16h-24z" fill="#dff1ff"/>${wheel(156, 136)}${wheel(224, 136)}` +
        only(0, `<path d="M250 122L318 92" stroke="${INK}" stroke-width="3"/>` + push(262, 70, 58, 0, F) + T(256, 50, "डोरी का खिंचाव", "String का pull", "Pull of the string", `fill="${F}"`)) + `<g class="only on0 on1">${push(122, 162, -44, 0, R)}</g></g>` +
        `<g class="only on0 on1">${T(20, 190, "Friction (घर्षण)", "Friction", "Friction", `fill="${R}"`)}</g>` + only(2, T(200, 186, "Friction नहीं है", "No friction", "No friction", mid))),
      [["खींचते रहो", "Pull करो", "Keep pulling"], ["डोरी छोड़ो", "Release करो", "Let go"], ["Friction हटाओ", "Friction हटाओ", "Remove friction"]],
      [["खिंचाव और friction बराबर हैं। Net force zero, इसलिए कार एक जैसी चाल से चलती है।", "Pull और friction equal हैं। Net force zero है, इसलिए uniform motion।", "The pull equals the friction. The net force is zero, so the motion is uniform."], ["अब सिर्फ़ friction बचा। वही कार को रोक देता है।", "अब सिर्फ़ friction है। वही car को stop करता है।", "Now only friction acts, and it stops the car."], ["रोकने वाला कोई नहीं! कार बिना खींचे चलती रहेगी।", "कोई opposing force नहीं! Car बिना pull के uniform motion में रहेगी।", "Nothing opposes the car. It keeps moving without any pull."]]),

    galileo: pick(["Galileo की दो ढलानें (friction के बिना)", "Galileo के two inclined planes (बिना friction)", "Galileo's two inclined planes (no friction)"],
      svg(210, `<path d="M20 60H380" stroke="${W}" stroke-width="2" stroke-dasharray="7 7"/>` + T(30, 46, "शुरू की ऊँचाई", "Initial height", "Initial height", `fill="${W}"`) + `<path d="M20 74L110 170" stroke="${INK}" stroke-width="5" stroke-linecap="round"/>` +
        [["M110 170L200 74", 0], ["M110 170L330 74", 1], ["M110 170H396", 2]].map(([d, k]) => only(k, `<path d="${d}" stroke="${INK}" stroke-width="5" stroke-linecap="round"/>`)).join("") +
        only(0, `<circle cx="190" cy="65" r="12" fill="#e2574c" stroke="${INK}" stroke-width="3"/>`) + only(1, `<circle cx="318" cy="64" r="12" fill="#e2574c" stroke="${INK}" stroke-width="3"/>`) + only(2, `<circle cx="300" cy="155" r="12" fill="#e2574c" stroke="${INK}" stroke-width="3"/>${push(322, 155, 46, 0, V)}` + T(345, 134, "velocity", "velocity", "velocity", `${mid} fill="${V}"`)) +
        `<circle cx="36" cy="72" r="12" fill="#e2574c" opacity=".35"/>` + T(200, 200, "गेंद बाईं ढलान से छूटी", "Ball left plane से release हुई", "The ball is released on the left", mid)),
      [["खड़ी ढलान", "Steep slope", "Steep slope"], ["कम ढलान", "Small slope", "Small slope"], ["समतल", "Horizontal", "Horizontal"]],
      [["गेंद उतनी ही ऊँचाई तक चढ़ी, जहाँ से छूटी थी।", "Ball same height तक पहुँची।", "The ball climbs to the same height."], ["ऊँचाई वही, पर इस बार ज़्यादा दूर जाना पड़ा।", "Height same है, पर distance longer है।", "The height is the same, but the distance is longer."], ["वह ऊँचाई कभी मिलेगी ही नहीं, इसलिए गेंद चलती ही जाएगी!", "वह height कभी नहीं मिलती, इसलिए ball constant velocity से चलती रहती है!", "It never reaches that height, so it moves on forever!"]]),

    book: {
      title: ["रुकी किताब पर दो बराबर forces", "Rest वाली book पर two equal forces", "Two equal forces on a book at rest"],
      html: svg(250, `<path d="M50 150h300v16H50zM76 166h14v72H76zM310 166h14v72h-14z" fill="#b98556" stroke="${INK}" stroke-width="3"/><path d="M130 118h140v32H130z" fill="#3b6fd4" stroke="${INK}" stroke-width="3"/><path d="M138 142h132" stroke="#fff" stroke-width="7"/>` + push(200, 112, 0, -62, R) + push(200, 150, 0, 62, F) +
        T(222, 50, "R: मेज़ ऊपर धकेलती है", "R: normal force", "R: normal force", `fill="${R}"`) + T(222, 206, "W: weight", "W: weight", "W: weight", `fill="${F}"`) + T(24, 80, "R = W", "R = W", "R = W")),
    },

    bus: pick(["बस, झटका और inertia", "Bus, jerk और inertia", "A bus, a jerk and inertia"],
      svg(220, ground(186, "#b9c0cc") + `<path d="M30 40h318q22 0 22 26v104H30z" fill="#ffd45c" stroke="${INK}" stroke-width="4"/><path d="M48 58h262v106H48z" fill="#f4faff"/><path d="M322 60h28q8 2 8 14v28h-36z" fill="#dff1ff" stroke="${INK}" stroke-width="3"/>${wheel(96, 176, 20)}${wheel(296, 176, 20)}<path d="M48 164h262" stroke="${INK}" stroke-width="4"/><g transform="translate(180 160)">${person}</g>` +
        only(1, push(262, 22, 60, 0, F) + T(250, 28, "बस अचानक चली", "Bus start हुई", "The bus starts", `text-anchor="end" fill="${F}"`)) + only(2, push(322, 22, -60, 0, F) + T(234, 28, "Brake लगा", "Brake लगा", "The bus brakes", `text-anchor="end" fill="${F}"`)) + only(0, T(200, 28, "बस रुकी है", "Bus rest पर है", "The bus is at rest", mid)) +
        `<g class="only on1 on2">${T(60, 150, "पैर बस के साथ", "Feet bus के साथ", "Feet go with it", `font-size="14" fill="${R}"`)}</g>`),
      [["रुकी बस", "Rest", "At rest"], ["अचानक चलाओ", "Start करो", "Start suddenly"], ["अचानक रोको", "Stop करो", "Stop suddenly"]],
      [["बस रुकी है, तुम भी रुके हो।", "Bus भी rest पर है, तुम भी।", "The bus is at rest, and so are you."], ["पैर बस के साथ आगे गए, पर बाक़ी शरीर वहीं रहना चाहता है। इसलिए पीछे झुके!", "Feet आगे गए, पर inertia से body वहीं रही। इसलिए backward गिरे!", "Your feet move ahead, but inertia keeps your body where it was. You fall backward!"], ["पैर रुक गए, पर शरीर आगे चलता रहना चाहता है। इसलिए आगे झुके!", "Feet stop हुए, पर inertia से body चलती रही। इसलिए forward गिरे!", "Your feet stop, but inertia keeps your body moving. You fall forward!"]]),
  };
})(KIT));

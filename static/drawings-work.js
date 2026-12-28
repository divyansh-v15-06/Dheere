"use strict";
/* Dheere's own drawings for the pages people meet at work: a safety notice, a job letter, a message to a manager. */
Object.assign(DRAWINGS, (({ INK, T, mid, svg, pick }) => {
  const only = (n, body) => `<g class="only ${String(n).split("").map(k => "on" + k).join(" ")}">${body}</g>`;
  const teeth = [...Array(16)].map((_, i) => { const a = i * Math.PI / 8, p = (r, d) => `${(200 + r * Math.cos(a + d)).toFixed(1)} ${(112 + r * Math.sin(a + d)).toFixed(1)}`; return `${i ? "L" : "M"}${p(40, 0)}L${p(49, .2)}`; }).join("") + "z";
  const bar = (x, w, color) => `<rect x="${x}" y="84" width="${w}" height="34" rx="6" fill="${color}" stroke="${INK}" stroke-width="2.5"/>`;
  const bubble = (h, color) => `<path d="M58 40h284q14 0 14 14v${h}q0 14-14 14h-20l10 24-38-24H58q-14 0-14-14V54q0-14 14-14z" fill="${color}" stroke="${INK}" stroke-width="2.5" stroke-linejoin="round"/>`;
  const en = (y, t) => T(200, y, t, t, t, mid);

  return {
    guard: pick(["क्या मशीन चलानी चाहिए?", "Machine start करनी चाहिए?", "Should you start the machine?"],
      svg(214, `<rect x="70" y="140" width="260" height="56" rx="6" fill="#2f7d6b" stroke="${INK}" stroke-width="3"/><rect x="54" y="128" width="292" height="16" rx="4" fill="#c4ccd0" stroke="${INK}" stroke-width="3"/>` +
        `<path d="${teeth}" fill="#9aa5ab" stroke="${INK}" stroke-width="2.5"/><circle cx="200" cy="112" r="9" fill="#fff" stroke="${INK}" stroke-width="2.5"/><rect x="60" y="129" width="280" height="14" fill="#c4ccd0"/>` +
        only(0, `<path d="M136 126V96q0-56 64-56t64 56v30z" fill="#f2c02a" fill-opacity=".82" stroke="${INK}" stroke-width="3"/>` + T(200, 92, "guard", "guard", "guard", mid)) +
        only(1, `<path d="M136 126V96q0-56 64-56t64 56v30z" fill="none" stroke="#c0392b" stroke-width="3" stroke-dasharray="7 7"/><path d="M296 44l36 36M332 44l-36 36" stroke="#c0392b" stroke-width="8" stroke-linecap="round"/>`) +
        only(2, `<path d="M148 120l92-26 8 14-92 24z" fill="#fff" stroke="${INK}" stroke-width="2.5"/>`) +
        `<circle cx="112" cy="169" r="14" fill="#d42a20" stroke="${INK}" stroke-width="3"/>` + only(2, `<circle cx="112" cy="169" r="23" fill="none" stroke="#d42a20" stroke-width="4"/>`)),
      [["Guard लगा है", "Guard लगा है", "Guard in place"], ["Guard नहीं है", "Guard missing है", "Guard missing"], ["Sheet फँस गई", "Sheet jammed है", "Sheet jammed"]],
      [["Guard लगा है। दस्ताने और चश्मा पहनकर शुरू कर सकते हो।", "Guard in place है। Gloves और safety glasses पहनकर start कर सकते हो।", "The guard is in place. Wear your gloves and safety glasses, then start."], ["मशीन मत चलाना। पहले supervisor को बताओ।", "Machine operate मत करना। पहले supervisor को report करो।", "Do not operate the machine. Report it to your supervisor first."], ["लाल बटन दबाओ और main बिजली बंद करो। Sheet उसके बाद निकालना।", "Red button press करो और main power switch off करो। Sheet उसके बाद remove करना।", "Press the red button and switch off the main power. Remove the sheet only after that."]]),

    letterwords: pick(["Letter के तीन शब्द", "Letter के three words", "Three words in the letter"],
      svg(190, only(0, bar(40, 150, "#f2b632") + bar(190, 170, "#7fc29b") + T(115, 66, "पहले 6 महीने", "First 6 months", "First 6 months", mid) + T(275, 66, "उसके बाद", "After that", "After that", mid) + T(115, 150, "काम देखा जाता है", "Work देखा जाता है", "Your work is watched", mid) + T(280, 150, "नौकरी पक्की", "Job confirmed", "Job confirmed", mid)) +
        only(1, bar(40, 320, "#dfe6f5") + bar(40, 110, "#ee8a5a") + T(95, 66, "15 दिन", "15 days", "15 days", mid) + `<path d="M40 128v26M150 128v26" stroke="${INK}" stroke-width="3"/>` + T(62, 176, "बताया", "Notice", "Notice", mid) + T(170, 176, "आख़िरी दिन", "Last day", "Last day", mid)) +
        only(2, [0, 1, 2, 3, 4, 5, 6].map(i => `<rect x="${48 + i * 44}" y="70" width="38" height="46" rx="5" fill="${i === 3 ? "#7fc29b" : "#fff"}" stroke="${INK}" stroke-width="2.5"/>`).join("") + T(200, 52, "1 दिन छुट्टी", "1 day leave", "1 day of leave", mid) + T(200, 150, "पैसा नहीं कटेगा", "Salary नहीं कटेगी", "Your pay is not cut", mid)), "#f7f9ff"),
      [["Probation", "Probation", "Probation"], ["Notice period", "Notice period", "Notice period"], ["Paid leave", "Paid leave", "Paid leave"]],
      [["Probation: company पहले काम देखती है, फिर नौकरी पक्की करती है।", "Probation: company पहले work देखती है, फिर job confirm करती है।", "Probation: the company looks at your work first, then confirms the job."], ["Notice period: नौकरी छोड़ने या छुड़ाने से इतने दिन पहले लिखकर बताना होता है।", "Notice period: job end करने से इतने days पहले written में बताना होता है।", "Notice period: how many days before the job ends that someone must say so in writing."], ["Paid leave: छुट्टी लो, तब भी पैसा मिलता है।", "Paid leave: leave लो, तब भी salary मिलती है।", "Paid leave: you take the day off and still get paid."]]),

    tone: pick(["कौन सा message भेजोगे?", "कौन सा message send करोगे?", "Which message will you send?"],
      svg(178, only(0, bubble(50, "#f6e3df") + en(76, "Fever. Not coming.")) + only(1, bubble(50, "#fbeecb") + en(76, "I want leave today.")) + only(2, bubble(76, "#dff1e4") + en(72, "May I take leave today?") + en(98, "I have a fever. I will be") + en(122, "back tomorrow.")), "#f7f9ff"),
      [["बहुत छोटा", "Too short", "Too short"], ["रूखा", "Rude लगता है", "Sounds rude"], ["साफ़ और नरम", "Clear और polite", "Clear and polite"]],
      [["बात पहुँच गई, पर पूछा नहीं, बस बता दिया।", "Message पहुँचा, पर ask नहीं किया, बस tell कर दिया।", "It gives the news, but it does not ask."], ["\"I want\" हुक्म जैसा लग सकता है।", "\"I want\" order जैसा लग सकता है।", "\"I want\" can sound like an order."], ["पूछा भी, वजह भी दी, और लौटने का दिन भी बताया।", "Ask भी किया, reason भी दिया, और back आने का day भी बताया।", "It asks, gives the reason, and says when you will be back."]]),
  };
})(window.KIT));

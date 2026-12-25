"""Writes the hand-written sample chapter. Run again after editing sentences."""
import json, sys
from pathlib import Path
sys.path.insert(0, ".")
from app.checks import GLOSS, problems, strip_gloss

P = [[
 ("जब किसी conductor में electric current बहता है, तो electrons उसके atoms से बार-बार टकराते हैं।",
  "जब किसी conductor में electric current flow करता है, तो electrons उसके atoms से बार-बार collide करते हैं।",
  "When electric current {flows|बहता है} through a conductor, the electrons {hit|टकराते हैं} its atoms again and again.",
  "When an electric current flows through a conductor, the electrons collide repeatedly with the atoms of the material."),
 ("ये टक्करें charge के बहाव को रोकती हैं, और इसी रुकावट को resistance कहते हैं।",
  "ये collisions charge के flow को oppose करते हैं, और इसी opposition को resistance कहते हैं।",
  "These hits {slow down|धीमा करते हैं} the flow of charge. This {blocking|रुकावट} is called resistance.",
  "These collisions oppose the flow of charge, and this opposition is called resistance."),
 ("Resistance की SI unit ohm है, जिसे Ω से लिखते हैं।",
  "Resistance की SI unit ohm है, और इसका symbol Ω है।",
  "The SI unit of resistance is the ohm. Its {symbol|चिह्न} is Ω.",
  "The SI unit of resistance is the ohm, denoted by the symbol Ω."),
],[
 ("एक जैसी मोटाई वाले तार का resistance उसकी लंबाई के directly proportional होता है, यानी तार जितना लंबा, resistance उतना ज़्यादा। वह cross-section के area के inversely proportional होता है, यानी तार जितना मोटा, resistance उतना कम।",
  "Uniform wire का resistance उसकी length के directly proportional होता है और उसके cross-section के area के inversely proportional होता है।",
  "For a {uniform|एक जैसा} wire, resistance is directly proportional to length, so a {longer|ज़्यादा लंबा} wire has more. It is inversely proportional to the area of cross-section, so a {thicker|ज़्यादा मोटा} wire has less.",
  "The resistance of a uniform wire is directly proportional to its length and inversely proportional to its area of cross-section."),
 "R = ρ × l / A",
 ("एक तय temperature पर resistivity ρ सिर्फ़ इस पर निर्भर करती है कि तार किस material का है, उसकी लंबाई या मोटाई पर नहीं।",
  "एक fixed temperature पर resistivity ρ material के nature पर depend करती है, उसके dimensions पर नहीं।",
  "At a {fixed|तय} temperature, the resistivity ρ {depends on|निर्भर करती है} the material, not on its {size|नाप}.",
  "At a given temperature, the resistivity ρ depends on the nature of the material and not on its dimensions."),
],[
 ("Metal का conductor जितना गर्म होता है, उसके atoms उतने ज़ोर से हिलते हैं और electrons का रास्ता ज़्यादा रोकते हैं, इसलिए उसका resistance बढ़ जाता है।",
  "Metallic conductor का temperature बढ़ने पर उसके atoms ज़्यादा vibrate करते हैं और electrons को ज़्यादा block करते हैं, इसलिए उसका resistance increase होता है।",
  "When a metal conductor gets hotter, its atoms {vibrate|हिलते हैं} more and {block|रोकते हैं} the electrons more, so its resistance increases.",
  "As the temperature of a metallic conductor rises, its atoms vibrate more vigorously and obstruct the electrons to a greater extent, so its resistance increases."),
 ("इन टक्करों में electrons जो energy खोते हैं, वह heat बन जाती है। इसीलिए electric heater की coil चमकने लगती है।",
  "इन collisions में electrons जो energy lose करते हैं, वह heat में बदल जाती है। इसीलिए electric heater की coil glow करती है।",
  "In these {collisions|टक्करें}, the electrons {lose|खोते हैं} energy, and it {turns into|बन जाती है} heat. That is why the coil of an electric heater {glows|चमकती है}.",
  "The energy lost by the electrons in these collisions appears as heat, which is why the coil of an electric heater glows."),
]]
glossary = {"collide":"टकराना","repeatedly":"बार-बार","oppose":"रोकना, विरोध करना","opposition":"रुकावट",
 "denoted by":"से लिखा जाता है","uniform":"एक जैसा","directly proportional":"एक बढ़े तो दूसरा भी उतने गुना बढ़े",
 "inversely proportional":"एक बढ़े तो दूसरा उतने गुना घटे","cross-section":"तार काटने पर दिखने वाला गोल हिस्सा","dimensions":"नाप: लंबाई, मोटाई",
 "nature":"प्रकार","rises":"बढ़ता है","vigorously":"ज़ोर से","obstruct":"रास्ता रोकना","to a greater extent":"और ज़्यादा",
 "appears as":"के रूप में दिखती है","increases":"बढ़ता है","conductor":"जिसमें से current आसानी से गुज़रे",
 "resistivity":"material का अपना गुण, जो बताता है कि वह current को कितना रोकता है","coil":"गोल-गोल लपेटा हुआ तार"}
out, bad = [], 0
for p in P:
    row = []
    for s in p:
        if isinstance(s, str): row.append({"formula": s}); continue
        l1, l2, l3, l5 = s
        for v in (l1, l2, l3):
            if (e := problems(l5, v)): bad += 1; print(e, v)
        for w, h in GLOSS.findall(l3): glossary.setdefault(w, h)
        row.append({"levels": [l1, l2, l3, strip_gloss(l3), l5]})
    out.append(row)
ch = {"id":"resistance","title":"Resistance","title_hi":"तार गर्म क्यों होता है?","subject":"Science","class":"10","paragraphs":out,"glossary":glossary,
 "check":["repeatedly","oppose","uniform","dimensions","rises","vigorously","obstruct","glows"],
 "recall":[
  {"text":"The atoms ___ the electrons.","word":"obstruct","options":["रोकते हैं","बनाते हैं","गिनते हैं"],"answer":0},
  {"text":"The electrons ___ with the atoms.","word":"collide","options":["दोस्ती करते हैं","टकराते हैं","रुक जाते हैं"],"answer":1},
  {"text":"The temperature ___.","word":"rises","options":["घटता है","वही रहता है","बढ़ता है"],"answer":2},
  {"text":"The atoms vibrate ___.","word":"vigorously","options":["ज़ोर से","धीरे से","कभी-कभी"],"answer":0},
  {"text":"The coil ___.","word":"glows","options":["टूटती है","चमकती है","पिघलती है"],"answer":1}],
 "question":{"en":"Why does the coil of an electric heater glow when current flows through it?",
  "hi":"Current चलने पर heater की coil क्यों चमकने लगती है?",
  "sample":{"said":"जब coil में current जाता है ना, तो electrons जो हैं वो atoms से टकराते हैं, और उससे heat बनती है, इसलिए वो चमकने लगती है।",
   "exam_english":"When current flows through the coil, the electrons collide with the atoms. This produces heat, so the coil starts to glow.",
   "got":["electrons का atoms से टकराना","heat बनना"],"missed":["electrons टक्कर में अपनी energy खोते हैं, वही heat बनती है"],"fix":""}}}
Path("data/chapters/resistance.json").write_text(json.dumps(ch, ensure_ascii=False, indent=1), encoding="utf-8")
print("problems:", bad)

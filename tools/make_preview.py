"""One HTML file with the sample chapter inside. Needs no server and no key."""
import base64, re
from pathlib import Path
S = Path("static")
css = re.sub(r"url\((fonts/[^)]+)\)", lambda m: "url(data:font/woff2;base64," + base64.b64encode((S / m[1]).read_bytes()).decode() + ")", (S / "style.css").read_text("utf-8"))
data = Path("data/chapters/resistance.json").read_text("utf-8").replace("</", "<\\/")
h = (S / "read.html").read_text("utf-8")
h = h.replace('<link rel="stylesheet" href="style.css">', f"<style>{css}</style>")
h = re.sub(r'<script src="(drawings[\w-]*\.js)"></script>', lambda m: f"<script>{(S / m[1]).read_text('utf-8')}</script>", h)
h = h.replace('<script src="app.js"></script>', f"<script>window.DHEERE_CHAPTER={data}</script><script>{(S / 'app.js').read_text('utf-8')}</script>")
Path("../dheere-preview.html").write_text(h, "utf-8")

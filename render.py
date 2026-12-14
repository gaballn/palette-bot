"""Met en page le carrousel (couverture + 1 slide par palette) en PNG 1080x1350."""
import html
from pathlib import Path

from playwright.sync_api import sync_playwright

from palettes import luminance

ROOT = Path(__file__).parent
W, H = 1080, 1350

# ---- Charte sokahh (à ajuster ici) ----
BRAND = {
    "handle": "@5okahh",
    "bg": "#EDEDEA",          # gris clair chaud (fond quadrillé de tes posts)
    "grid": "rgba(0,0,0,0.055)",
    "ink": "#111111",
    "muted": "#8A8A86",
    "accent": "#A8F0C8",      # vert menthe de ton avatar
    "title": "4 Color Combos",
    "subtitle": "for your next design",
}

FONTS = f"""
@font-face {{ font-family: 'Disp'; src: url('file://{ROOT}/fonts/InterDisplay-Black.otf'); font-weight: 900; }}
@font-face {{ font-family: 'Disp'; src: url('file://{ROOT}/fonts/InterDisplay-Bold.otf'); font-weight: 700; }}
@font-face {{ font-family: 'Txt'; src: url('file://{ROOT}/fonts/Inter-SemiBold.otf'); font-weight: 600; }}
@font-face {{ font-family: 'Txt'; src: url('file://{ROOT}/fonts/Inter-Medium.otf'); font-weight: 500; }}
"""

BASE_CSS = FONTS + f"""
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:{W}px; height:{H}px; overflow:hidden; }}
body {{
  background-color:{BRAND['bg']};
  background-image:
    linear-gradient({BRAND['grid']} 1.5px, transparent 1.5px),
    linear-gradient(90deg, {BRAND['grid']} 1.5px, transparent 1.5px);
  background-size: 54px 54px; background-position: -1px -1px;
  font-family:'Txt'; color:{BRAND['ink']}; -webkit-font-smoothing:antialiased;
  position:relative;
}}
.top {{ position:absolute; top:64px; left:72px; right:72px; display:flex; justify-content:space-between; align-items:center; }}
.chip {{ display:inline-flex; align-items:center; gap:14px; background:#fff; border-radius:999px; padding:14px 26px 14px 18px;
        font:600 26px 'Txt'; box-shadow:0 1px 0 rgba(0,0,0,.04), 0 10px 30px rgba(0,0,0,.06); }}
.dot {{ width:22px; height:22px; border-radius:50%; background:{BRAND['accent']}; box-shadow: inset 0 0 0 1.5px rgba(0,0,0,.08); }}
.count {{ font:600 26px 'Txt'; color:{BRAND['muted']}; letter-spacing:.02em; }}
"""


def _txt_color(hx):
    # couleur de texte avec le meilleur contraste (WCAG)
    y = luminance(hx)
    return "#FFFFFF" if (1.05 / (y + 0.05)) > ((y + 0.05) / (0.0056 + 0.05)) else "#111111"


def cover_html(palettes, part):
    pills = "".join(
        '<div class="pill">' + "".join(f'<i style="background:{c["hex"]}"></i>' for c in p["colors"]) + "</div>"
        for p in palettes
    )
    return f"""<html><head><meta charset="utf-8"><style>{BASE_CSS}
.wrap {{ position:absolute; left:72px; right:72px; top:250px; }}
h1 {{ font:900 150px/0.92 'Disp'; letter-spacing:-0.035em; }}
h2 {{ font:500 46px 'Txt'; color:{BRAND['muted']}; margin-top:30px; letter-spacing:-0.01em; }}
.pills {{ position:absolute; left:72px; right:72px; bottom:150px; display:flex; gap:28px; }}
.pill {{ flex:1; height:470px; border-radius:999px; overflow:hidden; display:flex; flex-direction:column;
         box-shadow: 0 1px 0 rgba(0,0,0,.05), 0 24px 50px rgba(0,0,0,.10); background:#fff; }}
.pill i {{ flex:1; display:block; }}
.foot {{ position:absolute; left:72px; right:72px; bottom:62px; display:flex; justify-content:space-between;
         font:600 26px 'Txt'; color:{BRAND['muted']}; }}
</style></head><body>
<div class="top"><span class="chip"><span class="dot"></span>{html.escape(BRAND['handle'])}</span>
<span class="count">Part {part:02d}</span></div>
<div class="wrap"><h1>{html.escape(BRAND['title'])}</h1><h2>{html.escape(BRAND['subtitle'])}</h2></div>
<div class="pills">{pills}</div>
<div class="foot"><span>Swipe for HEX codes</span><span>→</span></div>
</body></html>"""


def palette_html(p, idx, total):
    bands = ""
    for c in p["colors"]:
        tc = _txt_color(c["hex"])
        bands += f"""<div class="band" style="background:{c['hex']};color:{tc}">
<span class="name">{html.escape(c['name'])}</span><span class="hex">HEX {c['hex']}</span></div>"""
    return f"""<html><head><meta charset="utf-8"><style>{BASE_CSS}
.card {{ position:absolute; left:72px; right:72px; top:160px; bottom:130px; border-radius:56px; overflow:hidden;
         display:flex; flex-direction:column; background:#fff;
         box-shadow: 0 1px 0 rgba(0,0,0,.05), 0 30px 70px rgba(0,0,0,.12); }}
.band {{ flex:1; display:flex; flex-direction:column; justify-content:center; padding:0 64px; }}
.name {{ font:700 62px 'Disp'; letter-spacing:-0.025em; }}
.hex {{ font:500 27px 'Txt'; opacity:.72; margin-top:8px; letter-spacing:.06em; }}
.foot {{ position:absolute; left:72px; right:72px; bottom:52px; display:flex; justify-content:space-between;
         font:600 26px 'Txt'; color:{BRAND['muted']}; }}
</style></head><body>
<div class="top"><span class="chip"><span class="dot"></span>{html.escape(BRAND['handle'])}</span>
<span class="count">{idx:02d} / {total:02d}</span></div>
<div class="card">{bands}</div>
<div class="foot"><span>Save it for later</span><span>Follow for more</span></div>
</body></html>"""


def render(palettes, part, outdir):
    outdir = Path(outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    pages = [("00_cover", cover_html(palettes, part))]
    pages += [(f"{i:02d}_palette", palette_html(p, i, len(palettes))) for i, p in enumerate(palettes, 1)]
    files = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--allow-file-access-from-files"])
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        for name, doc in pages:
            tmp = outdir / f"{name}.html"
            tmp.write_text(doc)
            page.goto(tmp.as_uri())
            page.evaluate("document.fonts.ready")
            f = outdir / f"{name}.png"
            page.screenshot(path=str(f))
            tmp.unlink()
            files.append(f)
        browser.close()
    return files

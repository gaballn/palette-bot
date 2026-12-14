"""Génère des combos de 4 couleurs harmonieux et nommés.

Chaque couleur est « aimantée » sur une vraie couleur nommée (liste color-name-list,
sélection « best of »), donc le nom et le code HEX affichés correspondent toujours.
"""
import json
import math
import random
import re
from pathlib import Path

ROOT = Path(__file__).parent
HISTORY = ROOT / "history.json"


# ---------- conversions couleur (OKLab / OKLCH) ----------
def _srgb_to_lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _lin_to_srgb(c):
    c = 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
    return max(0, min(255, round(c * 255)))


def hex_to_oklab(h):
    r, g, b = (_srgb_to_lin(int(h[i:i + 2], 16)) for i in (1, 3, 5))
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (x ** (1 / 3) for x in (l, m, s))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def oklch_to_oklab(L, C, H):
    return L, C * math.cos(math.radians(H)), C * math.sin(math.radians(H))


def oklab_to_lch(lab):
    L, a, b = lab
    return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def dist(a, b):
    return math.dist(a, b)


def luminance(h):
    r, g, b = (_srgb_to_lin(int(h[i:i + 2], 16)) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


# ---------- base de noms ----------
COLOR_WORDS = set("""red orange yellow green blue purple violet pink brown gray grey black white cream beige
tan sand sage teal navy olive mint rose coral peach lilac lavender plum mauve rust ochre sienna umber taupe ivory
pearl stone slate charcoal ink indigo cobalt azure sky aqua turquoise jade emerald moss forest fern lime lemon
mustard gold honey amber apricot salmon blush berry wine burgundy maroon crimson cherry ruby terracotta clay copper
bronze espresso coffee mocha chocolate caramel latte almond linen chalk smoke fog mist ash velvet denim lagoon ocean
dusk pine cedar khaki camel cocoa cinnamon tangerine saffron butter vanilla milk shell blossom orchid magenta
fuchsia scarlet brick pumpkin melon pistachio seafoam steel graphite onyx midnight eggshell oat wheat straw biscuit
peony lotus heather iris periwinkle cyan""".split())
# mots à éviter (trop bizarres, connotés ou peu lisibles en anglais courant)
BLOCK = set("""chinese japanese indian african mexican nazi blood dead death cursed toxic vomit poop sick zombie
nefarious minified ultra posh fulgrim whero taisha muskeg raffles lauriston kirsch queer accursed
chaos haunted brain trite memorial knarloc nato raucous livid gnu mandys futaai gay drunk drug drugs sexy naked
boring ugly dirty muddy murky sad angry evil devil hell demon ghost ghostly witch witches grave tomb""".split())
_NAME_OK = re.compile(r"^[A-Za-z]{3,9} [A-Za-z]{3,10}$")


def load_names():
    raw = json.loads((ROOT / "colornames.json").read_text())
    out, seen = [], set()
    for c in raw:
        n = c["name"].strip()
        if not _NAME_OK.match(n):
            continue
        a, b = n.lower().split()
        if b not in COLOR_WORDS or a in BLOCK or a == b or n.lower() in seen:
            continue
        seen.add(n.lower())
        hx = c["hex"].upper()
        out.append({"name": n.title(), "hex": hx, "lab": hex_to_oklab(hx), "word": b})
    # cohérence nom/couleur : on écarte les noms trop loin de la couleur « typique » de leur mot
    # (ex. un « Soft Red » qui serait en fait prune foncé)
    groups = {}
    for c in out:
        groups.setdefault(c["word"], []).append(c["lab"])
    cent = {w: tuple(sorted(x[i] for x in v)[len(v) // 2] for i in range(3)) for w, v in groups.items()}
    keep = []
    for c in out:
        L, a, b = c["lab"]
        cL, ca, cb = cent[c["word"]]
        if math.hypot(a - ca, b - cb) < 0.09 and abs(L - cL) < 0.32:
            keep.append(c)
    return keep


NAMES = load_names()


def snap(target_lab, exclude):
    best, bd = None, 9
    for c in NAMES:
        if c["hex"] in exclude:
            continue
        d = dist(c["lab"], target_lab)
        if d < bd:
            best, bd = c, d
    return best, bd


# ---------- recettes de palettes ----------
KINDS = ["earthy", "complement", "analogous", "soft_pop", "monochrome_accent", "triad_muted"]


def _recipe(rng, h=None, kind=None):
    h = rng.uniform(0, 360) if h is None else h
    kind = kind or rng.choice(KINDS)
    if kind == "earthy":
        h = rng.uniform(20, 110)
        t = [(0.32, 0.03, h), (0.68, 0.05, h + 40), (0.93, 0.025, h + 10), (0.60, 0.15, rng.uniform(25, 45))]
    elif kind == "complement":
        t = [(0.25, 0.05, h), (0.55, 0.12, h), (0.94, 0.03, h + 20), (0.70, 0.14, h + 180)]
    elif kind == "analogous":
        t = [(0.88, 0.06, h), (0.78, 0.09, h + 30), (0.62, 0.12, h + 60), (0.22, 0.04, h + 30)]
    elif kind == "soft_pop":
        t = [(0.94, 0.035, h), (0.84, 0.07, h + 50), (0.72, 0.08, h + 200), (0.15, 0.01, h)]
    elif kind == "monochrome_accent":
        t = [(0.20, 0.03, h), (0.45, 0.06, h), (0.90, 0.03, h), (0.72, 0.17, h + rng.choice([150, 180, 210]))]
    else:  # triad_muted
        t = [(0.42, 0.09, h), (0.70, 0.09, h + 120), (0.92, 0.04, h + 240), (0.28, 0.05, h + 120)]
    # légère variation pour ne jamais retomber deux fois sur les mêmes cibles
    t = [(max(0.08, min(0.97, L + rng.uniform(-0.04, 0.04))), max(0, C + rng.uniform(-0.02, 0.02)), Hh % 360) for L, C, Hh in t]
    return kind, t


def make_palette(rng, used, h=None, kind=None):
    for i in range(200):
        # on garde la teinte/recette imposées au début, puis on relâche si rien ne passe
        kind_i, h_i = (kind, h + rng.uniform(-25, 25)) if (i < 120 and h is not None) else (None, None)
        got_kind, targets = _recipe(rng, h_i, kind_i)
        cols, ok = [], True
        for t in targets:
            c, d = snap(oklch_to_oklab(*t), used | {x["hex"] for x in cols})
            if c is None or d > 0.06:
                ok = False
                break
            cols.append(c)
        if not ok:
            continue
        labs = [c["lab"] for c in cols]
        # contrôle qualité : couleurs bien distinctes + vrai écart clair/foncé
        if min(dist(a, b) for i, a in enumerate(labs) for b in labs[i + 1:]) < 0.10:
            continue
        Ls = [l[0] for l in labs]
        if max(Ls) - min(Ls) < 0.5:
            continue
        return {"kind": got_kind, "colors": [{"name": c["name"], "hex": c["hex"]} for c in cols]}
    raise RuntimeError("Impossible de générer une palette")


def make_set(n=4, seed=None):
    rng = random.Random(seed)
    hist = json.loads(HISTORY.read_text()) if HISTORY.exists() else {"part": 0, "used": []}
    used = set(hist["used"])
    palettes = []
    # variété dans un même post : teintes de base espacées + recettes différentes
    h0 = rng.uniform(0, 360)
    kinds = rng.sample(KINDS, n)
    for i in range(n):
        p = make_palette(rng, used, (h0 + i * 360 / n) % 360, kinds[i])
        used |= {c["hex"] for c in p["colors"]}
        palettes.append(p)
    return hist, palettes


def commit(hist, palettes):
    hist["part"] += 1
    hist["used"] = sorted(set(hist["used"]) | {c["hex"] for p in palettes for c in p["colors"]})
    HISTORY.write_text(json.dumps(hist, indent=1))
    return hist["part"]


if __name__ == "__main__":
    _, ps = make_set(seed=1)
    for p in ps:
        print(p["kind"], [(c["name"], c["hex"]) for c in p["colors"]])

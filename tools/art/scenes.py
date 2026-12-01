"""Time-of-day variants of the shrine scene (matin, jour, soir, nuit).

The drawing is b3's; each variant swaps the sky, the sun or moon, and grades every
other colour, so the scene stays one drawing under four lights.
"""
import colorsys
import re

import b3
import export
import kit
from kit import INK, ln

PROTECT = {"#0f1830", "#f2b33a", "#f7c35a", "#e8b23a"}  # outline, lantern light


def hx(c):
    return tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))


def tohex(rgb):
    return "#" + "".join(f"{max(0, min(255, round(v * 255))):02x}" for v in rgb)


def mix(a, b, t):
    return tuple(x * (1 - t) + y * t for x, y in zip(a, b))


def grade_fn(kind):
    indigo = hx("#1d2a4a")
    if kind == "jour":
        def g(c):
            h, l, s = colorsys.rgb_to_hls(*c)
            r = colorsys.hls_to_rgb(h, min(1, l * 1.02), s * 0.92)
            return mix(r, hx("#eef3f0"), 0.04)
    elif kind == "soir":
        def g(c):
            r = (c[0] * 0.98, c[1] * 0.80, c[2] * 0.78)
            return mix(r, hx("#7a3a4a"), 0.14)
    elif kind == "nuit":
        def g(c):
            h, l, s = colorsys.rgb_to_hls(*c)
            r = colorsys.hls_to_rgb(h, l * 0.52, s * 0.55)
            return mix(r, indigo, 0.38)
    else:
        return None
    return g


def grade(svg, kind, soft=False):
    g = grade_fn(kind)
    if g and soft:
        base = g
        g = lambda c: mix(c, base(c), 0.55)  # Kon stays readable, as if lit by the lanterns
    if not g:
        return svg

    def rep(m):
        c = m.group(0).lower()
        return c if c in PROTECT else tohex(g(hx(c)))

    return re.sub(r"#[0-9a-fA-F]{6}\b", rep, svg)


SKY = {
    "jour": ("#eaf0ea", "#d7e6e2", "#cfe0da"),
    "soir": ("#e9b9a0", "#e08a6a", "#c9604e"),
    "nuit": ("#0f1730", "#1d2a4a", "#2a3a63"),
}


def sky(kind):
    a, b, c = SKY[kind]
    return (f'<defs><linearGradient id="sky1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/>'
            f'<stop offset=".62" stop-color="{b}"/><stop offset="1" stop-color="{c}"/></linearGradient></defs>')


def sun(kind):
    if kind == "jour":
        return ('<circle cx="200" cy="150" r="62" fill="#fbe7b8"/>'
                '<circle cx="200" cy="150" r="84" fill="none" stroke="#f6eccd" stroke-width="4"/>')
    if kind == "soir":
        return ('<circle cx="860" cy="440" r="118" fill="#e2632f"/>'
                '<circle cx="860" cy="440" r="142" fill="none" stroke="#e9805a" stroke-width="4"/>'
                '<circle cx="860" cy="440" r="170" fill="none" stroke="#e79a78" stroke-width="3"/>')
    if kind == "nuit":
        stars = "".join(
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="#f3ead8" opacity="{o}"/>'
            for x, y, r, o in (
                (120, 300, 2.2, .9), (380, 150, 1.6, .7), (330, 60, 2, .8), (470, 120, 1.5, .6), (560, 40, 2.4, .9),
                (650, 160, 1.6, .7), (720, 80, 1.8, .8), (1010, 60, 2, .9), (1110, 150, 1.6, .7), (1060, 260, 1.4, .6),
                (180, 260, 1.4, .6), (400, 230, 1.5, .5), (960, 300, 1.3, .5), (60, 180, 1.8, .8),
            )
        )
        twinkle = ('<g class="gl"><path d="M300 190 l4 10 l10 4 l-10 4 l-4 10 l-4 -10 l-10 -4 l10 -4 Z" fill="#f3ead8"/>'
                   '<path d="M1120 90 l3 7 l7 3 l-7 3 l-3 7 l-3 -7 l-7 -3 l7 -3 Z" fill="#f3ead8"/></g>')
        moon = ('<circle cx="210" cy="150" r="96" fill="#f3ead8" opacity=".08"/>'
                '<circle cx="210" cy="150" r="58" fill="#f3ead8" stroke="#0f1830" stroke-width="3"/>'
                '<path d="M210 92 a58 58 0 0 1 0 116 a44 58 0 0 0 0 -116 Z" fill="#d9ceb6"/>'
                '<circle cx="192" cy="136" r="8" fill="#e3d8c0"/><circle cx="220" cy="172" r="5" fill="#e3d8c0"/>')
        return stars + twinkle + moon
    return None


def shafts(kind):
    if kind == "soir":
        return ('<g opacity=".14" fill="#ffd9b8"><path d="M860 440 L380 0 L470 0 Z"/>'
                '<path d="M860 440 L1180 220 L1180 300 Z"/><path d="M860 440 L260 330 L250 390 Z"/></g>')
    if kind == "jour":
        return '<g opacity=".08" fill="#ffffff"><path d="M200 150 L520 0 L600 0 Z"/><path d="M200 150 L0 330 L0 400 Z"/></g>'
    return ""


def birds(kind):
    if kind == "nuit":
        return ""
    return ln("M910 170 q8 -7 16 0 q8 -7 16 0 M960 140 q6 -5 12 0 q6 -5 12 0", w=2.6)


def glow(kind):
    """Lantern halos that read in the dark."""
    if kind not in ("soir", "nuit"):
        return ""
    op = ".35" if kind == "nuit" else ".2"
    return ('<g class="gl">'
            f'<circle cx="975" cy="508" r="70" fill="#f7c35a" opacity="{op}"/>'
            f'<circle cx="250" cy="516" r="70" fill="#f7c35a" opacity="{op}"/></g>')


# ---- Seasons -----------------------------------------------------------------------------------
# The matin drawing is autumn (red maple). Each season recolours the maple, the ground and the
# cedars' lit side, and winter swaps the falling leaves for snow.
SEASONS = ("printemps", "ete", "automne", "hiver")
LEAF_COLS = ["#c63a22", "#e2632f", "#d9532a", "#b8301c", "#e98a3a"]
LEAVES = {
    "printemps": ["#f4b6c2", "#f7c9d2", "#ee9fb0", "#f9dbe2", "#e98aa0"],
    "ete": ["#5f8f4e", "#77a45a", "#4f7d43", "#8db86a", "#6a9a52"],
}
SNOW = "#eef2f5"
SNOW_SHADE = "#d6dfe8"
WINTER_GROUND = {"#8aa06a": SNOW, "#7d9460": SNOW_SHADE, "#6c8452": "#cbd5df", "#5a7444": "#b8c4d0",
                 "#6f8f4e": SNOW, "#d3cab9": "#e8ecef"}


def _swap(part, table):
    return re.sub(r"#[0-9a-fA-F]{6}\b", lambda m: table.get(m.group(0).lower(), m.group(0)), part)


def flake(x, y, r):
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="#ffffff" stroke="#9fb0c4" stroke-width="1"/>')


def seasonal(parts, season):
    if season == "automne":
        return parts
    out = []
    for p in parts:
        is_branch = "M1180 40 Q1060" in p
        is_fall = 'class="lf"' in p
        is_cedar = "#4f7556" in p and "#2f4a3a" in p and "<rect" in p
        is_ground = "M0 590 Q300" in p or "M0 640 Q200" in p or "#5a7444" in p or "#6f8f4e" in p and "q6 -8" in p
        is_steps = "#d3cab9" in p and "#a39b8c" in p
        if season in LEAVES and (is_branch or is_fall):
            p = _swap(p, dict(zip(LEAF_COLS, LEAVES[season])))
        elif season == "hiver":
            if is_branch:
                bare = p[: p.index("/>", p.index('stroke="#5a3a28"')) + 2]
                p = bare + ('<path d="M1180 36 Q1060 56 980 106 Q930 136 880 146" fill="none" stroke="#ffffff" '
                            'stroke-width="5" stroke-linecap="round"/><path d="M1040 72 Q1010 26 960 16" fill="none" '
                            'stroke="#ffffff" stroke-width="4" stroke-linecap="round"/>')
            elif is_fall:
                m = re.search(r'translate\((\d+) (\d+)\)"><g class="lf" style="([^"]+)"', p)
                x, y, style = m.group(1), m.group(2), m.group(3)
                p = (f'<g transform="translate({x} {y})"><g class="lf" style="{style}">{flake(0, 0, 6)}</g></g>'
                     f'<g transform="translate({int(x) + 140} {int(y) - 60})"><g class="lf" style="{style};animation-delay:-3s">{flake(0, 0, 4)}</g></g>'
                     f'<g transform="translate({int(x) - 120} {int(y) + 40})"><g class="lf" style="{style};animation-delay:-6s">{flake(0, 0, 5)}</g></g>')
            elif is_cedar:
                p = _swap(p, {"#4f7556": SNOW})
            elif is_ground or is_steps:
                p = _swap(p, WINTER_GROUND)
        if season == "hiver" and 'class="d1"' in p:
            out.append(SNOW_CAPS)  # just before Kon, so he sits in front of them
        out.append(p)
    return out


# Snow resting on the main torii's top beam and on the two stone lanterns' roofs.
SNOW_CAPS = (
    '<path d="M346 158 Q450 140 560 142 Q670 140 774 158 Q770 150 760 147 Q660 132 560 134 Q460 132 360 147 Q350 150 346 158 Z" '
    'fill="#ffffff" stroke="#0f1830" stroke-width="2"/>'
    + "".join(
        f'<path d="M{x - 50} {y + 8} Q{x - 30} {y - 8} {x} {y - 12} Q{x + 30} {y - 8} {x + 50} {y + 8} '
        f'Q{x + 30} {y + 2} {x} {y + 1} Q{x - 30} {y + 2} {x - 50} {y + 8} Z" fill="#ffffff" stroke="#0f1830" stroke-width="2"/>'
        for x, y in ((250, 470), (975, 462))
    )
)


def scene(kind, season="automne"):
    parts = seasonal(list(b3.o), season)
    unlit = b3.toro(250, 640, False) + b3.toro(975, 632, True)
    if kind == "matin":
        return "".join(parts)
    lantern_pair = b3.toro(250, 640, False) + b3.toro(975, 632, True)
    out = []
    for i, p in enumerate(parts):
        if i == 0:
            out.append(sky(kind))
            continue
        if i == 2:
            out.append(sun(kind))
            continue
        if i == 3:
            out.append(shafts(kind))
            continue
        if i == 4:
            out.append(birds(kind))
            continue
        if p == unlit and kind in ("soir", "nuit") and p == lantern_pair:
            p = b3.toro(250, 640, True) + b3.toro(975, 632, True)
            out.append(grade(p, kind) + glow(kind))
            continue
        out.append(grade(p, kind, soft='class="d1"' in p))
    return "".join(out)


LABELS = {
    "matin": "Le sanctuaire au lever du soleil, Kon assis sur les marches",
    "jour": "Le sanctuaire en plein jour, Kon assis sur les marches",
    "soir": "Le sanctuaire au coucher du soleil, lanternes allumées, Kon assis sur les marches",
    "nuit": "Le sanctuaire la nuit sous la lune, lanternes allumées, Kon assis sur les marches",
}

SEASON_LABELS = {
    "printemps": "au printemps, cerisiers en fleurs",
    "ete": "en été, érable vert",
    "automne": "en automne, érable rouge",
    "hiver": "en hiver, sous la neige",
}

if __name__ == "__main__":
    import os
    for season in SEASONS:
        for kind in ("matin", "jour", "soir", "nuit"):
            # Autumn keeps the original file names (scene-matin.svg...).
            name = f"scene-{kind}.svg" if season == "automne" else f"scene-{season}-{kind}.svg"
            short = kind if season == "automne" else f"{season[:3]}{kind}"
            label = f"{LABELS[kind]}, {SEASON_LABELS[season]}"
            if season == "automne":
                label = LABELS[kind]
            export.build(name, short, scene(kind, season), "0 0 1180 820", label)
            print(name, os.path.getsize(os.path.join(export.OUT, name)))


def export_story_scenes():
    """Story backdrops, one per theme drawn so far (the kitchen for cooking)."""
    import os

    import b4

    name = "scene-cuisine.svg"
    export.build(
        name,
        "cuisine",
        "".join(b4.o),
        "0 0 1180 820",
        "La cuisine de la grand-mère : fenêtre sur les toits, étagères de pots, la grand-mère tanuki louche à la main et Kon près d'une marmite fumante",
    )
    print(name, os.path.getsize(os.path.join(export.OUT, name)))


if __name__ == "__main__":
    export_story_scenes()

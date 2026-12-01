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


def scene(kind):
    parts = list(b3.o)
    unlit = b3.toro(250, 640, False) + b3.toro(975, 632, True)
    if kind == "matin":
        return "".join(parts)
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
        if p == unlit and kind in ("soir", "nuit"):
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

if __name__ == "__main__":
    import os
    for kind in ("matin", "jour", "soir", "nuit"):
        name = f"scene-{kind}.svg"
        export.build(name, kind, scene(kind), "0 0 1180 820", LABELS[kind])
        print(name, os.path.getsize(os.path.join(export.OUT, name)))

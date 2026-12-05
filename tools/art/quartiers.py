"""Les quartiers du sanctuaire: the backdrop of the progress map (docs/superpowers/specs/2026-12-05-quartiers.md, 9).

Run: cd tools/art && python3 quartiers.py

Writes
- frontend/src/art/quartiers-bg.svg (viewBox 0 0 390 800): paper ground, the shrine on its hill at the top, paths
  from the square, the river at the bottom, and the motif of each of the 12 districts, flat (no animation, no text:
  the app shows it as a plain image and lays the lanterns, the names and Kon over it);
- frontend/src/lib/quartiers-layout.json: where each district stands (its centre, the three rings of lanterns as
  ellipses, where its name goes, where Kon sits), and the spots of the map's small secrets.
Same line and palette as the other scenes (kit.py's ink). Regenerate, never edit by hand.
"""
import json
import math
import os
import random

from kit import INK, ln

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..", "..", "frontend", "src", "art")
LIB = os.path.join(HERE, "..", "..", "frontend", "src", "lib")
W, H = 390, 800

PAPER, GROUND, GROUND2, PATH, PATHE = "#f3ead8", "#eadcbc", "#e3d1aa", "#f1e3c3", "#c9ae80"
GRASS, GRASSD, WATER, WATERL = "#9bb07a", "#6f8a55", "#86a9b9", "#c8dde3"
VER, VERS, WOOD, WOODS, ROOF, ROOFS = "#c63a22", "#97291a", "#8a603c", "#5f4128", "#3d4660", "#2a3248"
COPPER, INDIGO, GOLD, WARM, STONE = "#5f9a86", "#2a3a63", "#e9c24f", "#fffaf0", "#cfc6b4"
SW = 1.4

# Districts on a 3 x 4 grid under the shrine (columns 70 / 195 / 320), as the lore's village: the workshop, Suzu's
# tower and the dye works near the shrine; the square in the middle; the river and its bank at the bottom.
DISTRICTS = [
    ("atelier", 70, 205), ("clocher", 195, 195), ("teinturerie", 320, 205),
    ("ecole", 70, 350), ("place", 195, 345), ("kissaten", 320, 350),
    ("maisons", 70, 495), ("marche", 195, 490), ("gare", 320, 495),
    ("terrain", 70, 640), ("boulier", 195, 635), ("riviere", 320, 650),
]
RINGS = [(31, 21), (42, 29), (53, 37)]


def p(pts, fill, sw=SW, extra=""):
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + " Z"
    return f'<path d="{d}" fill="{fill}" stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round"{extra}/>'


def rect(x, y, w, h, fill, sw=SW, rx=0):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" stroke="{INK}" stroke-width="{sw}"/>'


def circ(x, y, r, fill, sw=SW):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}" stroke="{INK}" stroke-width="{sw}"/>'


def line(d, c=INK, w=SW):
    return ln(d, c=c, w=w)


def roof(cx, y, w, h, fill=ROOF, shade=ROOFS):
    g = p([(cx - w / 2 - 4, y + h), (cx + w / 2 + 4, y + h), (cx + w / 2 - 3, y), (cx - w / 2 + 3, y)], fill)
    g += "".join(line(f"M{x:.1f} {y + 1.5:.1f} l{-1.5 if x < cx else 1.5} {h - 3:.1f}", c=shade, w=.9)
                 for x in [cx - w / 2 + 6 + i * 5 for i in range(int(w / 5) - 1)])
    return g


def lantern(x, y, s=1.0, col=VER):
    return (line(f"M{x} {y - 4 * s:.1f} V{y - 2.6 * s:.1f}", w=.8)
            + f'<ellipse cx="{x}" cy="{y:.1f}" rx="{2.4 * s:.1f}" ry="{3 * s:.1f}" fill="{col}" stroke="{INK}" stroke-width=".8"/>')


# ---------------------------------------------------------------- the ground


def ground():
    rnd = random.Random(5)
    g = f'<rect width="{W}" height="{H}" fill="{GROUND}"/>'
    # soft patches of the paper
    for _ in range(26):
        x, y = rnd.uniform(0, W), rnd.uniform(120, H)
        g += f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{rnd.uniform(30, 70):.0f}" ry="{rnd.uniform(10, 22):.0f}" fill="{GROUND2}" opacity=".55"/>'
    # the shrine's hill at the top, cedars on it
    g += f'<path d="M0 0 H{W} V112 Q330 150 250 128 Q195 112 140 128 Q60 150 0 116 Z" fill="#b9c79a"/>'
    g += f'<path d="M0 0 H{W} V96 Q330 132 250 112 Q195 98 140 112 Q60 132 0 100 Z" fill="#a9bb88" stroke="{INK}" stroke-width="{SW}"/>'
    return g


def paths():
    """Dirt paths from the square to every district, and up the stone steps to the shrine."""
    cx, cy = 195, 345
    g = ""
    ends = [(x, y) for _, x, y in DISTRICTS if (x, y) != (cx, cy)] + [(195, 112)]
    for x, y in ends:
        mx, my = (cx + x) / 2 + (y - cy) * .12, (cy + y) / 2 - (x - cx) * .08
        d = f"M{cx} {cy} Q{mx:.0f} {my:.0f} {x} {y}"
        g += f'<path d="{d}" fill="none" stroke="{PATHE}" stroke-width="15" stroke-linecap="round"/>'
        g += f'<path d="{d}" fill="none" stroke="{PATH}" stroke-width="12" stroke-linecap="round"/>'
    # stepping stones of the shrine stairs
    for i, y in enumerate(range(118, 150, 8)):
        g += f'<rect x="{183 - i}" y="{y}" width="{24 + 2 * i}" height="5" rx="2" fill="{STONE}" stroke="{INK}" stroke-width=".9"/>'
    return g


def river():
    d = "M400 575 C 350 590, 322 625, 320 656 S 262 728, 170 744 S 40 772, -10 796"
    g = f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="30" stroke-linecap="round"/>'
    g += f'<path d="{d}" fill="none" stroke="{WATER}" stroke-width="27" stroke-linecap="round"/>'
    g += f'<path d="{d}" fill="none" stroke="{WATERL}" stroke-width="2" stroke-dasharray="7 13" stroke-linecap="round" transform="translate(-3 -4)"/>'
    g += f'<path d="{d}" fill="none" stroke="{WATERL}" stroke-width="1.6" stroke-dasharray="4 17" stroke-linecap="round" transform="translate(4 5)"/>'
    return g


def tufts(seed=3):
    rnd = random.Random(seed)
    g = ""
    for _ in range(40):
        x, y = rnd.uniform(6, W - 6), rnd.uniform(150, H - 20)
        if any(abs(x - dx) < 58 and abs(y - dy) < 44 for _, dx, dy in DISTRICTS):
            continue
        g += line(f"M{x:.0f} {y:.0f} l-1.5 -4.5 M{x + 2.5:.0f} {y:.0f} l.5 -5.5 M{x + 5:.0f} {y:.0f} l2 -4", c=GRASSD, w=1)
    return g


def cedar(x, base, h, w):
    g = ""
    for i in range(4):
        yb = base - i * h / 4 * .8
        yt = yb - h / 4 * 1.35
        ww = w * (1 - i / 4 * .7)
        g += p([(x - ww, yb), (x, yt), (x + ww, yb)], "#3f5f48", sw=1.1)
        g += f'<path d="M{x} {yt:.1f} L{x + ww:.1f} {yb:.1f} L{x + ww * .2:.1f} {yb:.1f} Z" fill="#577a5c"/>'
    return g


def shrine():
    """稲荷: the torii and the hall on the hill, cedars around, stone foxes."""
    g = cedar(26, 92, 70, 16) + cedar(58, 86, 56, 13) + cedar(330, 86, 58, 13) + cedar(364, 94, 72, 16)
    # the hall
    g += rect(160, 42, 70, 26, "#c9a27a")
    g += "".join(line(f"M{x} 44 V66", c=WOODS, w=.9) for x in range(168, 228, 8))
    g += rect(184, 50, 22, 18, "#f7c35a", sw=1)
    g += roof(195, 22, 84, 22, ROOF, ROOFS)
    g += p([(186, 22), (204, 22), (195, 15)], ROOF, sw=1)
    # Suzu, hanging under the eave (cracked: a dark line)
    g += line("M195 44 V49", w=.9) + circ(195, 52, 3.2, GOLD, sw=.9) + line("M194 50.5 l1.5 2 l-1 1.5", w=.6)
    # the torii in front
    g += rect(167, 76, 4, 26, VER, sw=1) + rect(219, 76, 4, 26, VER, sw=1)
    g += p([(158, 74), (232, 74), (229, 69), (161, 69)], VER, sw=1.1) + p([(156, 70), (234, 70), (231, 66), (159, 66)], "#2a2a3a", sw=1)
    g += rect(163, 79, 64, 3, VER, sw=.9)
    # foxes
    for x in (150, 240):
        g += p([(x - 4, 100), (x + 4, 100), (x + 3, 92), (x + 1, 88), (x - 1, 88), (x - 3, 92)], "#e9e2d2", sw=.9)
    return g


# ---------------------------------------------------------------- the districts' motifs (about 50 x 34 each)


def atelier(cx, cy):
    g = rect(cx - 20, cy - 6, 40, 18, WOOD) + roof(cx, cy - 16, 44, 11)
    g += rect(cx - 7, cy, 14, 12, "#f7c35a", sw=1)
    g += lantern(cx - 15, cy + 2, .9, WARM) + lantern(cx + 15, cy + 2, .9, VER)
    g += "".join(line(f"M{cx - 22 + i * 4} {cy + 15} l2 -1", c=WOOD, w=.9) for i in range(5))  # shavings
    return g


def clocher(cx, cy):
    g = p([(cx - 12, cy + 14), (cx + 12, cy + 14), (cx + 8, cy - 14), (cx - 8, cy - 14)], WOOD)
    g += line(f"M{cx - 10} {cy + 6} L{cx + 10} {cy - 6} M{cx + 10} {cy + 6} L{cx - 10} {cy - 6}", c=WOODS, w=1)
    g += roof(cx, cy - 24, 26, 10)
    g += line(f"M{cx} {cy - 14} V{cy - 9}", w=.9) + circ(cx, cy - 5, 4.5, GOLD, sw=1)
    g += line(f"M{cx - 1} {cy - 8} l2 3 l-1.5 2.5", w=.8)  # the crack
    # sundial
    g += f'<ellipse cx="{cx + 19}" cy="{cy + 13}" rx="6" ry="2.6" fill="{STONE}" stroke="{INK}" stroke-width="1"/>' + line(f"M{cx + 19} {cy + 13} l2 -5", w=1)
    return g


def teinturerie(cx, cy):
    g = line(f"M{cx - 22} {cy + 14} V{cy - 14} M{cx + 22} {cy + 14} V{cy - 14}", c=WOODS, w=2)
    g += line(f"M{cx - 24} {cy - 12} H{cx + 24}", c=WOODS, w=1.6)
    for i, col in enumerate((VER, INDIGO, GOLD, "#b9547a")):
        x = cx - 17 + i * 9
        g += p([(x, cy - 12), (x + 7, cy - 12), (x + 7 + (i % 2), cy + 8), (x + 1, cy + 9)], col, sw=1)
    g += f'<ellipse cx="{cx + 14}" cy="{cy + 15}" rx="7" ry="3" fill="{INDIGO}" stroke="{INK}" stroke-width="1"/>'
    return g


def ecole(cx, cy):
    g = rect(cx - 21, cy - 4, 42, 17, "#d8b98a") + roof(cx, cy - 15, 46, 11)
    g += "".join(rect(cx - 17 + i * 12, cy, 8, 7, WARM, sw=.9) for i in range(3))
    g += line(f"M{cx} {cy - 15} V{cy - 20}", w=.9) + circ(cx, cy - 22, 2.4, GOLD, sw=.9)  # the noon bell
    return g


def place(cx, cy):
    """The camphor tree (its canopy is the secret's spot), a bench, the notice board."""
    g = rect(cx - 2.5, cy - 2, 5, 14, WOODS, sw=1)
    for dx, dy, r in ((-9, -8, 10), (9, -9, 10), (0, -16, 11), (-14, -1, 7), (14, -2, 7)):
        g += circ(cx + dx, cy + dy, r, "#6f9a5b", sw=1.1)
    for dx, dy, r in ((-6, -14, 5), (8, -15, 4), (-11, -5, 3)):
        g += f'<circle cx="{cx + dx}" cy="{cy + dy}" r="{r}" fill="#8db574"/>'
    g += rect(cx - 22, cy + 8, 12, 2.5, WOOD, sw=.8) + line(f"M{cx - 21} {cy + 10} v4 M{cx - 11} {cy + 10} v4", w=.9)
    g += rect(cx + 13, cy + 2, 11, 9, "#8a5f3c", sw=1) + line(f"M{cx + 15} {cy + 11} v4 M{cx + 22} {cy + 11} v4", w=1)
    g += rect(cx + 15, cy + 4, 4, 5, WARM, sw=.5)
    return g


def kissaten(cx, cy):
    g = rect(cx - 19, cy - 6, 38, 19, "#efe3cf") + roof(cx, cy - 15, 42, 10, "#6b4a2e", WOODS)
    g += rect(cx - 15, cy - 2, 13, 9, "#f7c35a", sw=1)  # the window
    for i in range(3):
        g += p([(cx + 3 + i * 4.5, cy - 4), (cx + 7 + i * 4.5, cy - 4), (cx + 7 + i * 4.5, cy + 4), (cx + 3 + i * 4.5, cy + 4)], INDIGO, sw=.7)
    g += f'<path d="M{cx - 6} {cy + 17} q2 -3 0 -5 M{cx - 3} {cy + 17} q2 -3 0 -5" fill="none" stroke="{INK}" stroke-width=".8" opacity=".6"/>'
    g += rect(cx - 9, cy + 15, 7, 4, WARM, sw=.8, rx=1)  # a cup
    return g


def maisons(cx, cy):
    g = ""
    for dx, dy, s in ((-11, 2, 1.0), (12, -3, .9)):
        x, y = cx + dx, cy + dy
        g += rect(x - 10 * s, y - 3, 20 * s, 14 * s, "#e6d2ae")
        g += p([(x - 13 * s, y - 2), (x + 13 * s, y - 2), (x, y - 13 * s)], COPPER, sw=1.1)
        g += rect(x - 3 * s, y + 4, 6 * s, 7 * s, "#f7c35a", sw=.8)
    g += lantern(cx - 1, cy + 6, .7, WARM)
    return g


def marche(cx, cy):
    g = ""
    for i, (dx, col) in enumerate(((-13, VER), (13, INDIGO))):
        x = cx + dx
        g += rect(x - 10, cy, 20, 10, WOOD, sw=1)
        g += p([(x - 12, cy), (x + 12, cy), (x + 10, cy - 8), (x - 10, cy - 8)], WARM, sw=1)
        g += "".join(f'<path d="M{x - 10 + k * 5} {cy - 8} L{x - 12 + k * 5.5} {cy} L{x - 9.5 + k * 5.5} {cy} L{x - 7.5 + k * 5} {cy - 8} Z" fill="{col}"/>' for k in range(4))
        for k in range(3):
            g += f'<circle cx="{x - 6 + k * 6}" cy="{cy + 3}" r="2" fill="{["#d8452c", "#e9a13b", "#7a9a4a"][(k + i) % 3]}" stroke="{INK}" stroke-width=".6"/>'
    return g


def gare(cx, cy):
    g = rect(cx - 24, cy + 2, 48, 6, STONE)  # the platform
    g += line(f"M{cx - 26} {cy + 12} H{cx + 26} M{cx - 26} {cy + 15} H{cx + 26}", c="#6b5a4a", w=1)
    g += "".join(line(f"M{cx - 24 + k * 6} {cy + 11} v5", c=WOODS, w=1) for k in range(9))
    g += rect(cx - 14, cy - 10, 28, 12, "#d8b98a") + roof(cx, cy - 18, 32, 8)
    g += line(f"M{cx + 18} {cy + 2} V{cy - 12}", w=1.2) + circ(cx + 18, cy - 14, 3.6, WARM, sw=1)
    g += line(f"M{cx + 18} {cy - 14} v-2 M{cx + 18} {cy - 14} h2", w=.7)
    return g


def terrain(cx, cy):
    g = f'<ellipse cx="{cx}" cy="{cy + 4}" rx="22" ry="10" fill="#b5c48b" stroke="{INK}" stroke-width="1"/>'
    g += circ(cx - 6, cy + 3, 3.4, WARM, sw=.9) + line(f"M{cx - 8.5} {cy + 2} l5 2", c=VER, w=.8)
    g += line(f"M{cx + 6} {cy + 12} Q{cx + 14} {cy - 10} {cx + 26} {cy - 14}", c=WOODS, w=1.4)
    g += f'<path d="M{cx + 26} {cy - 14} q4 10 1 18" fill="none" stroke="{INK}" stroke-width=".6"/>'
    return g


def boulier(cx, cy):
    g = rect(cx - 22, cy + 2, 44, 12, WOOD) + rect(cx - 18, cy - 12, 36, 13, "#6b4a2e", sw=1.1)
    g += line(f"M{cx - 18} {cy - 7} H{cx + 18}", c=INK, w=1)
    for k in range(7):
        x = cx - 15 + k * 5
        g += line(f"M{x} {cy - 11} V{cy}", c="#c9a27a", w=.7)
        g += f'<ellipse cx="{x}" cy="{cy - 9.5}" rx="1.9" ry="1.1" fill="{GOLD}" stroke="{INK}" stroke-width=".4"/>'
        for j in range(2):
            g += f'<ellipse cx="{x}" cy="{cy - 4 + j * 2.4 + (k % 2)}" rx="1.9" ry="1.1" fill="{GOLD}" stroke="{INK}" stroke-width=".4"/>'
    return g


def riviere(cx, cy):
    """A wooden bridge over the river, bamboo and reeds on the bank."""
    g = f'<path d="M{cx - 24} {cy + 8} Q{cx} {cy - 8} {cx + 24} {cy + 8}" fill="none" stroke="{INK}" stroke-width="6"/>'
    g += f'<path d="M{cx - 24} {cy + 8} Q{cx} {cy - 8} {cx + 24} {cy + 8}" fill="none" stroke="{VER}" stroke-width="4"/>'
    g += line(f"M{cx - 18} {cy + 3} v-7 M{cx - 6} {cy - 1} v-7 M{cx + 6} {cy - 1} v-7 M{cx + 18} {cy + 3} v-7", w=1)
    g += f'<path d="M{cx - 20} {cy - 3} Q{cx} {cy - 17} {cx + 20} {cy - 3}" fill="none" stroke="{INK}" stroke-width="1.2"/>'
    for dx in (-30, -26, 28):
        g += line(f"M{cx + dx} {cy + 14} V{cy - 18}", c="#5f8a4a", w=2)
        g += line(f"M{cx + dx} {cy - 6} l4 -3 M{cx + dx} {cy - 12} l-4 -3", c="#5f8a4a", w=1)
    return g


MOTIFS = {"atelier": atelier, "clocher": clocher, "teinturerie": teinturerie, "ecole": ecole, "place": place,
          "kissaten": kissaten, "maisons": maisons, "marche": marche, "gare": gare, "terrain": terrain,
          "boulier": boulier, "riviere": riviere}


def district_floor(cx, cy):
    """A paler clearing under each district's rings, so its lanterns read on it."""
    rx, ry = RINGS[-1]
    return (f'<ellipse cx="{cx}" cy="{cy + 2}" rx="{rx + 6}" ry="{ry + 5}" fill="{PATH}" opacity=".7"/>'
            f'<ellipse cx="{cx}" cy="{cy + 2}" rx="{rx + 6}" ry="{ry + 5}" fill="none" stroke="{PATHE}" stroke-width="1" stroke-dasharray="2 4"/>')


def trees(seed=11):
    """Round trees and a few stone lanterns in the gaps between the districts."""
    rnd = random.Random(seed)
    g = ""
    spots = [(132, 272), (258, 272), (132, 420), (258, 420), (12, 278), (378, 280), (12, 420), (378, 428),
             (132, 566), (258, 566), (16, 566), (128, 712), (24, 716), (250, 700), (372, 520)]
    for x, y in spots:
        if rnd.random() < .3:
            g += rect(x - 3, y - 10, 6, 10, STONE, sw=.9) + p([(x - 5, y - 10), (x + 5, y - 10), (x, y - 15)], STONE, sw=.9)
            g += f'<rect x="{x - 1.5}" y="{y - 8}" width="3" height="3" fill="#f7c35a"/>'
            continue
        r = rnd.uniform(6, 9)
        g += f'<ellipse cx="{x}" cy="{y + r * .8:.1f}" rx="{r:.1f}" ry="2.2" fill="{GRASSD}" opacity=".35"/>'
        g += line(f"M{x} {y + r * .8:.1f} V{y:.1f}", c=WOODS, w=1.6)
        g += circ(x, y - r * .4, r, rnd.choice(("#7fa565", "#6f9a5b", "#86ad6c")), sw=1)
        g += f'<circle cx="{x - r * .35:.1f}" cy="{y - r * .75:.1f}" r="{r * .35:.1f}" fill="#9cc283" opacity=".8"/>'
    return g


def scene():
    g = ground() + "".join(district_floor(x, y) for _, x, y in DISTRICTS)
    g += river() + paths() + tufts() + trees()
    g += shrine()
    for name, x, y in DISTRICTS:
        g += MOTIFS[name](x, y)
    return g


def layout():
    out = {"width": W, "height": H, "shrine": [195, 60], "rings": [list(r) for r in RINGS], "districts": {}}
    for name, x, y in DISTRICTS:
        out["districts"][name] = {"x": x, "y": y, "label": [x, y + RINGS[-1][1] + 13], "kon": [x - RINGS[-1][0] + 4, y + RINGS[-1][1] - 2]}
    # The secrets of the map (quartiers.md 5.5): the camphor tree's canopy, Suzu under the shrine's eave, a lantern
    # of the market's stall where Obaachan's little tanuki sleeps.
    out["secrets"] = {"camphor": [195, 330, 16], "suzu": [195, 52, 10], "tanuki": [182, 490, 8]}
    return out


if __name__ == "__main__":
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
           f'aria-label="Le village et le sanctuaire vus de haut">{scene()}</svg>\n')
    path = os.path.join(ART, "quartiers-bg.svg")
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
    with open(os.path.join(LIB, "quartiers-layout.json"), "w", encoding="utf-8") as f:
        json.dump(layout(), f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(path, os.path.getsize(path))

"""Le monde d'Akane: the shrine zone's ground and props, drawn in code at the line of kit.py.

Run: cd tools/art/monde && python3 build.py          (--no-raster: the SVGs and art.json only, no atlas)

Writes, deterministically (git status stays clean when nothing changed):
- frontend/public/monde/<zone>-sol-<season>.svg: the ground of each zone, one per season, from the zone's grid
  (backend/content/monde/zones/<zone>.json): grass, raked gravel, paving, stone steps, the stream, the plank
  bridge, the wood's edge. 32 world px per tile, drawn in world px.
- frontend/public/monde/<art>.svg and <art>-<season>.svg (for the seasonal ones): the props, drawn in art units
  (4 per world px) and written with their world size as width and height, so PixiJS rasterizes them at that size
  times its resolution.
- frontend/public/monde/maison@2x.webp|json and maison@3x.webp|json (PR 3): the house's room, its window's views
  and every object one puts in it (maison.py, objets.py), rasterized by Chrome and packed into WebP atlases with
  PixiJS's sprite sheet JSON (atlas.py); the engine takes @2x on a phone with 4 GB or less, @3x otherwise.
- frontend/public/monde/lisiere-<season>.svg: the wood beyond the map, one seamless tile per season (lisiere.py),
  drawn by the engine around an outdoor zone on a screen in landscape.
- backend/content/monde/art.json: each art's world size, ground anchor (the point that stands on the prop's
  position), seasons, wind sway (degrees), and light points (lit in the evening and at night). The backend checks
  the zones' `art` against it and sends it to the app with the zone.

Lighting by hour is done in the engine (tint and halos), never here: one drawing under every light.
Design: docs/superpowers/specs/2026-12-05-monde.md (sections 3 and 10).
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

import kit  # noqa: E402
from kit import INK  # noqa: E402

ROOT = os.path.join(HERE, "..", "..", "..")
OUT = os.path.join(ROOT, "frontend", "public", "monde")
ZONES = os.path.join(ROOT, "backend", "content", "monde", "zones")
META = os.path.join(ROOT, "backend", "content", "monde", "art.json")

A = 4  # art units per world px
T = 32  # world px per tile
SW = 4.2  # prop outline, in art units (about one world px)
SEASONS = ("printemps", "ete", "automne", "hiver")

PAPER = "#f3ead8"
VER, VERD, VERL = "#c63a22", "#9e2c18", "#ec6a3e"
STONE, STONES, STONEL, STONEH = "#b3ab9e", "#8f877a", "#d3cab9", "#ecd2ae"
WOOD, WOODD, WOODL = "#8a5f3c", "#6b4a2e", "#b07c50"
SNOW, SNOWS = "#f7f9fb", "#d6dfe8"
GOLD, GOLDD = "#e8b23a", "#b8841f"
ROOF, ROOFD, ROOFL = "#3d4a6a", "#2a3550", "#5a6a8e"


def f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def poly(pts, fill, sw=SW, stroke=True, extra=""):
    d = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in pts) + " Z"
    st = f' stroke="{INK}" stroke-width="{f(sw)}" stroke-linejoin="round"' if stroke else ""
    return f'<path d="{d}" fill="{fill}"{st}{extra}/>'


def rect(x, y, w, h, fill, sw=SW, stroke=True, rx=0, extra=""):
    st = f' stroke="{INK}" stroke-width="{f(sw)}" stroke-linejoin="round"' if stroke else ""
    r = f' rx="{f(rx)}"' if rx else ""
    return f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}"{r} fill="{fill}"{st}{extra}/>'


def path(d, fill="none", sw=SW, stroke=INK, extra=""):
    st = f' stroke="{stroke}" stroke-width="{f(sw)}" stroke-linejoin="round" stroke-linecap="round"' if stroke else ""
    return f'<path d="{d}" fill="{fill}"{st}{extra}/>'


def ellipse(cx, cy, rx, ry, fill, sw=SW, stroke=True, extra=""):
    st = f' stroke="{INK}" stroke-width="{f(sw)}"' if stroke else ""
    return f'<ellipse cx="{f(cx)}" cy="{f(cy)}" rx="{f(rx)}" ry="{f(ry)}" fill="{fill}"{st}{extra}/>'


def shadow(cx, cy, rx, ry, op=".18"):
    return f'<ellipse cx="{f(cx)}" cy="{f(cy)}" rx="{f(rx)}" ry="{f(ry)}" fill="{INK}" opacity="{op}"/>'


def lit_rect(x, y, w, h, fill, shade, light, sw=SW):
    """A block lit from the top left: its body, a shaded right side, a light strip on the left (kit's rim)."""
    return (rect(x, y, w, h, fill, sw=sw)
            + rect(x + w * .72, y + sw / 2, w * .28 - sw / 2, h - sw, shade, stroke=False)
            + rect(x + sw * .6, y + sw * .6, max(1, w * .14), h - sw * 1.2, light, stroke=False, extra=' opacity=".75"'))


def svg(inner, w_px, h_px, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {f(w_px * A)} {f(h_px * A)}" width="{f(w_px)}" '
            f'height="{f(h_px)}" role="img" aria-label="{label}">{inner}</svg>\n')


# ---------------------------------------------------------------- props

def torii(w_px, h_px, main, season):
    """A torii seen from the front: two vermilion pillars on black feet, the lower beam (nuki), the curved top
    (kasagi, black above vermilion), and on the great one the plaque 稲荷 in gold."""
    from glyph import text_path

    W, H = w_px * A, h_px * A
    cx = W / 2
    px = (48 * A)  # pillar centres at +-48 world px: the middle of tiles 6 and 9
    pw = 46 if main else 40
    top = 70 if main else 64
    o = shadow(cx - px, H - 10, 44, 12) + shadow(cx + px, H - 10, 44, 12)
    for side in (-1, 1):
        x = cx + side * px - pw / 2
        o += lit_rect(x, top + 30, pw, H - top - 52, VER, VERD, VERL)
        o += rect(x - 5, H - 46, pw + 10, 36, "#2a2a3a")
        o += rect(x + pw * .7, H - 44, pw * .3, 32, "#14141e", stroke=False)
    # the nuki goes through the pillars
    ny = top + (110 if main else 96)
    o += rect(cx - px - pw / 2 - 34, ny, 2 * px + pw + 68, 30, VER)
    o += rect(cx - px - pw / 2 - 32, ny + 21, 2 * px + pw + 64, 7, VERD, stroke=False)
    o += rect(cx - px - pw / 2 - 26, ny + 4, 2 * px + pw + 30, 5, VERL, stroke=False, extra=' opacity=".7"')
    # shimaki and kasagi, curving up at the ends
    L, R = 12, W - 12
    sh = f"M{f(L + 14)} {top + 34} Q{f(cx)} {top + 18} {f(R - 14)} {top + 34} L{f(R - 18)} {top + 56} Q{f(cx)} {top + 42} {f(L + 18)} {top + 56} Z"
    o += path(sh, VER)
    o += path(f"M{f(L + 30)} {top + 46} Q{f(cx)} {top + 32} {f(R - 30)} {top + 46}", sw=6, stroke=VERL, extra=' opacity=".7"')
    ks = f"M{f(L)} {top + 4} Q{f(cx)} {top - 22} {f(R)} {top + 4} L{f(R - 8)} {top + 30} Q{f(cx)} {top + 6} {f(L + 8)} {top + 30} Z"
    o += path(ks, "#2a2a3a")
    o += path(f"M{f(L + 24)} {top + 8} Q{f(cx)} {top - 14} {f(R - 24)} {top + 8}", sw=4, stroke="#5a5468")
    if season == "hiver":
        o += path(f"M{f(L - 2)} {top + 6} Q{f(L + 8)} {top - 10} {f(L + 30)} {top - 10} Q{f(cx)} {top - 34} {f(R - 30)} {top - 10} "
                  f"Q{f(R - 8)} {top - 10} {f(R + 2)} {top + 6} Q{f(cx)} {top - 14} {f(L - 2)} {top + 6} Z", SNOW, sw=3)
        o += path(f"M{f(cx - px - pw / 2 - 30)} {ny + 2} Q{f(cx)} {ny - 10} {f(cx + px + pw / 2 + 30)} {ny + 2} Z", SNOW, sw=2.5)
    # gakuzuka (the post between the beams) and the plaque
    o += rect(cx - 18, top + 50, 36, ny - top - 50, VER)
    if main:
        o += rect(cx - 30, top + 46, 60, 92, "#1d2a4a")
        o += f'<rect x="{f(cx - 24)}" y="{top + 52}" width="48" height="80" fill="none" stroke="{GOLD}" stroke-width="3"/>'
        o += text_path("稲", cx, top + 88, 34, fill=GOLD) + text_path("荷", cx, top + 124, 34, fill=GOLD)
        # shide hanging from the nuki
        for sx in (-50, 0, 50):
            x0 = cx + sx - 6
            y0 = ny + 30
            o += poly([(x0, y0), (x0 + 12, y0), (x0 + 12, y0 + 12), (x0 + 20, y0 + 12), (x0 + 20, y0 + 26),
                       (x0 + 10, y0 + 26), (x0 + 10, y0 + 40), (x0 + 2, y0 + 40), (x0 + 2, y0 + 26), (x0 - 4, y0 + 26),
                       (x0 - 4, y0 + 12), (x0, y0 + 12)], "#fffaf0", sw=2.4)
    return o


def honden(season):
    """The shrine hall: stone base and steps, vermilion pillars, white walls with lattice doors, the great roof,
    the shimenawa rope with shide, two paper lanterns, the offering box, and Suzu, the golden bell, cracked."""
    from glyph import text_path

    W, H = 256 * A, 160 * A
    cx = W / 2
    o = shadow(cx, H - 18, 470, 24, ".2")
    # stone platform and steps
    o += lit_rect(70, 520, W - 140, 74, STONE, STONES, STONEL)
    for i, (w, y) in enumerate(((190, 590), (230, 606), (270, 622))):
        o += rect(cx - w / 2, y, w, 18, STONEL if i % 2 == 0 else STONE, sw=3)
    # walls and doors
    o += rect(120, 330, W - 240, 194, PAPER)
    for bx in (160, 300, 440, 584, 724):
        o += rect(bx, 360, 120, 156, "#6b4a2e", sw=3)
        for gx in range(1, 4):
            o += path(f"M{bx + gx * 30} 362 V514", sw=2.2, stroke="#3a2a1c")
        for gy in range(1, 5):
            o += path(f"M{bx + 2} {360 + gy * 31} H{bx + 118}", sw=2.2, stroke="#3a2a1c")
        o += rect(bx + 6, 366, 108, 4, "#9a7050", stroke=False)
    # pillars
    for x in (112, 282, 422, 566, 706, 868):
        o += lit_rect(x, 318, 40, 210, VER, VERD, VERL)
    o += rect(96, 312, W - 192, 30, VER)
    o += rect(100, 334, W - 200, 6, VERD, stroke=False)
    # the great roof
    roof = (f"M10 336 Q120 318 190 250 Q300 120 {f(cx)} 70 Q{f(W - 300)} 120 {f(W - 190)} 250 Q{f(W - 120)} 318 {f(W - 10)} 336 "
            f"L{f(W - 30)} 320 Q{f(cx)} 300 30 320 Z")
    o += path(roof, ROOF)
    for i in range(1, 18):
        x = 40 + i * (W - 80) / 18
        y0 = 70 + abs(x - cx) / cx * 230 + 26
        o += path(f"M{f(x)} {f(y0)} Q{f(x + (x - cx) * .04)} {f(y0 + 90)} {f(x + (x - cx) * .08)} {f(min(318, y0 + 200))}",
                  sw=2.4, stroke=ROOFD)
    o += path(f"M40 326 Q{f(cx)} 304 {f(W - 40)} 326", sw=7, stroke=ROOFL, extra=' opacity=".8"')
    o += path(f"M200 250 Q300 132 {f(cx)} 86", sw=6, stroke=ROOFL, extra=' opacity=".6"')
    # ridge with gold ends
    o += path(f"M{f(cx - 190)} 96 Q{f(cx)} 52 {f(cx + 190)} 96 L{f(cx + 186)} 112 Q{f(cx)} 70 {f(cx - 186)} 112 Z", ROOFD)
    for sx in (-1, 1):
        o += ellipse(cx + sx * 192, 100, 16, 14, GOLD, sw=3)
    if season == "hiver":
        o += path(f"M14 330 Q120 310 186 246 Q300 112 {f(cx)} 62 Q{f(W - 300)} 112 {f(W - 186)} 246 Q{f(W - 120)} 310 {f(W - 14)} 330 "
                  f"Q{f(W - 150)} 300 {f(W - 220)} 250 Q{f(W - 330)} 150 {f(cx)} 110 Q330 150 220 250 Q150 300 14 330 Z", SNOW, sw=3)
        for x in range(60, W - 40, 70):
            y = 330 - abs(x - cx) / cx * 4
            o += path(f"M{x} {f(y)} l5 18 l5 -18 Z", "#e6eef4", sw=1.6)
    # front gable (karahafu) over the steps
    kg = f"M{f(cx - 170)} 330 Q{f(cx - 120)} 330 {f(cx - 70)} 290 Q{f(cx)} 236 {f(cx + 70)} 290 Q{f(cx + 120)} 330 {f(cx + 170)} 330 Z"
    o += path(kg, ROOF)
    o += path(f"M{f(cx - 150)} 326 Q{f(cx - 110)} 322 {f(cx - 66)} 286 Q{f(cx)} 244 {f(cx + 66)} 286", sw=5, stroke=ROOFL, extra=' opacity=".7"')
    o += rect(cx - 64, 300, 128, 22, GOLD, sw=3)
    o += text_path("稲荷", cx, 318, 20, fill="#1d2a4a")
    # shimenawa, sagging, with shide
    o += path(f"M150 370 Q{f(cx)} 420 {f(W - 150)} 370", sw=20, stroke=INK)
    o += path(f"M150 370 Q{f(cx)} 420 {f(W - 150)} 370", sw=13, stroke="#d9c08a")
    for i in range(16):
        t = (i + .5) / 16
        x = 150 + t * (W - 300)
        y = 370 + 4 * 50 * t * (1 - t)
        o += path(f"M{f(x)} {f(y - 5)} l10 9", sw=2.4, stroke="#a88c55")
    for sx in (-250, -90, 90, 250):
        x0 = cx + sx
        y0 = 370 + 4 * 50 * ((x0 - 150) / (W - 300)) * (1 - (x0 - 150) / (W - 300)) + 4
        o += poly([(x0, y0), (x0 + 12, y0), (x0 + 12, y0 + 12), (x0 + 20, y0 + 12), (x0 + 20, y0 + 26), (x0 + 10, y0 + 26),
                   (x0 + 10, y0 + 40), (x0 + 2, y0 + 40), (x0 + 2, y0 + 26), (x0 - 4, y0 + 26), (x0 - 4, y0 + 12), (x0, y0 + 12)],
                  "#fffaf0", sw=2.4)
    # two paper lanterns (lit at night by the engine)
    for lx in (206, W - 206):
        o += path(f"M{lx} 342 V376", sw=3)
        o += ellipse(lx, 418, 34, 44, VER)
        o += path(f"M{lx - 30} 404 Q{lx} 412 {lx + 30} 404 M{lx - 33} 424 Q{lx} 432 {lx + 33} 424 M{lx - 28} 444 Q{lx} 450 {lx + 28} 444",
                  sw=2, stroke=VERD)
        o += ellipse(lx - 12, 404, 7, 16, VERL, stroke=False, extra=' opacity=".6"')
        o += rect(lx - 18, 372, 36, 10, "#2a2a3a", sw=3) + rect(lx - 18, 456, 36, 10, "#2a2a3a", sw=3)
    # offering box
    o += lit_rect(cx - 86, 512, 172, 66, WOOD, WOODD, WOODL)
    for i in range(9):
        o += path(f"M{f(cx - 78 + i * 19.5)} 516 V540", sw=3, stroke="#3a2a1c")
    o += rect(cx - 86, 540, 172, 8, WOODD, sw=2.5)
    # Suzu: the rope (red and white) and the golden bell with its crack
    o += path(f"M{f(cx)} 340 V378", sw=5)
    o += ellipse(cx, 420, 40, 38, GOLD)
    o += ellipse(cx - 12, 406, 11, 9, "#f7d77a", stroke=False)
    o += path(f"M{f(cx - 34)} 428 H{f(cx + 34)}", sw=3, stroke=GOLDD)
    o += path(f"M{f(cx - 16)} 444 Q{f(cx)} 452 {f(cx + 16)} 444", sw=3)
    o += path(f"M{f(cx + 10)} 386 l-8 12 l9 6 l-10 14 l7 8", sw=3.2)  # the crack
    o += path(f"M{f(cx)} 456 C{f(cx + 4)} 480 {f(cx - 4)} 500 {f(cx)} 518", sw=15, stroke=INK)
    o += path(f"M{f(cx)} 456 C{f(cx + 4)} 480 {f(cx - 4)} 500 {f(cx)} 518", sw=10, stroke="#fffaf0")
    o += path(f"M{f(cx)} 456 C{f(cx + 4)} 480 {f(cx - 4)} 500 {f(cx)} 518", sw=10, stroke=VER, extra=' stroke-dasharray="7 7"')
    return o


def toro(season):
    """A stone lantern (b3.toro, the shrine's own), smaller."""
    import b3

    s = 1.3
    o = shadow(72, 250, 56, 10)
    o += f'<g transform="translate(72 252) scale({s})">{b3.toro(0, 0, False)}</g>'
    if season == "hiver":
        y = 252 - 150 * s
        o += path(f"M{f(72 - 58 * s)} {f(y + 6)} Q{f(72 - 30 * s)} {f(y - 14 * s)} {f(72)} {f(y - 24 * s)} Q{f(72 + 30 * s)} {f(y - 14 * s)} "
                  f"{f(72 + 58 * s)} {f(y + 6)} Q{f(72)} {f(y - 4)} {f(72 - 58 * s)} {f(y + 6)} Z", SNOW, sw=2.6)
    return o


def kitsune(season):
    """A stone fox on its pedestal, red bib (yodarekake): Kon's statue from the Home shrine."""
    import b3  # noqa: F401  sets nothing global once imported; kit.LIGHT is set here

    SK = dict(O="#b3ab9e", OS="#8f877a", C="#cfc8bb", CS="#b8b0a2", D="#7d766b", IE="#8f877a", B="#000")
    o = shadow(96, 248, 84, 10)
    o += lit_rect(24, 178, 144, 70, "#a39b8c", STONES, STONEL)
    o += rect(14, 168, 164, 18, STONEL)
    kit.LIGHT = dict(lx=-1, ly=-.25, col="#f3dcc0", op=.8, k=5)
    statue = kit.kon("ks", "C", False, SK, True)
    kit.LIGHT = None
    statue = statue.replace('class="tl"', "").replace('class="br"', "").replace('class="ea"', "").replace('class="hd"', "")
    o += f'<g transform="translate(18 0) scale(.78)">{statue}</g>'
    if season == "hiver":
        o += path("M14 170 Q96 150 178 170 Q170 160 96 156 Q22 160 14 170 Z", SNOW, sw=2.4)
        o += path("M62 44 Q96 26 130 44 Q118 36 96 34 Q74 36 62 44 Z", SNOW, sw=2)
    return o


def sugi(season):
    """A cedar (b3.cedar), snowy in winter."""
    import b3

    lit = SNOW if season == "hiver" else "#4f7556"
    o = shadow(200, 742, 140, 22, ".2")
    o += b3.cedar(200, 700, 640, 180, lit, "#2f4a3a").replace('stroke-width="2.6"', 'stroke-width="4"')
    return o


LEAVES = {
    "printemps": ["#f4b6c2", "#f7c9d2", "#ee9fb0", "#f9dbe2", "#e98aa0"],
    "ete": ["#5f8f4e", "#77a45a", "#4f7d43", "#8db86a", "#6a9a52"],
    "automne": ["#c63a22", "#e2632f", "#d9532a", "#b8301c", "#e98a3a"],
}


def star_leaf(x, y, s, rot, col, sw=2.6):
    pts = []
    for i in range(10):
        a = math.radians(-90 + i * 36)
        r = s if i % 2 == 0 else s * .45
        pts.append((x + r * math.cos(a), y + r * math.sin(a)))
    return f'<g transform="rotate({f(rot)} {f(x)} {f(y)})">' + poly(pts, col, sw=sw) + "</g>"


def momiji(season):
    """A maple: a forked trunk and a round crown of star leaves (pink in spring, green in summer, red in autumn,
    bare and snowy in winter)."""
    W, H = 96 * A, 112 * A
    rnd = random.Random(7)
    cx = W / 2
    o = shadow(cx, H - 14, 120, 18, ".2")
    trunk = f"M{f(cx - 18)} {H - 16} C{f(cx - 14)} {H - 120} {f(cx - 30)} {H - 190} {f(cx - 90)} {H - 260} " \
            f"L{f(cx - 76)} {H - 272} C{f(cx - 30)} {H - 230} {f(cx - 6)} {H - 210} {f(cx + 2)} {H - 250} " \
            f"C{f(cx + 8)} {H - 300} {f(cx + 40)} {H - 320} {f(cx + 92)} {H - 330} L{f(cx + 96)} {H - 314} " \
            f"C{f(cx + 50)} {H - 300} {f(cx + 22)} {H - 260} {f(cx + 20)} {H - 190} C{f(cx + 18)} {H - 120} {f(cx + 20)} {H - 60} {f(cx + 22)} {H - 16} Z"
    if season != "hiver":
        o += path(trunk, "#5a3a28")
        o += ellipse(cx, H - 300, 168, 118, "#00000000", stroke=False)
        cols = LEAVES[season]
        dark = {"printemps": "#d98a9e", "ete": "#3f6a36", "automne": "#9e2c18"}[season]
        o += path(f"M{f(cx - 170)} {H - 280} C{f(cx - 190)} {H - 380} {f(cx - 90)} {H - 440} {f(cx)} {H - 430} "
                  f"C{f(cx + 110)} {H - 440} {f(cx + 190)} {H - 380} {f(cx + 166)} {H - 270} C{f(cx + 140)} {H - 200} {f(cx - 140)} {H - 196} "
                  f"{f(cx - 170)} {H - 280} Z", dark)
        for _ in range(70):
            a = rnd.uniform(0, 2 * math.pi)
            r = math.sqrt(rnd.random())
            x = cx + math.cos(a) * r * 150
            y = H - 320 + math.sin(a) * r * 100
            o += star_leaf(x, y, rnd.uniform(13, 19), rnd.uniform(-30, 30), cols[rnd.randrange(5)], sw=2.2)
    else:
        # bare branches, fine twigs, snow resting on top
        o += path(trunk, "#5a3a28")
        twigs = []
        for (x0, y0, a0, l0) in ((cx - 84, H - 264, -120, 120), (cx - 60, H - 250, -80, 130), (cx + 92, H - 324, -60, 110),
                                 (cx + 58, H - 316, -100, 120), (cx + 6, H - 250, -92, 170), (cx - 30, H - 220, -140, 90),
                                 (cx + 30, H - 230, -40, 100)):
            stack = [(x0, y0, a0, l0, 10)]
            while stack:
                x, y, a, l, w = stack.pop()
                x2, y2 = x + l * math.cos(math.radians(a)), y + l * math.sin(math.radians(a))
                # Shortened until the twig and its stroke stay inside the drawing (no branch cut at the edge).
                while l > 8 and not (w + 8 < x2 < W - w - 8 and w + 8 < y2):
                    l *= .85
                    x2, y2 = x + l * math.cos(math.radians(a)), y + l * math.sin(math.radians(a))
                twigs.append((x, y, x2, y2, w))
                if l > 34:
                    stack.append((x2, y2, a - rnd.uniform(18, 34), l * .62, w * .62))
                    stack.append((x2, y2, a + rnd.uniform(18, 34), l * .62, w * .62))
        for x, y, x2, y2, w in twigs:
            o += path(f"M{f(x)} {f(y)} L{f(x2)} {f(y2)}", sw=w + 4)
        for x, y, x2, y2, w in twigs:
            o += path(f"M{f(x)} {f(y)} L{f(x2)} {f(y2)}", sw=w, stroke="#5a3a28")
        for x, y, x2, y2, w in twigs:
            if w > 3:
                o += path(f"M{f(x)} {f(y - w * .5)} L{f(x2)} {f(y2 - w * .5)}", sw=max(2, w * .55), stroke=SNOW)
    return o


def bambou(season):
    """A clump of bamboo: green stalks with nodes and leaf sprays (b3.sasa), snow on the leaves in winter."""
    import b3

    W, H = 64 * A, 128 * A
    rnd = random.Random(11)
    o = shadow(W / 2, H - 12, 100, 14, ".2")
    stalks = [(70, -3, 470), (104, 2, 500), (138, -1, 440), (170, 3, 480), (196, 1, 400)]
    for x, lean, h in stalks:
        top = H - 14 - h
        d = f"M{x} {H - 14} L{x + lean * 10} {top}"
        o += path(d, sw=22) + path(d, sw=15, stroke="#7fa35a") + path(f"M{x - 3} {H - 18} L{x + lean * 10 - 3} {top + 6}", sw=4, stroke="#a8c97e")
        for k in range(1, 7):
            yy = H - 14 - k * h / 7
            xx = x + lean * 10 * k / 7
            o += path(f"M{f(xx - 9)} {f(yy)} H{f(xx + 9)}", sw=3.4)
    leaf_col = ["#4f7556", "#3f5e48", "#5f8a5a"]
    for x, lean, h in stalks:
        for k in range(2, 6):
            yy = H - 14 - k * h / 6
            xx = x + lean * 10 * k / 6
            for _ in range(2):
                ang = rnd.choice((-150, -30, -160, -20)) + rnd.uniform(-12, 12)
                o += b3.sasa(xx, yy, rnd.uniform(56, 84), ang, leaf_col[rnd.randrange(3)]).replace('stroke-width="2.6"', 'stroke-width="3"')
    if season == "hiver":
        for x, lean, h in stalks:
            for k in (3, 5):
                yy = H - 14 - k * h / 6
                xx = x + lean * 10 * k / 6
                o += ellipse(xx - 18, yy - 6, 16, 6, SNOW, sw=2)
    return o


def buisson(season):
    """A round azalea bush (tsutsuji): pink flowers in spring, green in summer, red in autumn, snow in winter."""
    W, H = 40 * A, 30 * A
    rnd = random.Random(3)
    base = {"printemps": "#5f8f4e", "ete": "#4f7d43", "automne": "#b8401f", "hiver": "#3f5e48"}[season]
    light = {"printemps": "#7fa86a", "ete": "#6a9a52", "automne": "#d9653a", "hiver": "#4f7556"}[season]
    o = shadow(W / 2, H - 8, 70, 10, ".2")
    bumps = [(30, 74, 30), (58, 54, 36), (92, 48, 38), (124, 62, 32), (138, 84, 22), (80, 82, 46), (24, 92, 20)]
    o += "".join(f'<circle cx="{x}" cy="{y}" r="{r + 2.1}" fill="{INK}"/>' for x, y, r in bumps)
    o += "".join(f'<circle cx="{x}" cy="{y}" r="{r - 2}" fill="{base}"/>' for x, y, r in bumps)
    o += "".join(f'<circle cx="{x - r * .3}" cy="{y - r * .35}" r="{r * .45}" fill="{light}"/>' for x, y, r in bumps[:4])
    if season == "printemps":
        for _ in range(14):
            x, y = rnd.uniform(16, 144), rnd.uniform(26, 100)
            o += f'<circle cx="{f(x)}" cy="{f(y)}" r="5.5" fill="#f29ab4" stroke="{INK}" stroke-width="1.6"/>'
    if season == "hiver":
        o += path("M8 76 Q20 40 56 26 Q94 12 126 34 Q150 50 152 74 Q140 58 120 54 Q96 40 70 44 Q40 48 8 76 Z", SNOW, sw=2.4)
    return o


def roseaux(season):
    """Reeds by the stream (they sway)."""
    W, H = 24 * A, 36 * A
    col = {"printemps": "#7fa35a", "ete": "#6a9a52", "automne": "#b89a4a", "hiver": "#a8a08a"}[season]
    o = shadow(W / 2, H - 6, 34, 6, ".16")
    for i, (x, h, b) in enumerate(((28, 110, -10), (44, 132, 4), (58, 120, 12), (70, 96, 18), (36, 84, -18))):
        o += path(f"M{x} {H - 8} Q{x + b * .4} {H - 8 - h * .6} {x + b} {H - 8 - h}", sw=7) + \
            path(f"M{x} {H - 8} Q{x + b * .4} {H - 8 - h * .6} {x + b} {H - 8 - h}", sw=3.6, stroke=col)
        if i in (1, 2):
            o += ellipse(x + b, H - 8 - h + 4, 5, 14, "#7a5a3a", sw=2.2)
    return o


def lanterne(season):
    """A wooden post with a red paper lantern (lit at night)."""
    W, H = 20 * A, 58 * A
    o = shadow(W / 2, H - 6, 26, 6)
    o += lit_rect(W / 2 - 6, 40, 12, H - 46, WOOD, WOODD, WOODL, sw=3.4)
    o += rect(W / 2 - 22, 34, 44, 10, WOODD, sw=3.4)
    o += path(f"M{W / 2 + 14} 44 V58", sw=2.6)
    o += ellipse(W / 2 + 14, 84, 16, 24, VER, sw=3.4)
    o += path(f"M{W / 2 + 1} 76 Q{W / 2 + 14} 80 {W / 2 + 27} 76 M{W / 2} 90 Q{W / 2 + 14} 94 {W / 2 + 28} 90", sw=1.8, stroke=VERD)
    o += rect(W / 2 + 5, 58, 18, 6, "#2a2a3a", sw=2.4) + rect(W / 2 + 5, 104, 18, 6, "#2a2a3a", sw=2.4)
    if season == "hiver":
        o += path(f"M{W / 2 - 24} 36 Q{W / 2} 22 {W / 2 + 24} 36 Z", SNOW, sw=2)
    return o


def chozuya(season):
    """The water basin: a stone block, water, two bamboo ladles."""
    W, H = 48 * A, 36 * A
    o = shadow(W / 2, H - 10, 84, 12)
    o += poly([(26, 54), (166, 54), (156, 132), (36, 132)], STONE)
    o += poly([(30, 58), (60, 58), (56, 128), (40, 128)], STONEL, stroke=False, extra=' opacity=".7"')
    o += poly([(130, 58), (160, 58), (152, 128), (128, 128)], STONES, stroke=False)
    water = SNOWS if season == "hiver" else "#7fb0c4"
    o += ellipse(96, 54, 70, 18, water)
    o += path("M60 52 q16 -6 32 0 M100 58 q14 -5 28 0", sw=2.4, stroke="#d9eef4" if season != "hiver" else "#ffffff")
    for x0, ang in ((70, -8), (112, 6)):
        o += f'<g transform="rotate({ang} {x0} 40)">' + path(f"M{x0 - 40} 40 H{x0 + 30}", sw=8) + \
            path(f"M{x0 - 40} 40 H{x0 + 30}", sw=4, stroke="#c9b06a") + rect(x0 + 26, 28, 20, 22, "#d9c08a", sw=2.6) + "</g>"
    return o


def ema(season):
    """The ema rack: little wooden plaques with red strings (b3's, smaller)."""
    W, H = 48 * A, 44 * A
    o = shadow(W / 2, H - 8, 80, 10)
    for x in (24, 168):
        o += path(f"M{x} {H - 10} V40", sw=13) + path(f"M{x} {H - 12} V42", sw=7, stroke=WOODD)
    o += rect(10, 30, 172, 14, WOOD, sw=3.2)
    if season == "hiver":
        o += path("M8 32 Q96 18 184 32 Z", SNOW, sw=2.2)
    o += rect(16, 86, 160, 8, WOOD, sw=2.6)
    for i, x in enumerate(range(30, 166, 24)):
        y = 50 if i % 2 == 0 else 96
        o += poly([(x, y), (x + 20, y), (x + 20, y + 20), (x + 10, y + 26), (x, y + 20)], "#e3c697", sw=2.4)
        o += path(f"M{x + 5} {y + 11} h10", sw=2.2, stroke=VER)
    return o


def panneau(season):
    """The wooden sign at the foot of the path: むら (the village), with an arrow down."""
    from glyph import text_path

    W, H = 36 * A, 48 * A
    o = shadow(W / 2, H - 8, 50, 8)
    o += lit_rect(W / 2 - 8, 60, 16, H - 66, WOOD, WOODD, WOODL, sw=3.4)
    o += rect(14, 18, W - 28, 64, "#d9b98a", sw=3.6, rx=4)
    o += rect(20, 24, W - 40, 6, "#f0dcb4", stroke=False)
    o += text_path("むら", W / 2 - 10, 66, 34)
    o += path(f"M{W - 34} 40 V66 M{W - 42} 58 L{W - 34} 68 L{W - 26} 58", sw=4.2)
    if season == "hiver":
        o += path(f"M12 20 Q{W / 2} 6 {W - 12} 20 Z", SNOW, sw=2.2)
    return o


def kon_parts():
    """Kon as he sits by the path: body (eyes open, eyes closed) and the tail on its own, so the engine wags it.
    The avatar's Kon, with a vermilion neck cloth and the little bell Suzu gave him."""
    sys.path.insert(0, os.path.join(HERE, ".."))
    import avatars
    from cast2 import BND, BNDS

    def drawn(eyes):
        avatars.light()
        p = f"kon{eyes}"
        K = kit.KO
        from cast2 import bib
        front = bib(p, y=141, w=30, drop=34)
        front += (f'<circle cx="100" cy="166" r="7" fill="{GOLD}" stroke="{INK}" stroke-width="2.6"/>'
                  f'<path d="M95 167 H105" stroke="{GOLDD}" stroke-width="1.6"/><circle cx="97.5" cy="163.5" r="1.6" fill="#fff6d6"/>')
        for cx, fl in ((83, K["O"]), (117, K["OS"])):
            front += f'<ellipse cx="{cx}" cy="184" rx="10" ry="9" fill="{fl}" stroke="{INK}" stroke-width="3"/>'
            front += f'<path d="M{cx - 7.5} 187 Q{cx} 196 {cx + 7.5} 187 Q{cx} 190 {cx - 7.5} 187 Z" fill="{K["D"]}"/>'
        s = kit.kon(p, "A", False, pose=dict(paws=False, front=front, eyes=eyes, tailcls="KONTAIL"))
        kit.LIGHT = None
        return s.replace(f'fill="{BNDS}"', f'fill="{VERD}"').replace(f'fill="{BND}"', f'fill="{VER}"')

    def split(s):
        start = s.index('<g class="KONTAIL"')
        depth, i = 0, start
        while True:
            if s.startswith("<g", i):
                depth += 1
            elif s.startswith("</g>", i):
                depth -= 1
                if depth == 0:
                    end = i + 4
                    break
            i += 1
        tail = s[start:end].replace(' class="KONTAIL"', "")
        return s[:start] + s[end:], tail

    body, tail = split(drawn("open"))
    blink, _ = split(drawn("calm"))
    clean = lambda x: x.replace(' class="br"', "").replace(' class="bl"', "").replace(' class="ea"', "").replace(' class="hd"', "")
    return clean(body), clean(blink), clean(tail)


def kon_gold():
    """The gold rims of Kon's ears (variant A of kit.py: the same outlines), laid over him once 100 words are
    retained (bible-lore.md section 7). Nothing else: the engine draws it above the body."""
    left = "M58 76 C52 54 50 32 54 12 C70 22 84 36 92 54"
    right = kit.mirror(left)
    o = ""
    for d in (left, right):
        o += f'<path d="{d}" fill="none" stroke="{GOLDD}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
        o += f'<path d="{d}" fill="none" stroke="{GOLD}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
    return o


# id: (drawer, world w, world h, anchor in world px, seasonal, sway degrees, lights [x, y, radius])
PROPS = {
    "honden": (honden, 256, 160, (128, 156), True, 0, [[51.5, 104.5, 46], [204.5, 104.5, 46]]),
    "torii": (lambda s: torii(136, 150, True, s), 136, 150, (68, 147), True, 0, []),
    "torii-petit": (lambda s: torii(136, 124, False, s), 136, 124, (68, 121), True, 0, []),
    "toro": (toro, 36, 64, (18, 62), True, 0, [[18, 21.5, 40]]),
    "kitsune": (kitsune, 48, 64, (24, 61), True, 0, []),
    "sugi": (sugi, 100, 192, (50, 186), True, .6, []),
    "momiji": (momiji, 96, 112, (48, 108), True, 1.2, []),
    "bambou": (bambou, 64, 128, (32, 125), True, 1.8, []),
    "buisson": (buisson, 40, 30, (20, 28), True, 0, []),
    "roseaux": (roseaux, 24, 36, (12, 34), True, 3, []),
    "lanterne": (lanterne, 20, 58, (10, 56), True, 0, [[13.5, 21, 30]]),
    "chozuya": (chozuya, 48, 36, (24, 32), True, 0, []),
    "ema": (ema, 48, 44, (24, 41), True, 0, []),
    "panneau": (panneau, 36, 48, (18, 46), True, 0, []),
}
LABELS = {
    "honden": "Le sanctuaire d'Inari et Suzu, la clochette fendue", "torii": "Le grand torii vermillon",
    "torii-petit": "Un petit torii vermillon", "toro": "Une lanterne de pierre", "kitsune": "Un renard de pierre",
    "sugi": "Un cèdre", "momiji": "Un érable", "bambou": "Des bambous", "buisson": "Un buisson",
    "roseaux": "Des roseaux", "lanterne": "Une lanterne de papier", "chozuya": "La fontaine d'eau pure",
    "ema": "Les plaques ema", "panneau": "Le panneau むら",
}


# ---------------------------------------------------------------- ground

GROUND = {
    # material: (fill per season, edge)
    "herbe": {"printemps": "#93ac6e", "ete": "#86a75e", "automne": "#a3a266", "hiver": "#eef2f5"},
    "gravier": {"printemps": "#ddd3c0", "ete": "#ded4c0", "automne": "#d9cdb6", "hiver": "#f4f6f8"},
    "paves": {"printemps": "#c4bcae", "ete": "#c4bcae", "automne": "#bdb4a4", "hiver": "#c9c6c0"},
    "marches": {"printemps": "#d3cab9", "ete": "#d3cab9", "automne": "#cfc5b2", "hiver": "#dfe4ea"},
    "eau": {"printemps": "#6f9fb4", "ete": "#5f97ae", "automne": "#6a92a6", "hiver": "#5a7f96"},
    "planches": {"printemps": "#a5764c", "ete": "#a5764c", "automne": "#9a6b44", "hiver": "#9a7458"},
    "bois": {"printemps": "#4a6a4a", "ete": "#3f6a42", "automne": "#5a5a3a", "hiver": "#3f5a4a"},
    "terre": {"printemps": "#d2b68c", "ete": "#d0b388", "automne": "#c9aa80", "hiver": "#e9ecef"},
    "rails": {"printemps": "#8f877a", "ete": "#8f877a", "automne": "#8a8274", "hiver": "#c9cdd2"},
}
WALK = {"herbe", "gravier", "paves", "marches", "planches", "terre"}


class Grid:
    def __init__(self, zone):
        self.rows = zone["ground"]
        self.legend = zone["legend"]
        self.w, self.h = len(self.rows[0]), len(self.rows)

    def at(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.legend[self.rows[y][x]]
        return None

    def tiles(self, mat):
        for y in range(self.h):
            for x in range(self.w):
                if self.at(x, y) == mat:
                    yield x, y


def region(g, mat, fill, r=9, sw=1.3, edge=True, out_ok=True):
    """Fill the tiles of one material as one paper cut-out: convex corners rounded, an ink line on the border
    with other materials (none on the map's edge)."""
    body, line = [], []
    for x, y in g.tiles(mat):
        X, Y = x * T, y * T
        same = lambda dx, dy: g.at(x + dx, y + dy) == mat or (out_ok and g.at(x + dx, y + dy) is None)
        n, s, e, w = same(0, -1), same(0, 1), same(1, 0), same(-1, 0)
        rtl = 0 if (n or w) else r
        rtr = 0 if (n or e) else r
        rbr = 0 if (s or e) else r
        rbl = 0 if (s or w) else r
        d = (f"M{X + rtl} {Y} H{X + T - rtr} " + (f"Q{X + T} {Y} {X + T} {Y + rtr} " if rtr else "")
             + f"V{Y + T - rbr} " + (f"Q{X + T} {Y + T} {X + T - rbr} {Y + T} " if rbr else "")
             + f"H{X + rbl} " + (f"Q{X} {Y + T} {X} {Y + T - rbl} " if rbl else "")
             + f"V{Y + rtl} " + (f"Q{X} {Y} {X + rtl} {Y} " if rtl else "") + "Z")
        body.append(d)
        if not edge:
            continue
        border = lambda dx, dy: g.at(x + dx, y + dy) not in (mat, None)
        if border(0, -1):
            line.append(f"M{X + rtl} {Y} H{X + T - rtr}")
        if border(0, 1):
            line.append(f"M{X + rbl} {Y + T} H{X + T - rbr}")
        if border(1, 0):
            line.append(f"M{X + T} {Y + rtr} V{Y + T - rbr}")
        if border(-1, 0):
            line.append(f"M{X} {Y + rtl} V{Y + T - rbl}")
        for rr, d2 in ((rtl, f"M{X} {Y + rtl} Q{X} {Y} {X + rtl} {Y}"), (rtr, f"M{X + T - rtr} {Y} Q{X + T} {Y} {X + T} {Y + rtr}"),
                       (rbr, f"M{X + T} {Y + T - rbr} Q{X + T} {Y + T} {X + T - rbr} {Y + T}"), (rbl, f"M{X + rbl} {Y + T} Q{X} {Y + T} {X} {Y + T - rbl}")):
            if rr:
                line.append(d2)
    out = f'<path d="{" ".join(body)}" fill="{fill}"/>'
    if line:
        out += f'<path d="{" ".join(line)}" fill="none" stroke="{INK}" stroke-width="{sw}" stroke-linecap="round"/>'
    return out


def ground(zone, season):
    g = Grid(zone)
    W, H = g.w * T, g.h * T
    rnd = random.Random(f"{zone['id']}-{season}")
    C = {m: GROUND[m][season] for m in GROUND}
    winter = season == "hiver"
    o = [f'<rect width="{W}" height="{H}" fill="{C["herbe"]}"/>']
    # grass: tufts, little flowers, fallen leaves or petals; snow: soft blue hollows
    tufts = 3 if g.w * g.h <= 800 else 1  # a big zone keeps its file light: fewer tufts per tile
    for x, y in g.tiles("herbe"):
        for _ in range(tufts):
            px, py = x * T + rnd.uniform(4, 28), y * T + rnd.uniform(6, 28)
            if winter:
                if rnd.random() < .5:
                    o.append(f'<ellipse cx="{f(px)}" cy="{f(py)}" rx="{f(rnd.uniform(4, 9))}" ry="2" fill="{SNOWS}" opacity=".7"/>')
                elif rnd.random() < .3:
                    o.append(path(f"M{f(px)} {f(py)} l-1 -4 M{f(px + 2)} {f(py)} l0 -5 M{f(px + 4)} {f(py)} l1 -4", sw=1, stroke="#6c8452"))
            else:
                c = {"printemps": "#6c8a52", "ete": "#5f7f46", "automne": "#7f7f4a"}[season]
                o.append(path(f"M{f(px)} {f(py)} l-1.4 -4 M{f(px + 2.4)} {f(py)} l.2 -5 M{f(px + 4.6)} {f(py)} l1.6 -3.6", sw=1.1, stroke=c))
        roll = rnd.random()
        px, py = x * T + rnd.uniform(6, 26), y * T + rnd.uniform(6, 26)
        if season == "printemps" and roll < .35:
            o.append(f'<circle cx="{f(px)}" cy="{f(py)}" r="1.9" fill="#f7c9d2" stroke="{INK}" stroke-width=".5"/>')
        elif season == "ete" and roll < .2:
            o.append(f'<circle cx="{f(px)}" cy="{f(py)}" r="1.6" fill="#fff3c4" stroke="{INK}" stroke-width=".5"/>')
        elif season == "automne" and roll < .45:
            o.append(star_leaf(px, py, 3.2, rnd.uniform(0, 70), rnd.choice(LEAVES["automne"]), sw=.6))
    # the wood's edge: a dark floor, round shrubs overlapping the border
    o.append(region(g, "bois", C["bois"], r=12))
    shrub = {"printemps": "#5f8a5a", "ete": "#4f7d4a", "automne": "#8a6a3a", "hiver": "#4f6a58"}[season]
    for x, y in g.tiles("bois"):
        for _ in range(2):
            cx, cy, r = x * T + rnd.uniform(4, 28), y * T + rnd.uniform(4, 28), rnd.uniform(7, 12)
            o.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r + .9)}" fill="{INK}"/><circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="{shrub}"/>')
            o.append(f'<circle cx="{f(cx - r * .3)}" cy="{f(cy - r * .35)}" r="{f(r * .4)}" fill="{SNOW if winter else "#6f9a62"}" opacity="{".9" if winter else ".7"}"/>')
    # raked gravel: lines following the courtyard
    o.append(region(g, "gravier", C["gravier"], r=10))
    rake = "#c9bfa9" if not winter else "#dfe5ec"
    for x, y in g.tiles("gravier"):
        for k in range(3):
            yy = y * T + 6 + k * 10
            o.append(path(f"M{x * T} {yy} q8 -2 16 0 t16 0", sw=.9, stroke=rake))
    # paving: stone slabs, two per tile, swept clear of snow
    o.append(region(g, "paves", C["paves"], r=6))
    for x, y in g.tiles("paves"):
        for k in range(2):
            sx, sy = x * T + 2 + rnd.uniform(-1, 1), y * T + 2 + k * 16
            fill = rnd.choice(("#d3cab9", "#cbc2b0", "#c6bdab")) if not winter else rnd.choice(("#d8d4ce", "#cfcbc4"))
            o.append(rect(sx, sy, 28, 13, fill, sw=.9, rx=3))
            o.append(rect(sx + 2, sy + 2, 10, 2, "#ece4d4", stroke=False, extra=' opacity=".8"'))
        if winter and g.at(x - 1, y) != "paves":
            o.append(path(f"M{x * T} {y * T} q3 8 0 16 q-2 8 0 16", SNOW, sw=.8))
        if winter and g.at(x + 1, y) != "paves":
            o.append(path(f"M{x * T + T} {y * T} q-3 8 0 16 q2 8 0 16", SNOW, sw=.8))
    # beaten earth (the market, garden paths): pebbles and a few footprints of carts
    o.append(region(g, "terre", C["terre"], r=8))
    for x, y in g.tiles("terre"):
        for _ in range(2):
            px, py = x * T + rnd.uniform(4, 28), y * T + rnd.uniform(4, 28)
            o.append(f'<ellipse cx="{f(px)}" cy="{f(py)}" rx="{f(rnd.uniform(1.2, 2.6))}" ry="1.2" fill="{"#a88a62" if not winter else "#cfd6dc"}"/>')
    # the railway: ballast, sleepers, two steel rails
    o.append(region(g, "rails", C["rails"], r=0))
    for x, y in g.tiles("rails"):
        X, Y = x * T, y * T
        if g.at(x, y - 1) != "rails":
            for k in range(2):
                o.append(rect(X + 3 + k * 16, Y + 4, 10, 56, "#6b4a2e" if not winter else "#7d6a5a", sw=.9, rx=1.5))
            o.append(path(f"M{X} {Y + 16} H{X + T}", sw=3.2, stroke="#5a5f6a"))
            o.append(path(f"M{X} {Y + 15} H{X + T}", sw=1, stroke="#c9cdd2"))
            o.append(path(f"M{X} {Y + 46} H{X + T}", sw=3.2, stroke="#5a5f6a"))
            o.append(path(f"M{X} {Y + 45} H{X + T}", sw=1, stroke="#c9cdd2"))
    # stone steps: a lit tread and a dark riser per row
    o.append(region(g, "marches", C["marches"], r=4))
    for x, y in g.tiles("marches"):
        X, Y = x * T, y * T
        o.append(rect(X, Y + 18, T, 14, "#a39b8c" if not winter else "#b9c2cc", stroke=False))
        o.append(path(f"M{X} {Y + 18} H{X + T}", sw=1.1))
        o.append(path(f"M{X} {Y + T} H{X + T}", sw=.8, stroke="#7d766b"))
        if winter:
            o.append(path(f"M{X} {Y + 18} q8 -3 16 0 t16 0 V{Y + 12} H{X} Z", SNOW, stroke=False))
    # the stream: ripples, and ice at the banks in winter
    o.append(region(g, "eau", C["eau"], r=8, sw=1.4))
    for x, y in g.tiles("eau"):
        X, Y = x * T, y * T
        for _ in range(2):
            px, py = X + rnd.uniform(2, 20), Y + rnd.uniform(6, 26)
            o.append(path(f"M{f(px)} {f(py)} q3 -2 6 0 t6 0", sw=1, stroke="#a9cbd6" if not winter else "#c8dbe6"))
        if winter and g.at(x, y - 1) != "eau":
            o.append(path(f"M{X} {Y} V{Y + 5} q8 3 16 0 t16 0 V{Y} Z", "#e8f0f5", sw=.7))
        if winter and g.at(x, y + 1) != "eau":
            o.append(path(f"M{X} {Y + T} V{Y + T - 4} q8 -3 16 0 t16 0 V{Y + T} Z", "#e8f0f5", sw=.7))
    # banks: a darker band of wet earth above and below the water
    for x, y in g.tiles("eau"):
        if g.at(x, y - 1) in WALK:
            o.append(rect(x * T, y * T - 3, T, 3, "#7d6a4a" if not winter else "#c9d2dc", stroke=False))
    # the plank bridge with its two rails
    o.append(region(g, "planches", C["planches"], r=2, sw=1.2, out_ok=False))
    for x, y in g.tiles("planches"):
        X, Y = x * T, y * T
        for k in range(4):
            o.append(path(f"M{X} {Y + 4 + k * 8} H{X + T}", sw=.8, stroke="#6b4a2e"))
        if g.at(x - 1, y) != "planches":
            o.append(rect(X - 3, Y - 6 if g.at(x, y - 1) != "planches" else Y, 5, T + (6 if g.at(x, y - 1) != "planches" else 0) + (6 if g.at(x, y + 1) != "planches" else 0), "#6b4a2e", sw=1))
        if g.at(x + 1, y) != "planches":
            o.append(rect(X + T - 2, Y - 6 if g.at(x, y - 1) != "planches" else Y, 5, T + (6 if g.at(x, y - 1) != "planches" else 0) + (6 if g.at(x, y + 1) != "planches" else 0), "#6b4a2e", sw=1))
        if winter:
            o.append(rect(X + 2, Y + 1, T - 4, 3, SNOW, stroke=False, extra=' opacity=".9"'))
    inner = "".join(o)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
            f'aria-label="{zone["name_fr"]}, le sol">{inner}</svg>\n')


# ---------------------------------------------------------------- output

def write(name, text):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        fh.write(text)


ATLAS_SCALES = (2, 3)
# Objects drawn by objets.py as square icons, and their size in the room: w, h (world px), anchor, top, extra meta.
ROOM_OBJECTS = {
    "ringo-aka": (14, 14, (7, 13), 0, {}), "ringo-ao": (14, 14, (7, 13), 0, {}),
    "kago-ringo": (30, 30, (15, 28), 5, {}), "noren": (60, 40, (30, 20), 0, {}),
    "sakana": (22, 22, (11, 20), 0, {}), "yasai": (20, 20, (10, 19), 0, {}), "furoshiki": (24, 24, (12, 22), 0, {}),
    # PR 5: the gifts of the requests of the day and of the winter arc
    "origami": (18, 18, (9, 17), 0, {}), "onigiri": (16, 16, (8, 15), 0, {}), "bentou": (22, 22, (11, 20), 0, {}),
    "washi": (22, 22, (11, 20), 0, {}), "ema": (28, 28, (14, 14), 0, {}), "chawan": (18, 18, (9, 17), 0, {}),
    "enpitsu": (18, 18, (9, 17), 0, {}), "obi": (36, 36, (18, 18), 0, {}), "ishi": (14, 14, (7, 13), 0, {}),
    "kitte": (14, 14, (7, 13), 0, {}), "yakan": (24, 24, (12, 22), 0, {}),
}


def main(only=None, raster=True):
    import facades
    import lieux
    import lisiere
    import maison
    import objets
    import pnj
    import props

    os.makedirs(OUT, exist_ok=True)
    os.makedirs(os.path.join(OUT, "objets"), exist_ok=True)
    meta = {}
    if only and os.path.exists(META):
        with open(META, encoding="utf-8") as fh:
            meta = json.load(fh)
    labels = {**LABELS, **props.LABELS, **facades.LABELS, **lieux.LABELS}
    for art, (fn, w, h, anchor, seasonal, sway, lights) in {**PROPS, **props.PROPS, **facades.FACADES, **lieux.LIEUX}.items():
        if only and art not in only:
            continue
        for season in (SEASONS if seasonal else (None,)):
            name = f"{art}-{season}.svg" if season else f"{art}.svg"
            write(name, svg(fn(season), w, h, labels[art]))
        meta[art] = {"w": w, "h": h, "anchor": list(anchor), "seasonal": seasonal, "sway": sway, "lights": lights}
    body, blink, tail = kon_parts()
    vb = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 240" width="40" height="48" role="img" aria-label="Kon">'
    write("kon.svg", vb + body + "</svg>\n")
    write("kon-blink.svg", vb + blink + "</svg>\n")
    write("kon-tail.svg", vb + tail + "</svg>\n")
    write("kon-or.svg", vb + kon_gold() + "</svg>\n")
    # PR 5: the gold rims of his ears (100 retained words) laid over him, the bell at his neck that shines (10).
    meta["kon"] = {"w": 40, "h": 48, "anchor": [20, 46], "seasonal": False, "sway": 0, "lights": [],
                   "parts": {"tail": "kon-tail", "blink": "kon-blink", "pivot": [23, 44.4], "gold": "kon-or",
                             "bell": [20, 33.2]}}
    for npc in pnj.CAST:
        if only and npc not in only:
            continue
        still, blink, lights = pnj.sprite(npc)
        write(f"{npc}.svg", still)
        write(f"{npc}-blink.svg", blink)
        meta[npc] = {"w": 40, "h": 48, "anchor": [20, 46], "seasonal": False, "sway": 0, "lights": lights,
                     "parts": {"blink": f"{npc}-blink"}}
    icons = objets.drawings()
    for name, text in icons.items():
        if only and name[:-4] not in only:
            continue
        write(os.path.join("objets", name), text)
    furniture = maison.drawings()
    for name, (text, _) in furniture.items():
        if not name.endswith("-cote") and not (only and name not in only):
            write(os.path.join("objets", f"{name}.svg"), text)  # the icon in the bag
    if not only:
        lisiere.write_all()
    for name in sorted(os.listdir(ZONES)):
        if name.endswith(".json"):
            with open(os.path.join(ZONES, name), encoding="utf-8") as fh:
                zone = json.load(fh)
            if zone.get("room"):
                continue  # a room is drawn by maison.py, into its atlas
            for season in SEASONS:
                write(f"{zone['id']}-sol-{season}.svg", ground(zone, season))
    # The house: the room, the window's views and every object one can put in it, as WebP atlases (@2x for phones
    # with 4 GB or less, @3x for the others), with their metadata in art.json under "obj:<name>" and "room:maison".
    frames = {"room": (maison.room(), 10 * T, 8 * T)}
    for season in SEASONS:
        frames[f"fenetre-{season}"] = (maison.window_view(season), maison.WINDOW[2], maison.WINDOW[3])
    for name, (text, m) in furniture.items():
        frames[f"obj:{name}"] = (text, m["w"], m["h"])
        meta[f"obj:{name}"] = m
    for name, (w, h, anchor, top, extra) in ROOM_OBJECTS.items():
        frames[f"obj:{name}"] = (icons[f"{name}.svg"], w, h)
        meta[f"obj:{name}"] = {"w": w, "h": h, "anchor": list(anchor), "top": top, **extra}
    meta["room:maison"] = {"w": 10 * T, "h": 8 * T, "window": list(maison.WINDOW), "atlas": "maison", "scales": list(ATLAS_SCALES)}
    if raster:
        import atlas

        for scale in ATLAS_SCALES:
            info = atlas.write_atlas(OUT, "maison", frames, scale)
            print(f"maison@{scale}x: {info['page'][0]} x {info['page'][1]} px, {info['webp'] // 1024} KB")
    if True:  # with --only, the other arts keep their entries (read above)
        with open(META, "w", encoding="utf-8") as fh:
            fh.write("{\n" + ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in sorted(meta.items())) + "\n}\n")
    files = [os.path.join(dp, n) for dp, _, ns in os.walk(OUT) for n in ns]
    print(f"{len(files)} files in frontend/public/monde, {sum(os.path.getsize(p) for p in files) // 1024} KB")


if __name__ == "__main__":
    args = sys.argv[1:]
    main(set(args[args.index("--only") + 1:]) if "--only" in args else None, raster="--no-raster" not in args)

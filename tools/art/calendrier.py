"""Le calendrier d'Akane: every drawing of the calendar, in the paper-cut line of kit.py (ink #0f1830, flat colours).

    python3 tools/art/calendrier.py

writes, deterministically (regenerate, never edit by hand):

- frontend/public/calendrier/fond/*.svg: the tiles of Home's three backdrops (A nuit de lanternes, B asanoha et nuages
  d'or, C collines de papier per season, hanami and momiji), laid by components/calendar/Backdrop (lazy, never
  precached, fetched once Home is drawn);
- frontend/public/calendrier/kon/<event>.svg: the festival's props over the shrine (kadomatsu, oni mask and beans, hina
  dolls...), drawn in the frame of Shrine.jsx's CROP (960 x 720 units), loaded only during the event, never precached;
- frontend/src/art/calendrier/*.svg: the parts of the living session button (a seasonal branch, sun and moon, the round
  window, the floating lantern, the suzu bell, the taiko, Kon's mask), inlined by its lazy chunk.

Design: docs/superpowers/specs/2026-12-06-calendrier-design.md."""
from __future__ import annotations

import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOND = ROOT / "frontend" / "public" / "calendrier" / "fond"
KON = ROOT / "frontend" / "public" / "calendrier" / "kon"
BUTTON = ROOT / "frontend" / "src" / "art" / "calendrier"

INK = "#0f1830"
VERMILION = "#c63a22"
VERMILION_DEEP = "#8e2615"
VERMILION_LIGHT = "#e2553c"
PAPER = "#f3ead8"
WARM = "#fffaf0"
GOLD = "#e9c24f"
GOLD_LIGHT = "#fbeaa9"
GOLD_DEEP = "#b8861a"
INDIGO = "#1d2a4a"
INDIGO_DEEP = "#16203a"
INDIGO_RAISED = "#2a3a63"
WOOD = "#5b4630"
BARK = "#3b2a1a"
LEAF = "#2f5a3a"
LEAF_LIGHT = "#4d7a35"


def svg(w: float, h: float, body: str, view: str | None = None, extra: str = "") -> str:
    vb = view or f"0 0 {w:g} {h:g}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="{w:g}" height="{h:g}"{extra}>'
            f"{body}</svg>\n")


def f(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# ------------------------------------------------------------------ small shapes


def blossom(cx, cy, r, fill, centre=GOLD, petals=5, notch=False, rot=0.0, sw=1.2):
    """A five-petal flower: ume (round petals) or sakura (notched petals)."""
    out = []
    for i in range(petals):
        a = math.radians(rot + i * 360 / petals - 90)
        px, py = cx + math.cos(a) * r * 0.62, cy + math.sin(a) * r * 0.62
        if notch:
            # A petal with a small notch at its tip: two arcs.
            tip_x, tip_y = cx + math.cos(a) * r * 1.15, cy + math.sin(a) * r * 1.15
            left = math.radians(rot + i * 360 / petals - 90 - 22)
            right = math.radians(rot + i * 360 / petals - 90 + 22)
            lx, ly = cx + math.cos(left) * r * 1.2, cy + math.sin(left) * r * 1.2
            rx, ry = cx + math.cos(right) * r * 1.2, cy + math.sin(right) * r * 1.2
            out.append(f'<path d="M{f(cx)} {f(cy)} Q{f(lx - (tip_x - cx) * .1)} {f(ly)} {f(lx)} {f(ly)} '
                       f'L{f(tip_x)} {f(tip_y - 0)} L{f(rx)} {f(ry)} Q{f(rx)} {f(ry)} {f(cx)} {f(cy)}Z" '
                       f'fill="{fill}" stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round"/>')
        else:
            out.append(f'<circle cx="{f(px)}" cy="{f(py)}" r="{f(r * .52)}" fill="{fill}" stroke="{INK}" stroke-width="{sw}"/>')
    out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r * .3)}" fill="{centre}"/>')
    return "".join(out)


def maple(cx, cy, r, fill, rot=0.0, sw=1.2):
    """A seven-pointed maple leaf."""
    pts = []
    for i in range(14):
        a = math.radians(rot - 90 + i * 360 / 14)
        rr = r if i % 2 == 0 else r * 0.45
        if i in (6, 8):
            rr *= 0.8
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    d = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in pts) + "Z"
    stem_a = math.radians(rot + 90)
    return (f'<path d="M{f(cx)} {f(cy)} L{f(cx + math.cos(stem_a) * r * 1.2)} {f(cy + math.sin(stem_a) * r * 1.2)}" '
            f'stroke="{INK}" stroke-width="{sw}"/>'
            f'<path d="{d}" fill="{fill}" stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round"/>')


def leaf(cx, cy, length, width, rot, fill=LEAF, sw=1):
    return (f'<path d="M{f(-length / 2)} 0 Q0 {f(-width)} {f(length / 2)} 0 Q0 {f(width)} {f(-length / 2)} 0Z" '
            f'transform="translate({f(cx)} {f(cy)}) rotate({f(rot)})" fill="{fill}" stroke="{INK}" stroke-width="{sw}"/>')


def snowflake(cx, cy, r, colour=WARM, sw=1.6):
    lines = []
    for i in range(3):
        a = math.radians(i * 60)
        dx, dy = math.cos(a) * r, math.sin(a) * r
        lines.append(f"M{f(cx - dx)} {f(cy - dy)} L{f(cx + dx)} {f(cy + dy)}")
    return f'<path d="{" ".join(lines)}" stroke="{colour}" stroke-width="{sw}" stroke-linecap="round"/>'


def chochin(cx, top, w, h, body=VERMILION, rib=VERMILION_DEEP, cord=True):
    """A paper lantern hung from `top`: caps, ribs, a soft body."""
    out = []
    if cord:
        out.append(f'<line x1="{f(cx)}" y1="{f(top - 8)}" x2="{f(cx)}" y2="{f(top)}" stroke="{INK}" stroke-width="1.4"/>')
    out.append(f'<rect x="{f(cx - w * .32)}" y="{f(top)}" width="{f(w * .64)}" height="{f(h * .1)}" fill="{INK}"/>')
    out.append(f'<rect x="{f(cx - w / 2)}" y="{f(top + h * .1)}" width="{f(w)}" height="{f(h * .8)}" rx="{f(w * .45)}" '
               f'fill="{body}" stroke="{INK}" stroke-width="1.4"/>')
    for k in (0.3, 0.5, 0.7):
        y = top + h * .1 + h * .8 * k
        out.append(f'<path d="M{f(cx - w * .46)} {f(y)} H{f(cx + w * .46)}" stroke="{rib}" stroke-width="1.2" opacity=".8"/>')
    out.append(f'<rect x="{f(cx - w * .32)}" y="{f(top + h * .9)}" width="{f(w * .64)}" height="{f(h * .1)}" fill="{INK}"/>')
    return "".join(out)


# ------------------------------------------------------------------ backdrops (tiles)


def stars_tile() -> str:
    rnd = random.Random(7)
    dots = "".join(
        f'<circle cx="{f(rnd.uniform(0, 400))}" cy="{f(rnd.uniform(0, 400))}" r="{f(rnd.uniform(.7, 1.6))}" '
        f'opacity="{f(rnd.uniform(.3, .65))}"/>' for _ in range(16))
    return svg(400, 400, f'<g fill="{PAPER}">{dots}</g>')


def garland_tile() -> str:
    """A cord sagging between two posts, four lanterns: vermilion, paper, vermilion, paper (mockup A)."""
    body = [f'<path d="M0 6 Q100 34 200 6 Q300 34 400 6" stroke="#5b4a2e" stroke-width="1.6" fill="none"/>']
    for x, colour, rib in ((52, VERMILION, VERMILION_DEEP), (148, PAPER, "#c8b994"), (252, VERMILION, VERMILION_DEEP),
                           (348, PAPER, "#c8b994")):
        y = 6 + 28 * math.sin(math.pi * ((x % 200) / 200)) * .82
        body.append(chochin(x, y + 6, 17, 25, colour, rib))
    return svg(400, 64, "".join(body))


def asanoha_tile() -> str:
    """The hemp-leaf pattern, faint lines on indigo (mockup B)."""
    w, h = 40, 69.28
    d = (f"M0 0 L20 34.64 L40 0 M0 69.28 L20 34.64 L40 69.28 M0 34.64 H40 M20 0 V69.28 "
         f"M0 0 L40 69.28 M40 0 L0 69.28")
    return svg(w, h, f'<path d="{d}" stroke="{INDIGO_RAISED}" stroke-width="1" fill="none"/>')


def clouds_tile() -> str:
    """Gold clouds of a folding screen (suyari-gasumi), two bands."""
    def cloud(x, y, s):
        return (f'<path d="M{f(x)} {f(y)} q{f(18*s)} {f(-16*s)} {f(40*s)} {f(-6*s)} q{f(10*s)} {f(-14*s)} {f(30*s)} '
                f'{f(-6*s)} q{f(14*s)} {f(-6*s)} {f(22*s)} {f(6*s)} q{f(16*s)} 0 {f(16*s)} {f(12*s)} H{f(x)} Z" '
                f'fill="{GOLD}" stroke="{GOLD_DEEP}" stroke-width="1.2"/>')
    return svg(600, 90, cloud(20, 60, 1.1) + cloud(330, 84, .9) + f'<g opacity=".55">{cloud(200, 30, .7)}{cloud(470, 40, .8)}</g>')


HILLS = {
    # far, near, ground (paper band) and its rim
    "nuit": ("#16203a", "#121a31", None),
    "printemps": (INDIGO_RAISED, "#22305a", "#f6d6de"),
    "ete": ("#24405a", "#1c3550", "#3e6b4a"),
    "automne": (INDIGO_RAISED, "#22305a", "#d9893a"),
    "hiver": (INDIGO_RAISED, "#22305a", PAPER),
    "hanami": (INDIGO_RAISED, "#22305a", "#f2c3cf"),
    "momiji": (INDIGO_RAISED, "#22305a", "#c9532e"),
}


def hills_tile(kind: str) -> str:
    far, near, ground = HILLS[kind]
    w, h = 800, 180
    body = [f'<path d="M0 70 C120 30 220 50 320 64 C440 80 520 20 640 30 C720 36 760 56 800 70 V180 H0Z" fill="{far}"/>',
            f'<path d="M0 110 C100 90 200 100 300 116 C420 134 500 92 620 98 C700 102 760 112 800 110 V180 H0Z" fill="{near}"/>']
    if ground:
        body.append(f'<path d="M0 150 C140 132 260 158 400 152 C520 146 660 132 800 150 V180 H0Z" fill="{ground}" opacity=".92"/>')
        body.append(f'<path d="M0 150 C140 132 260 158 400 152 C520 146 660 132 800 150" stroke="{INK}" stroke-width="1.5" '
                    f'fill="none" opacity=".35"/>')
    # Cedars in paper on the near hill (mockup C), lanterns of a village at night.
    for x, y, s in ((90, 104, 1.0), (540, 106, .8), (700, 100, 1.1)):
        body.append(f'<path d="M{f(x)} {f(y)} l{f(14*s)} {f(-36*s)} l{f(14*s)} {f(36*s)}Z M{f(x+4*s)} {f(y-14*s)} '
                    f'l{f(10*s)} {f(-26*s)} l{f(10*s)} {f(26*s)}Z" fill="{INDIGO_DEEP}"/>')
    if kind == "nuit":
        for x, y in ((210, 120), (232, 122), (610, 108)):
            body.append(f'<circle cx="{x}" cy="{y}" r="2.2" fill="{GOLD}" opacity=".7"/>')
    return svg(w, h, "".join(body))


def sprinkle_tile(kind: str) -> str:
    """Sparse season marks over the field: snow, petals, leaves, fireflies. Static: nothing falls here."""
    rnd = random.Random({"printemps": 1, "ete": 2, "automne": 3, "hiver": 4, "hanami": 5, "momiji": 6}[kind])
    out = []
    for _ in range(7 if kind in ("hanami", "momiji") else 5):
        x, y, a = rnd.uniform(10, 390), rnd.uniform(10, 390), rnd.uniform(0, 360)
        if kind == "hiver":
            out.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rnd.uniform(1.4, 2.4))}" fill="{PAPER}" opacity=".55"/>')
        elif kind in ("printemps", "hanami"):
            out.append(f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="4" ry="2.4" transform="rotate({f(a)} {f(x)} {f(y)})" '
                       f'fill="#f6c9d4" opacity=".55"/>')
        elif kind in ("automne", "momiji"):
            out.append(f'<g opacity=".5">{maple(x, y, 5, "#e2853a", a, .8)}</g>')
        else:
            out.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="1.6" fill="{GOLD_LIGHT}" opacity=".5"/>')
    return svg(400, 400, "".join(out))


def milky_tile() -> str:
    """Tanabata: a faint band of the river of heaven across the night."""
    rnd = random.Random(11)
    dots = "".join(f'<circle cx="{f(x)}" cy="{f(60 + (x * .18) + rnd.uniform(-26, 26))}" r="{f(rnd.uniform(.5, 1.3))}" '
                   f'opacity="{f(rnd.uniform(.25, .7))}"/>' for x in (rnd.uniform(0, 600) for _ in range(90)))
    band = f'<path d="M0 40 L600 148 L600 206 L0 98Z" fill="{INDIGO_RAISED}" opacity=".45"/>'
    return svg(600, 240, band + f'<g fill="{GOLD_LIGHT}">{dots}</g>')


# ------------------------------------------------------------------ the festival props over the shrine
# Kon's box in the crop: x 547-768, y 403-705 (KON_BOX of Shrine.jsx); his head about (655, 470); the torii's posts
# about x 300 and 525, its beam y 70-110; the stone path ends at the bottom middle (x 330-560, y 600-720); the
# offering plate at about (485, 683); the stone lantern on the right at x 770-865.


def kadomatsu(x, y, s=1.0):
    """Three bamboo cut on the bias in a straw-bound pot, pine sprigs."""
    out = []
    for dx, top in ((-12, -96), (0, -116), (12, -84)):
        bx = x + dx * s
        t = y + top * s
        out.append(f'<path d="M{f(bx - 6*s)} {f(y - 30*s)} V{f(t + 10*s)} L{f(bx + 6*s)} {f(t)} V{f(y - 30*s)}Z" '
                   f'fill="#7fae5a" stroke="{INK}" stroke-width="2.2"/>')
        out.append(f'<path d="M{f(bx - 6*s)} {f(t + 10*s)} L{f(bx + 6*s)} {f(t)} L{f(bx + 3*s)} {f(t + 9*s)}Z" fill="#e7e0b0" stroke="{INK}" stroke-width="1.6"/>')
    for a in (-60, -25, 15, 50):
        out.append(leaf(x + math.cos(math.radians(a)) * 22 * s, y - 34 * s + math.sin(math.radians(a)) * 8 * s,
                        30 * s, 6 * s, a, LEAF, 1.6))
    out.append(f'<path d="M{f(x - 26*s)} {f(y - 36*s)} H{f(x + 26*s)} L{f(x + 22*s)} {f(y)} H{f(x - 22*s)}Z" fill="#c9a86a" stroke="{INK}" stroke-width="2.2"/>')
    for k in (0.3, 0.65):
        out.append(f'<path d="M{f(x - 25*s)} {f(y - 36*s + 36*s*k)} H{f(x + 25*s)}" stroke="{INK}" stroke-width="2.4"/>')
    return "".join(out)


def kagami(x, y, s=1.0):
    return (f'<path d="M{f(x - 30*s)} {f(y)} h{f(60*s)} l-6 {f(14*s)} h{f(-48*s)}Z" fill="{WOOD}" stroke="{INK}" stroke-width="2"/>'
            f'<ellipse cx="{f(x)}" cy="{f(y - 8*s)}" rx="{f(26*s)}" ry="{f(10*s)}" fill="{WARM}" stroke="{INK}" stroke-width="2"/>'
            f'<ellipse cx="{f(x)}" cy="{f(y - 20*s)}" rx="{f(19*s)}" ry="{f(8*s)}" fill="{WARM}" stroke="{INK}" stroke-width="2"/>'
            f'<circle cx="{f(x)}" cy="{f(y - 32*s)}" r="{f(8*s)}" fill="#f0a020" stroke="{INK}" stroke-width="2"/>'
            f'{leaf(x + 7*s, y - 38*s, 12*s, 3*s, -30, LEAF, 1.4)}')


def nobori(x, y, h, s=1.0):
    """A red banner of an Inari shrine on its pole (no lettering)."""
    return (f'<path d="M{f(x)} {f(y)} V{f(y - h)}" stroke="{BARK}" stroke-width="{f(4*s)}"/>'
            f'<path d="M{f(x)} {f(y - h + 6*s)} H{f(x + 34*s)}" stroke="{BARK}" stroke-width="{f(3*s)}"/>'
            f'<rect x="{f(x + 2*s)}" y="{f(y - h + 8*s)}" width="{f(30*s)}" height="{f(h * .62)}" fill="{VERMILION}" stroke="{INK}" stroke-width="2"/>'
            f'<rect x="{f(x + 13*s)}" y="{f(y - h + 18*s)}" width="{f(8*s)}" height="{f(h * .5)}" fill="{WARM}" opacity=".9"/>')


def inarizushi(x, y, s=1.0):
    out = [f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(34*s)}" ry="{f(9*s)}" fill="{WARM}" stroke="{INK}" stroke-width="2"/>']
    for dx in (-14, 0, 14):
        out.append(f'<path d="M{f(x + dx*s - 10*s)} {f(y - 2*s)} q{f(10*s)} {f(-16*s)} {f(20*s)} 0Z" fill="#c98a3e" stroke="{INK}" stroke-width="1.8"/>')
    return "".join(out)


def oni_mask(x, y, s=1.0, rot=0.0):
    return (f'<g transform="translate({f(x)} {f(y)}) rotate({f(rot)}) scale({f(s)})">'
            f'<path d="M-26 -6 Q-26 -30 0 -32 Q26 -30 26 -6 Q26 20 0 24 Q-26 20 -26 -6Z" fill="#d94a2b" stroke="{INK}" stroke-width="2.4"/>'
            f'<path d="M-16 -30 l-6 -14 l12 8Z M16 -30 l6 -14 l-12 8Z" fill="{GOLD}" stroke="{INK}" stroke-width="2"/>'
            f'<path d="M-14 -10 l8 3 M14 -10 l-8 3" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>'
            f'<circle cx="-10" cy="-2" r="4" fill="{WARM}" stroke="{INK}" stroke-width="1.6"/><circle cx="10" cy="-2" r="4" fill="{WARM}" stroke="{INK}" stroke-width="1.6"/>'
            f'<path d="M-12 12 Q0 18 12 12" stroke="{INK}" stroke-width="2.4" fill="none"/>'
            f'<path d="M-8 12 l2 5 l2 -4 M8 12 l-2 5 l-2 -4" fill="{WARM}" stroke="{INK}" stroke-width="1.2"/></g>')


def masu(x, y, s=1.0):
    out = [f'<path d="M{f(x - 24*s)} {f(y - 26*s)} h{f(48*s)} l-4 {f(26*s)} h{f(-40*s)}Z" fill="#d9b27a" stroke="{INK}" stroke-width="2"/>',
           f'<path d="M{f(x - 24*s)} {f(y - 26*s)} h{f(48*s)} l-3 {f(7*s)} h{f(-42*s)}Z" fill="#c69a5e" stroke="{INK}" stroke-width="1.6"/>']
    for dx, dy in ((-12, -30), (-2, -32), (8, -30), (16, -31), (-6, -34), (3, -35)):
        out.append(f'<ellipse cx="{f(x + dx*s)}" cy="{f(y + dy*s)}" rx="{f(4*s)}" ry="{f(3*s)}" fill="#e8c98e" stroke="{INK}" stroke-width="1"/>')
    return "".join(out)


def beans(points):
    return "".join(f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="4" ry="3" fill="#e8c98e" stroke="{INK}" stroke-width="1"/>' for x, y in points)


def hina(x, y, s=1.0):
    """Two dolls on a red-carpeted stand, a peach sprig in a vase."""
    out = [f'<path d="M{f(x - 70*s)} {f(y)} h{f(140*s)} v{f(-16*s)} h{f(-140*s)}Z" fill="{VERMILION}" stroke="{INK}" stroke-width="2.2"/>',
           f'<path d="M{f(x - 70*s)} {f(y - 16*s)} l{f(6*s)} {f(-8*s)} h{f(128*s)} l{f(6*s)} {f(8*s)}" fill="{VERMILION_DEEP}" stroke="{INK}" stroke-width="2"/>',
           f'<path d="M{f(x - 64*s)} {f(y - 24*s)} h{f(128*s)} v{f(-8*s)} h{f(-128*s)}Z" fill="#2c2c34" stroke="{INK}" stroke-width="1.6"/>']
    for dx, robe, trim in ((-26, "#2b3d6b", GOLD), (26, "#b23a52", "#f5d76e")):
        cx = x + dx * s
        out.append(f'<path d="M{f(cx - 20*s)} {f(y - 32*s)} Q{f(cx)} {f(y - 84*s)} {f(cx + 20*s)} {f(y - 32*s)}Z" fill="{robe}" stroke="{INK}" stroke-width="2"/>')
        out.append(f'<path d="M{f(cx - 8*s)} {f(y - 60*s)} L{f(cx)} {f(y - 40*s)} L{f(cx + 8*s)} {f(y - 60*s)}" stroke="{trim}" stroke-width="2" fill="none"/>')
        out.append(f'<circle cx="{f(cx)}" cy="{f(y - 68*s)}" r="{f(9*s)}" fill="{WARM}" stroke="{INK}" stroke-width="2"/>')
        out.append(f'<path d="M{f(cx - 9*s)} {f(y - 70*s)} Q{f(cx)} {f(y - 84*s)} {f(cx + 9*s)} {f(y - 70*s)}" fill="#1b1b1f"/>')
    out.append(f'<path d="M{f(x - 26*s)} {f(y - 78*s)} v{f(-10*s)}" stroke="#1b1b1f" stroke-width="3"/>')
    return "".join(out)


def peach_branch(x, y, s=1.0):
    out = [f'<path d="M{f(x)} {f(y)} q{f(10*s)} {f(-40*s)} {f(36*s)} {f(-70*s)} M{f(x + 14*s)} {f(y - 40*s)} q{f(-16*s)} {f(-14*s)} {f(-20*s)} {f(-36*s)}" stroke="{BARK}" stroke-width="{f(4*s)}" fill="none" stroke-linecap="round"/>']
    for bx, by in ((36, -70), (22, -54), (-6, -76), (8, -36), (30, -86)):
        out.append(blossom(x + bx * s, y + by * s, 7 * s, "#f6a7b8", "#c63a22"))
    out.append(f'<path d="M{f(x - 12*s)} {f(y)} h{f(24*s)} l{f(-4*s)} {f(22*s)} h{f(-16*s)}Z" fill="#7a96b8" stroke="{INK}" stroke-width="2"/>')
    return "".join(out)


def sakura_branch(x, y, s, flip=False):
    sign = -1 if flip else 1
    out = [f'<path d="M{f(x)} {f(y)} Q{f(x + sign*80*s)} {f(y + 30*s)} {f(x + sign*170*s)} {f(y + 22*s)} '
           f'M{f(x + sign*80*s)} {f(y + 20*s)} q{f(sign*20*s)} {f(36*s)} {f(sign*58*s)} {f(46*s)}" '
           f'stroke="{BARK}" stroke-width="{f(6*s)}" fill="none" stroke-linecap="round"/>']
    rnd = random.Random(3)
    for k in range(16):
        t = k / 15
        bx = x + sign * (40 + 130 * t) * s + rnd.uniform(-10, 10) * s
        by = y + (16 + 18 * math.sin(t * 3)) * s + rnd.uniform(-16, 20) * s
        out.append(blossom(bx, by, rnd.uniform(7, 10) * s, "#f9d3dc", "#d9536e", notch=True, rot=rnd.uniform(0, 72)))
    return "".join(out)


def dango(x, y, s=1.0, colours=("#f2a7b8", WARM, "#8cbf6a")):
    out = [f'<path d="M{f(x)} {f(y + 30*s)} V{f(y - 40*s)}" stroke="#c9a86a" stroke-width="{f(3*s)}"/>']
    for k, c in enumerate(colours):
        out.append(f'<circle cx="{f(x)}" cy="{f(y - 26*s + k*18*s)}" r="{f(10*s)}" fill="{c}" stroke="{INK}" stroke-width="2"/>')
    return "".join(out)


def koinobori(x, y, s=1.0):
    out = [f'<path d="M{f(x)} {f(y)} V{f(y - 300*s)}" stroke="{BARK}" stroke-width="{f(5*s)}"/>',
           f'<circle cx="{f(x)}" cy="{f(y - 304*s)}" r="{f(7*s)}" fill="{GOLD}" stroke="{INK}" stroke-width="2"/>']
    for k, (body, belly) in enumerate((("#2c2c34", "#f3ead8"), (VERMILION, WARM), ("#3b6db3", WARM))):
        top = y - 290 * s + k * 52 * s
        w = (130 - k * 18) * s
        out.append(f'<path d="M{f(x)} {f(top)} Q{f(x - w*.5)} {f(top - 6*s)} {f(x - w)} {f(top + 4*s)} l{f(10*s)} {f(14*s)} '
                   f'l{f(-10*s)} {f(14*s)} Q{f(x - w*.5)} {f(top + 34*s)} {f(x)} {f(top + 26*s)}Z" fill="{body}" stroke="{INK}" stroke-width="2"/>')
        out.append(f'<circle cx="{f(x - 10*s)}" cy="{f(top + 10*s)}" r="{f(5*s)}" fill="{WARM}" stroke="{INK}" stroke-width="1.6"/>')
        out.append(f'<path d="M{f(x - 30*s)} {f(top + 6*s)} q6 8 0 16 M{f(x - 50*s)} {f(top + 4*s)} q6 9 0 18" stroke="{belly}" stroke-width="1.6" fill="none" opacity=".8"/>')
    return "".join(out)


def kabuto_hat(x, y, s=1.0):
    """A folded-paper samurai helmet (origami kabuto) on Kon's head."""
    return (f'<g transform="translate({f(x)} {f(y)}) scale({f(s)})">'
            f'<path d="M-34 0 L0 -30 L34 0Z" fill="#3b6db3" stroke="{INK}" stroke-width="2.2"/>'
            f'<path d="M-34 0 L-44 -26 L-22 -10Z M34 0 L44 -26 L22 -10Z" fill="{GOLD}" stroke="{INK}" stroke-width="2"/>'
            f'<path d="M-36 0 H36 L30 10 H-30Z" fill="#2b5590" stroke="{INK}" stroke-width="2"/></g>')


def ajisai(x, y, s=1.0):
    rnd = random.Random(9)
    out = [leaf(x - 24 * s, y + 4 * s, 34 * s, 12 * s, 20, LEAF, 2), leaf(x + 26 * s, y + 6 * s, 34 * s, 12 * s, -20, LEAF, 2)]
    for _ in range(22):
        a, r = rnd.uniform(0, 2 * math.pi), rnd.uniform(0, 22) * s
        c = rnd.choice(("#7f9fd6", "#9b8bd2", "#b39ad8", "#6c8fd0"))
        cx, cy = x + math.cos(a) * r, y - 22 * s + math.sin(a) * r * .8
        out.append(f'<path d="M{f(cx)} {f(cy - 5*s)} l{f(5*s)} {f(5*s)} l{f(-5*s)} {f(5*s)} l{f(-5*s)} {f(-5*s)}Z" fill="{c}" stroke="{INK}" stroke-width="1.2"/>')
    return "".join(out)


def teru_teru(x, y, s=1.0):
    return (f'<line x1="{f(x)}" y1="{f(y - 30*s)}" x2="{f(x)}" y2="{f(y - 12*s)}" stroke="{INK}" stroke-width="1.6"/>'
            f'<path d="M{f(x - 14*s)} {f(y + 22*s)} Q{f(x)} {f(y + 4*s)} {f(x + 14*s)} {f(y + 22*s)} L{f(x + 6*s)} {f(y + 4*s)} H{f(x - 6*s)}Z" fill="{WARM}" stroke="{INK}" stroke-width="2"/>'
            f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(12*s)}" fill="{WARM}" stroke="{INK}" stroke-width="2"/>'
            f'<path d="M{f(x - 5*s)} {f(y - 1*s)} h1 M{f(x + 4*s)} {f(y - 1*s)} h1" stroke="{INK}" stroke-width="2.6" stroke-linecap="round"/>'
            f'<path d="M{f(x - 4*s)} {f(y + 4*s)} q{f(4*s)} {f(3*s)} {f(8*s)} 0" stroke="{INK}" stroke-width="1.6" fill="none"/>'
            f'<path d="M{f(x - 8*s)} {f(y + 9*s)} H{f(x + 8*s)}" stroke="{VERMILION}" stroke-width="2"/>')


def umbrella(x, y, s=1.0):
    return (f'<path d="M{f(x)} {f(y)} V{f(y - 64*s)}" stroke="{BARK}" stroke-width="{f(3*s)}"/>'
            f'<path d="M{f(x - 40*s)} {f(y - 50*s)} Q{f(x)} {f(y - 92*s)} {f(x + 40*s)} {f(y - 50*s)} Q{f(x + 20*s)} {f(y - 58*s)} {f(x)} {f(y - 50*s)} Q{f(x - 20*s)} {f(y - 58*s)} {f(x - 40*s)} {f(y - 50*s)}Z" '
            f'fill="#3b6db3" stroke="{INK}" stroke-width="2.2"/>'
            f'<path d="M{f(x)} {f(y - 84*s)} V{f(y - 50*s)}" stroke="{INK}" stroke-width="1.4"/>')


def bamboo_tanzaku(x, y, s=1.0):
    out = [f'<path d="M{f(x)} {f(y)} Q{f(x + 10*s)} {f(y - 160*s)} {f(x + 60*s)} {f(y - 300*s)}" stroke="#6f9a4a" stroke-width="{f(7*s)}" fill="none" stroke-linecap="round"/>']
    for k in range(5):
        t = k / 4
        bx = x + 10 * s + 50 * s * t
        by = y - 80 * s - 200 * s * t
        out.append(f'<path d="M{f(bx)} {f(by)} q{f(40*s)} {f(-6*s)} {f(70*s)} {f(10*s)}" stroke="#6f9a4a" stroke-width="{f(3*s)}" fill="none"/>')
        for a in (-30, 20):
            out.append(leaf(bx + 30 * s, by + 4 * s, 28 * s, 5 * s, a, "#7fae5a", 1.4))
    for k, c in enumerate((VERMILION, GOLD, "#3b6db3", "#8cbf6a", "#b39ad8", WARM)):
        bx = x + 30 * s + (k % 3) * 26 * s
        by = y - 120 * s - (k // 3) * 90 * s - (k % 3) * 18 * s
        out.append(f'<line x1="{f(bx)}" y1="{f(by - 8*s)}" x2="{f(bx)}" y2="{f(by)}" stroke="{INK}" stroke-width="1.2"/>')
        out.append(f'<rect x="{f(bx - 6*s)}" y="{f(by)}" width="{f(12*s)}" height="{f(34*s)}" fill="{c}" stroke="{INK}" stroke-width="1.6"/>')
    return "".join(out)


def shoryo(x, y, s=1.0):
    """The cucumber horse and the eggplant cow of Obon."""
    out = []
    # cucumber horse
    out.append(f'<path d="M{f(x - 12*s)} {f(y - 18*s)} l{f(-4*s)} {f(18*s)} M{f(x + 30*s)} {f(y - 18*s)} l{f(4*s)} {f(18*s)} '
               f'M{f(x - 4*s)} {f(y - 18*s)} l-1 {f(18*s)} M{f(x + 22*s)} {f(y - 18*s)} l1 {f(18*s)}" stroke="#c9a86a" stroke-width="2.4"/>')
    out.append(f'<ellipse cx="{f(x + 9*s)}" cy="{f(y - 24*s)}" rx="{f(28*s)}" ry="{f(9*s)}" fill="#5c8f3a" stroke="{INK}" stroke-width="2"/>')
    # eggplant cow
    ex = x + 80 * s
    out.append(f'<path d="M{f(ex - 14*s)} {f(y - 14*s)} l-2 {f(14*s)} M{f(ex + 14*s)} {f(y - 14*s)} l2 {f(14*s)} '
               f'M{f(ex - 5*s)} {f(y - 14*s)} v{f(14*s)} M{f(ex + 6*s)} {f(y - 14*s)} v{f(14*s)}" stroke="#c9a86a" stroke-width="2.4"/>')
    out.append(f'<ellipse cx="{f(ex)}" cy="{f(y - 22*s)}" rx="{f(22*s)}" ry="{f(12*s)}" fill="#4b2d5e" stroke="{INK}" stroke-width="2"/>')
    out.append(f'<path d="M{f(ex + 18*s)} {f(y - 30*s)} q{f(8*s)} -4 {f(10*s)} {f(-10*s)}" stroke="#5c8f3a" stroke-width="4" fill="none"/>')
    return "".join(out)


def susuki(x, y, s=1.0):
    out = [f'<path d="M{f(x - 16*s)} {f(y)} h{f(32*s)} l{f(-4*s)} {f(-34*s)} h{f(-24*s)}Z" fill="#7a96b8" stroke="{INK}" stroke-width="2"/>']
    for a, l in ((-20, 110), (-5, 130), (12, 120), (26, 96)):
        ex = x + math.sin(math.radians(a)) * l * s
        ey = y - 34 * s - math.cos(math.radians(a)) * l * s
        out.append(f'<path d="M{f(x)} {f(y - 34*s)} Q{f((x + ex) / 2)} {f((y - 34*s + ey) / 2 - 10*s)} {f(ex)} {f(ey)}" stroke="#8a7a3a" stroke-width="{f(2.4*s)}" fill="none"/>')
        out.append(f'<path d="M{f(ex)} {f(ey)} q{f(-10*s)} {f(16*s)} {f(-4*s)} {f(36*s)} q{f(10*s)} {f(-14*s)} {f(4*s)} {f(-36*s)}Z" fill="#efe2b8" stroke="{INK}" stroke-width="1.4"/>')
    return "".join(out)


def sanbo_dango(x, y, s=1.0):
    out = [f'<path d="M{f(x - 34*s)} {f(y - 30*s)} h{f(68*s)} v{f(8*s)} h{f(-68*s)}Z" fill="#d9b27a" stroke="{INK}" stroke-width="2"/>',
           f'<path d="M{f(x - 24*s)} {f(y - 22*s)} h{f(48*s)} l{f(4*s)} {f(22*s)} h{f(-56*s)}Z" fill="#c69a5e" stroke="{INK}" stroke-width="2"/>',
           f'<rect x="{f(x - 30*s)}" y="{f(y - 34*s)}" width="{f(60*s)}" height="{f(5*s)}" fill="{WARM}" stroke="{INK}" stroke-width="1.4"/>']
    rows = ((3, 0), (2, 1), (1, 2))
    for n, row in rows:
        for k in range(n):
            cx = x + (k - (n - 1) / 2) * 16 * s
            out.append(f'<circle cx="{f(cx)}" cy="{f(y - 42*s - row * 13*s)}" r="{f(8*s)}" fill="{WARM}" stroke="{INK}" stroke-width="1.6"/>')
    return "".join(out)


def rabbit(x, y, s=1.0):
    return (f'<g transform="translate({f(x)} {f(y)}) scale({f(s)})">'
            f'<ellipse cx="0" cy="-14" rx="18" ry="14" fill="{WARM}" stroke="{INK}" stroke-width="2"/>'
            f'<circle cx="14" cy="-28" r="10" fill="{WARM}" stroke="{INK}" stroke-width="2"/>'
            f'<path d="M12 -36 q-6 -22 2 -26 q6 4 2 26Z M18 -36 q2 -22 10 -22 q4 6 -6 24Z" fill="{WARM}" stroke="{INK}" stroke-width="1.8"/>'
            f'<circle cx="18" cy="-29" r="1.8" fill="{VERMILION}"/></g>')


def maple_branch(x, y, s=1.0):
    out = [f'<path d="M{f(x)} {f(y)} Q{f(x - 70*s)} {f(y + 20*s)} {f(x - 150*s)} {f(y + 6*s)} M{f(x - 70*s)} {f(y + 14*s)} q{f(-10*s)} {f(30*s)} {f(-46*s)} {f(48*s)}" stroke="{BARK}" stroke-width="{f(6*s)}" fill="none" stroke-linecap="round"/>']
    rnd = random.Random(5)
    for k in range(11):
        t = k / 10
        out.append(maple(x - (30 + 120 * t) * s + rnd.uniform(-8, 8) * s, y + (16 + 14 * math.sin(t * 4)) * s + rnd.uniform(-10, 18) * s,
                         rnd.uniform(11, 15) * s, rnd.choice(("#d9482b", "#e2853a", "#c63a22", "#e9a13b")), rnd.uniform(-30, 30), 1.6))
    return "".join(out)


def chitose(x, y, s=1.0):
    return (f'<path d="M{f(x - 14*s)} {f(y)} h{f(28*s)} v{f(-62*s)} h{f(-28*s)}Z" fill="{WARM}" stroke="{INK}" stroke-width="2"/>'
            f'<path d="M{f(x - 14*s)} {f(y - 30*s)} h{f(28*s)}" stroke="{VERMILION}" stroke-width="3"/>'
            f'<path d="M{f(x - 6*s)} {f(y - 48*s)} q{f(6*s)} -8 {f(12*s)} 0" stroke="{INK}" stroke-width="1.6" fill="none"/>'
            f'<path d="M{f(x - 6*s)} {f(y - 18*s)} q{f(6*s)} 6 {f(12*s)} 0" stroke="{LEAF}" stroke-width="2" fill="none"/>'
            f'<path d="M{f(x - 4*s)} {f(y - 62*s)} v{f(-18*s)} M{f(x + 4*s)} {f(y - 62*s)} v{f(-14*s)}" stroke="#f2a7b8" stroke-width="{f(5*s)}" stroke-linecap="round"/>')


def yuzu_tub(x, y, s=1.0):
    out = [f'<path d="M{f(x - 48*s)} {f(y - 30*s)} h{f(96*s)} l{f(-6*s)} {f(30*s)} h{f(-84*s)}Z" fill="#c69a5e" stroke="{INK}" stroke-width="2.2"/>',
           f'<path d="M{f(x - 46*s)} {f(y - 20*s)} h{f(92*s)} M{f(x - 44*s)} {f(y - 8*s)} h{f(88*s)}" stroke="{WOOD}" stroke-width="2"/>',
           f'<ellipse cx="{f(x)}" cy="{f(y - 30*s)}" rx="{f(48*s)}" ry="{f(8*s)}" fill="#9cc3d8" stroke="{INK}" stroke-width="2"/>']
    for dx in (-24, -4, 16, 30):
        out.append(f'<circle cx="{f(x + dx*s)}" cy="{f(y - 34*s)}" r="{f(9*s)}" fill="#f2c230" stroke="{INK}" stroke-width="1.8"/>')
    for dx in (-20, 6, 28):
        out.append(f'<path d="M{f(x + dx*s)} {f(y - 50*s)} q{f(-8*s)} {f(-10*s)} 0 {f(-20*s)} q{f(8*s)} {f(-10*s)} 0 {f(-20*s)}" stroke="{WARM}" stroke-width="2.4" fill="none" opacity=".75" stroke-linecap="round"/>')
    return "".join(out)


def soba(x, y, s=1.0):
    return (f'<path d="M{f(x - 34*s)} {f(y - 30*s)} h{f(68*s)} q{f(-4*s)} {f(30*s)} {f(-34*s)} {f(30*s)} q{f(-30*s)} 0 {f(-34*s)} {f(-30*s)}Z" fill="#2c2c34" stroke="{INK}" stroke-width="2.2"/>'
            f'<path d="M{f(x - 30*s)} {f(y - 22*s)} h{f(60*s)}" stroke="{VERMILION}" stroke-width="2"/>'
            f'<ellipse cx="{f(x)}" cy="{f(y - 30*s)}" rx="{f(34*s)}" ry="{f(7*s)}" fill="#8a6a44" stroke="{INK}" stroke-width="2"/>'
            f'<path d="M{f(x - 20*s)} {f(y - 31*s)} q{f(10*s)} -4 {f(20*s)} 0 q{f(10*s)} 4 {f(20*s)} 0" stroke="#c9b48a" stroke-width="2" fill="none"/>'
            f'<path d="M{f(x + 14*s)} {f(y - 60*s)} L{f(x + 40*s)} {f(y - 20*s)} M{f(x + 22*s)} {f(y - 62*s)} L{f(x + 44*s)} {f(y - 24*s)}" stroke="#c9a86a" stroke-width="2.4"/>')


# The almanac line covers the picture's bottom left (Shrine.jsx): small props stand at the bottom right, by the stone
# lantern, tall ones rise on the left above the line.
EVENTS_ART = {
    "shogatsu": lambda: kadomatsu(70, 566, 1.4) + kadomatsu(912, 650, 1.25) + kagami(826, 712, 1.05),
    "hatsu_uma": lambda: nobori(60, 580, 300, 1.25) + nobori(868, 580, 300, 1.25) + inarizushi(840, 700, 1.3),
    "setsubun": lambda: oni_mask(722, 515, 1.2, 28) + masu(870, 712, 1.3)
    + beans([(790, 650), (812, 676), (930, 640), (800, 700), (944, 690)]),
    "hinamatsuri": lambda: hina(860, 690, 1.05) + peach_branch(150, 566, 1.3),
    "hanami": lambda: sakura_branch(-10, 10, 1.4) + dango(862, 690, 1.3),
    "kodomo": lambda: koinobori(100, 660, 1.05) + kabuto_hat(668, 486, 1.25),
    "tsuyu": lambda: ajisai(862, 676, 1.4) + teru_teru(345, 246, 1.4) + umbrella(110, 566, 1.0),
    "tanabata": lambda: f'<g transform="translate(960 0) scale(-1 1)">{bamboo_tanzaku(56, 712, 1.3)}</g>',
    "obon": lambda: chochin(250, 206, 42, 64) + chochin(578, 206, 42, 64) + shoryo(800, 708, 1.15),
    "tsukimi": lambda: susuki(120, 566, 1.3) + sanbo_dango(872, 712, 1.25) + rabbit(790, 712, 1.0),
    "momiji": lambda: f'<g transform="translate(960 0) scale(-1 1)">{maple_branch(960, 6, 1.3)}</g>'
    + maple(704, 470, 16, "#d9482b", 20, 2),
    "shichigosan": lambda: chitose(862, 712, 1.4),
    "toji": lambda: yuzu_tub(862, 716, 1.2),
    "omisoka": lambda: soba(862, 716, 1.25),
}


def event_svg(event: str) -> str:
    return svg(960, 720, EVENTS_ART[event](), extra=' preserveAspectRatio="xMidYMid slice"')


# ------------------------------------------------------------------ the living session button


BRANCH_FLOWERS = {
    "ume": ("#fbe8ee", "#c63a22", False),
    "momo": ("#f6a7b8", "#c63a22", False),
    "sakura": ("#fadbe3", "#d9536e", True),
}


def branch_part(kind: str) -> str:
    """A branch entering from the button's top right corner: 150 x 64 px."""
    w, h = 150, 64
    body = [f'<path d="M152 4 Q110 10 82 26 Q62 38 40 34 M110 10 Q112 28 100 40" stroke="{BARK}" stroke-width="4" '
            f'fill="none" stroke-linecap="round"/>']
    spots = [(118, 12), (92, 22), (70, 32), (102, 38), (48, 32), (134, 8)]
    if kind in BRANCH_FLOWERS:
        fill, centre, notch = BRANCH_FLOWERS[kind]
        for i, (x, y) in enumerate(spots):
            body.append(blossom(x, y, 7.5 - (i % 3) * .8, fill, centre, notch=notch, rot=i * 17))
        body.append(f'<circle cx="60" cy="40" r="3" fill="{fill}" stroke="{INK}" stroke-width="1"/>')
    elif kind == "fuji":
        for x, y, n in ((112, 12, 5), (84, 26, 6), (56, 34, 4)):
            for k in range(n):
                body.append(f'<ellipse cx="{f(x + (k % 2) * 3 - 1.5)}" cy="{f(y + 5 + k * 5.5)}" rx="{f(5 - k * .5)}" ry="3.4" '
                            f'fill="{"#b79be0" if k % 2 else "#9b7cc4"}" stroke="{INK}" stroke-width="1"/>')
            body.append(leaf(x + 10, y + 2, 16, 4, 30, LEAF_LIGHT, 1))
    elif kind == "ajisai":
        rnd = random.Random(4)
        for cx, cy in ((100, 30), (60, 38)):
            for _ in range(12):
                a, r = rnd.uniform(0, 2 * math.pi), rnd.uniform(0, 11)
                x, y = cx + math.cos(a) * r, cy + math.sin(a) * r * .8
                c = rnd.choice(("#9fb7e8", "#b9a6e6", "#7f9fd6"))
                body.append(f'<path d="M{f(x)} {f(y - 4)} l4 4 l-4 4 l-4 -4Z" fill="{c}" stroke="{INK}" stroke-width=".9"/>')
            body.append(leaf(cx + 14, cy - 10, 20, 6, -30, LEAF_LIGHT, 1))
    elif kind == "asagao":
        body = [f'<path d="M152 2 C130 20 120 4 100 18 C82 30 70 18 52 30" stroke="{LEAF_LIGHT}" stroke-width="2" fill="none"/>']
        for x, y in ((104, 22), (62, 32)):
            body.append(f'<circle cx="{x}" cy="{y}" r="10" fill="#5b7fd6" stroke="{INK}" stroke-width="1.2"/>'
                        f'<circle cx="{x}" cy="{y}" r="4" fill="{WARM}"/>')
            body.append(leaf(x + 16, y - 8, 16, 7, 40, LEAF_LIGHT, 1))
    elif kind == "susuki":
        body = []
        for x0, a in ((150, -55), (140, -40), (128, -62)):
            ex, ey = x0 + math.cos(math.radians(180 + a)) * 70, 64 + math.sin(math.radians(180 + a)) * -70
            body.append(f'<path d="M{x0} 64 Q{f((x0 + ex) / 2)} {f(ey + 4)} {f(ex)} {f(64 - (64 - ey))}" stroke="#d9c48a" stroke-width="2" fill="none"/>')
            body.append(f'<path d="M{f(ex)} {f(ey)} q-14 6 -22 22 q12 -6 22 -22Z" fill="#efe2b8" stroke="{INK}" stroke-width="1"/>')
    elif kind == "momiji":
        for i, (x, y) in enumerate(spots):
            body.append(maple(x, y, 9 - (i % 3), ("#f0a53a", "#e9c24f", "#d9772b")[i % 3], i * 23, 1.1))
    elif kind == "tsubaki":
        for x, y, a in ((112, 18, 30), (66, 36, -20), (92, 40, 60)):
            body.append(leaf(x + 10, y + 4, 22, 8, a, LEAF, 1.2))
        for x, y in ((100, 16), (58, 30)):
            body.append(blossom(x, y, 9, "#b3261e", GOLD_LIGHT))
        body.append(f'<path d="M114 8 q8 -5 16 -2" stroke="{WARM}" stroke-width="3" stroke-linecap="round" opacity=".9"/>')
    return svg(w, h, "".join(body))


def flower_part(kind: str) -> str:
    """One flower, leaf or snowflake (18 x 18 px): the one that falls, or a petal of a burst."""
    if kind in BRANCH_FLOWERS:
        fill, centre, notch = BRANCH_FLOWERS[kind]
        body = blossom(9, 9, 6.5, fill, centre, notch=notch, sw=1)
    elif kind == "momiji":
        body = maple(9, 9, 7.5, "#f0a53a", 0, 1)
    elif kind == "tsubaki":
        body = blossom(9, 9, 7, "#b3261e", GOLD_LIGHT, sw=1)
    elif kind == "fuji":
        body = f'<ellipse cx="9" cy="9" rx="5" ry="3.6" fill="#b79be0" stroke="{INK}" stroke-width="1"/>'
    elif kind == "ajisai":
        body = f'<path d="M9 3 l6 6 l-6 6 l-6 -6Z" fill="#9fb7e8" stroke="{INK}" stroke-width="1"/>'
    elif kind == "asagao":
        body = f'<circle cx="9" cy="9" r="6.5" fill="#5b7fd6" stroke="{INK}" stroke-width="1"/><circle cx="9" cy="9" r="2.6" fill="{WARM}"/>'
    elif kind == "susuki":
        body = f'<path d="M4 15 q4 -10 10 -12 q-2 8 -10 12Z" fill="#efe2b8" stroke="{INK}" stroke-width=".9"/>'
    else:  # snow
        body = snowflake(9, 9, 6.5, WARM, 1.8)
    return svg(18, 18, body)


def petal_part() -> str:
    """A loose petal of a burst or of the idle fall (sakura and ume)."""
    return svg(12, 12, f'<path d="M6 1 Q11 5 6 11 Q1 5 6 1Z" fill="#fadbe3" stroke="{INK}" stroke-width=".8"/>')


def sun_parts() -> dict[str, str]:
    return {
        "sun": svg(44, 44, f'<circle cx="22" cy="22" r="18" fill="{GOLD_LIGHT}" stroke="{INK}" stroke-width="2"/>'
                           f'<circle cx="22" cy="22" r="12" fill="{GOLD}" opacity=".55"/>'),
        "moon": svg(34, 34, f'<path d="M24 4 A13 13 0 1 0 30 26 A10 10 0 1 1 24 4Z" fill="{GOLD_LIGHT}" stroke="{INK}" stroke-width="1.8"/>'),
        "hills": svg(170, 44, f'<path d="M0 44 Q40 14 82 26 Q118 4 170 18 V44Z" fill="{VERMILION_DEEP}" stroke="{INK}" stroke-width="1.6"/>'
                              f'<path d="M34 44 Q90 26 170 34 V44Z" fill="#6e1d10"/>'),
    }


def window_parts() -> dict[str, str]:
    """The marumado: a round window in a wall of earth, on the sky of the hour (76 x 76 px)."""
    skies = {
        "matin": ("#f7d9b3", "#f3ead8"), "jour": ("#bcd6ea", "#e8f1f6"),
        "soir": ("#f0a868", "#f6d7a8"), "nuit": (INDIGO, INDIGO_RAISED),
    }
    out = {}
    for part, (top, bottom) in skies.items():
        hill = INDIGO_RAISED if part != "nuit" else "#0c1326"
        dots = "".join(f'<circle cx="{x}" cy="{y}" r="1" fill="{PAPER}" opacity=".7"/>' for x, y in ((14, 20), (58, 14), (30, 10), (64, 34))) if part == "nuit" else ""
        out[f"window-sky-{part}"] = svg(76, 76,
            f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/>'
            f'<stop offset="1" stop-color="{bottom}"/></linearGradient></defs>'
            f'<circle cx="38" cy="38" r="37" fill="url(#g)"/>{dots}'
            f'<path d="M1 54 Q20 36 40 50 Q58 40 75 48 A37 37 0 0 1 1 54Z" fill="{hill}"/>')
    out["window-frame"] = svg(86, 86,
        f'<circle cx="43" cy="43" r="39" fill="none" stroke="{BARK}" stroke-width="6"/>'
        f'<circle cx="43" cy="43" r="42" fill="none" stroke="{INK}" stroke-width="1.6"/>'
        f'<circle cx="43" cy="43" r="36" fill="none" stroke="{INK}" stroke-width="1.2"/>'
        f'<path d="M43 6 V80 M6 43 H80" stroke="{BARK}" stroke-width="2" opacity=".55"/>'
        f'<path d="M14 64 q10 -12 24 -8 q-8 -10 4 -14 M26 60 q-6 -6 -2 -12" stroke="#2c4a33" stroke-width="2.2" fill="none" stroke-linecap="round"/>')
    out["fullmoon"] = svg(34, 34, f'<circle cx="17" cy="17" r="14" fill="{GOLD_LIGHT}" stroke="{INK}" stroke-width="1.6"/>'
                                  f'<path d="M11 20 q2 -6 7 -5 l1 -5 q2 4 0 6 q4 1 4 5 q-6 3 -12 -1Z" fill="{GOLD}" opacity=".7"/>')
    out["window-susuki"] = svg(40, 50, "".join(
        f'<path d="M{x} 50 Q{x + 4} 26 {x + 12} 8" stroke="#d9c48a" stroke-width="1.6" fill="none"/>'
        f'<path d="M{x + 12} 8 q-7 4 -9 14 q7 -5 9 -14Z" fill="#efe2b8" stroke="{INK}" stroke-width=".8"/>' for x in (4, 12, 20)))
    return out


def lantern_parts() -> dict[str, str]:
    """Tōrō nagashi: a paper lantern on its little wooden float, and the water."""
    waves = " ".join(f"q12 -6 24 0" for _ in range(20))
    return {
        "toro": svg(48, 56, f'<circle cx="24" cy="24" r="22" fill="{GOLD}" opacity=".3"/>'
                            f'<rect x="10" y="10" width="28" height="28" fill="{GOLD_LIGHT}" stroke="{INK}" stroke-width="2"/>'
                            f'<rect x="10" y="10" width="28" height="7" fill="{VERMILION}" stroke="{INK}" stroke-width="1.4"/>'
                            f'<path d="M24 17 V38" stroke="#e7c98a" stroke-width="1.2"/>'
                            f'<path d="M5 38 H43 L38 45 H10Z" fill="{WOOD}" stroke="{INK}" stroke-width="2"/>'
                            f'<path d="M14 51 h20 M18 55 h12" stroke="{GOLD}" stroke-width="2" opacity=".7"/>'),
        "water": svg(480, 26, f'<rect y="6" width="480" height="20" fill="{INDIGO}" opacity=".85"/>'
                              f'<path d="M0 8 {waves}" stroke="#5d6f9e" stroke-width="2" fill="none"/>'
                              f'<path d="M12 18 {waves}" stroke="#5d6f9e" stroke-width="2" fill="none" opacity=".6"/>'),
    }


def suzu_parts() -> dict[str, str]:
    """The shrine bell and its rope of red and white, hung from the button's top edge (64 x 96 px)."""
    rope = "".join(f'<path d="M{28 + (k % 2) * 2} {k * 7} l8 7" stroke="{VERMILION if k % 2 else WARM}" stroke-width="5"/>' for k in range(7))
    return {
        "suzu": svg(64, 96, f'<path d="M32 0 V50" stroke="{INK}" stroke-width="7"/>{rope}'
                            f'<path d="M26 50 h12 v6 h-12Z" fill="{GOLD_DEEP}" stroke="{INK}" stroke-width="1.6"/>'
                            f'<circle cx="32" cy="70" r="16" fill="{GOLD}" stroke="{INK}" stroke-width="2.2"/>'
                            f'<path d="M20 68 H44" stroke="{INK}" stroke-width="1.6"/>'
                            f'<path d="M32 74 V84" stroke="{INK}" stroke-width="2.6" stroke-linecap="round"/>'
                            f'<circle cx="32" cy="74" r="3" fill="{INK}"/>'
                            f'<path d="M24 62 q4 -4 8 -4" stroke="{GOLD_LIGHT}" stroke-width="2" fill="none"/>'),
        "suzu-halo": svg(64, 64, f'<circle cx="32" cy="32" r="30" fill="{GOLD}" opacity=".35"/>'),
    }


def taiko_parts() -> dict[str, str]:
    """The drum seen from the front: lacquered rim and gold studs, a paper skin with three tomoe (80 x 80 px)."""
    studs = "".join(f'<circle cx="{f(40 + math.cos(math.radians(a)) * 35)}" cy="{f(40 + math.sin(math.radians(a)) * 35)}" r="2" fill="{GOLD}" stroke="{INK}" stroke-width=".8"/>' for a in range(0, 360, 30))
    tomoe = ""
    for a in (0, 120, 240):
        tomoe += (f'<g transform="rotate({a} 40 40)"><circle cx="40" cy="29" r="6" fill="{VERMILION}" stroke="{INK}" stroke-width="1"/>'
                  f'<path d="M46 29 Q48 40 38 44 Q44 38 40 35Z" fill="{VERMILION}" stroke="{INK}" stroke-width="1"/></g>')
    return {
        "taiko-rim": svg(80, 80, f'<circle cx="40" cy="40" r="38" fill="{VERMILION_DEEP}" stroke="{INK}" stroke-width="2.2"/>{studs}'),
        "taiko-skin": svg(80, 80, f'<circle cx="40" cy="40" r="29" fill="{PAPER}" stroke="{INK}" stroke-width="2"/>{tomoe}'),
        "bachi": svg(80, 80, f'<path d="M10 70 L66 14" stroke="#d9b27a" stroke-width="6" stroke-linecap="round"/>'
                             f'<path d="M10 70 L66 14" stroke="{INK}" stroke-width="8" stroke-linecap="round" opacity=".35" transform="translate(1 1)"/>'
                             f'<path d="M70 70 L14 14" stroke="#d9b27a" stroke-width="6" stroke-linecap="round"/>'),
        "bachi-one": svg(80, 80, f'<path d="M4 76 L52 50" stroke="#d9b27a" stroke-width="6" stroke-linecap="round"/>'),
    }


def mask_parts() -> dict[str, str]:
    """Kon's kitsune mask of the Inari festivals: white face, vermilion marks; its eyes open or smiling (72 x 80 px)."""
    face = (f'<path d="M8 6 L24 28 Q36 24 48 28 L64 6 L66 36 Q66 62 36 76 Q6 62 6 36Z" fill="{WARM}" stroke="{INK}" stroke-width="2.2"/>'
            f'<path d="M14 14 L24 28 L18 30Z M58 14 L48 28 L54 30Z" fill="{VERMILION}"/>'
            f'<path d="M30 20 q6 -6 12 0 q-6 4 -12 0Z" fill="{VERMILION}"/>'
            f'<path d="M30 60 q6 4 12 0" stroke="{INK}" stroke-width="1.8" fill="none"/>'
            f'<circle cx="36" cy="56" r="3" fill="{INK}"/>'
            f'<path d="M12 44 q8 4 14 2 M60 44 q-8 4 -14 2" stroke="{VERMILION}" stroke-width="2.4" fill="none" stroke-linecap="round"/>')
    open_eyes = (f'<path d="M18 38 Q26 30 32 38 Q26 42 18 38Z M54 38 Q46 30 40 38 Q46 42 54 38Z" fill="{GOLD}" stroke="{INK}" stroke-width="1.6"/>'
                 f'<path d="M24 37 h3 M45 37 h3" stroke="{INK}" stroke-width="2.4" stroke-linecap="round"/>')
    smile = (f'<path d="M18 39 Q25 31 32 39 M40 39 Q47 31 54 39" stroke="{INK}" stroke-width="2.6" fill="none" stroke-linecap="round"/>'
             f'<ellipse cx="18" cy="50" rx="5" ry="3" fill="#f2a7b8" opacity=".9"/><ellipse cx="54" cy="50" rx="5" ry="3" fill="#f2a7b8" opacity=".9"/>')
    return {"mask": svg(72, 80, face + open_eyes), "mask-smile": svg(72, 80, face + smile)}


def build() -> list[Path]:
    written: list[Path] = []

    def out(path: Path, text: str):
        write(path, text)
        written.append(path)

    out(FOND / "stars.svg", stars_tile())
    out(FOND / "garland.svg", garland_tile())
    out(FOND / "asanoha.svg", asanoha_tile())
    out(FOND / "clouds.svg", clouds_tile())
    out(FOND / "milky.svg", milky_tile())
    for kind in HILLS:
        out(FOND / f"hills-{kind}.svg", hills_tile(kind))
    for kind in ("printemps", "ete", "automne", "hiver", "hanami", "momiji"):
        out(FOND / f"sprinkle-{kind}.svg", sprinkle_tile(kind))
    for event in EVENTS_ART:
        out(KON / f"{event}.svg", event_svg(event))
    for kind in ("ume", "momo", "sakura", "fuji", "ajisai", "asagao", "susuki", "momiji", "tsubaki"):
        out(BUTTON / f"branch-{kind}.svg", branch_part(kind))
        out(BUTTON / f"flower-{kind}.svg", flower_part(kind))
    out(BUTTON / "flower-snow.svg", flower_part("snow"))
    out(BUTTON / "petal.svg", petal_part())
    for group in (sun_parts(), window_parts(), lantern_parts(), suzu_parts(), taiko_parts(), mask_parts()):
        for name, text in group.items():
            out(BUTTON / f"{name}.svg", text)
    return written


if __name__ == "__main__":
    files = build()
    print(f"{len(files)} files written")

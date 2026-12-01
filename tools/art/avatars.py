"""Avatar exports: the 12 characters, the 12 accessories and their anchors.

Run: cd tools/art && python3 avatars.py

Writes frontend/src/art/avatar-<id>.svg (viewBox 0 0 200 240, breathing and
blinking only, one neck cloth coloured by the CSS variable --bandana),
acc-<id>.svg and avatar-anchors.json.

How the app composes an avatar (and how sheet() does it here): the character
fills a 200x240 box; an accessory belongs to one slot (top, eyes or hand) and
is drawn with its width equal to the slot width, its centre on the slot point
(left/top at the point, translate(-50%, -50%)).
"""
import json
import os
import re

import kit
from kit import INK, ln, part, mirror
import cast2
from cast2 import BND, BNDS, PAPER, kerchief, scarf, bib, raised_paws, floor_feet

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "frontend", "src", "art")
BANDANA_CSS = ".bandana{fill:var(--bandana,#c63a22)}.bandana-shade{fill:color-mix(in srgb,var(--bandana,#c63a22) 70%,#0f1830)}"


# ---------------- the five existing characters, dressed for the avatar ----------------
def av_kon(p):
    K = kit.KO
    front = bib(p, y=141, w=30, drop=34)
    front += f'<path d="M100 160 C104 165 105 168 103 171 C102 173 101 173 100 173 C99 173 98 173 97 171 C95 168 96 165 100 160 Z" fill="{PAPER}"/>'
    for cx, f in ((83, K["O"]), (117, K["OS"])):
        front += f'<ellipse cx="{cx}" cy="184" rx="10" ry="9" fill="{f}" stroke="{INK}" stroke-width="3"/>'
        front += f'<path d="M{cx-7.5} 187 Q{cx} 196 {cx+7.5} 187 Q{cx} 190 {cx-7.5} 187 Z" fill="{K["D"]}"/>'
    return kit.kon(p, "A", True, pose=dict(paws=False, front=front))


def av_ken(p):
    O, OS, C = "#d98b3a", "#ad6627", "#fbefd9"
    front = floor_feet(C, "#e6d0ae", xs=(76, 124), y=230) + raised_paws(O, OS, tip=C, toes="#8a6a58")
    return kit.ken(p, True, neck=kerchief(p, y=147, w=36, drop=36), front=front)


def av_yuki(p):
    s = kit.yuki(p, True, bowl=False)
    return s.replace('fill="#7fa35a"', f'fill="{BND}"').replace('fill="#5f8243"', f'fill="{BNDS}"')


def av_obaachan(p):
    F, FS, M = "#9a8068", "#77614d", "#3e342c"
    arm = "M50 180 C38 196 46 214 66 212 C74 211 80 207 86 202 L82 190 C74 194 66 192 62 184 Z"
    front = part(p, "fal", arm, F, f'<path d="M30 204 H70 V230 H30 Z" fill="{FS}" opacity=".5"/>')
    front += part(p, "far", mirror(arm), FS)
    front += (f'<ellipse cx="85" cy="198" rx="9.5" ry="8.5" fill="{M}" stroke="{INK}" stroke-width="3"/>'
              f'<ellipse cx="115" cy="198" rx="9.5" ry="8.5" fill="{M}" stroke="{INK}" stroke-width="3"/>')
    return kit.baachan(p, True, neck=kerchief(p, y=163, w=40, drop=32), front=front)


def av_gensan(p):
    BS = "#74502f"
    wing = "M60 170 C72 178 84 184 91 191 C95 199 89 205 80 203 C70 201 62 190 58 180 Z"
    front = part(p, "fwl", wing, BS, ln("M70 190 q6 4 12 3", c="#5c3f25", w=2))
    front += part(p, "fwr", mirror(wing), "#5f4126", ln("M130 190 q-6 4 -12 3", c="#4a321d", w=2))
    return kit.gen(p, True, lantern=False, neck=scarf(p, y=137, w=34), front=front)


CHARS = [
    ("kon", av_kon, "Kon, jeune renard vermillon d'Inari"),
    ("ken", av_ken, "Ken, shiba inu étudiant au bandeau 必勝"),
    ("yuki", av_yuki, "Yuki, lapine blanche à l'épingle en flocon"),
    ("obaachan", av_obaachan, "Obaachan, grand-mère tanuki en tablier"),
    ("gensan", av_gensan, "Gen-san, hibou lanternier d'Edo"),
    ("mike", cast2.mike, "Mike, chatte tricolore libraire"),
    ("shika", cast2.shika, "Shika, cerf de Nara"),
    ("kero", cast2.kero, "Kero, grenouille joueuse de shamisen"),
    ("tsuru", cast2.tsuru, "Tsuru, grue calligraphe"),
    ("saru", cast2.saru, "Saru, macaque des sources chaudes"),
    ("rai", cast2.rai, "Rai, panda roux livreur de bentō"),
    ("kuma", cast2.kuma, "Kuma, ours pêcheur d'Hokkaidō"),
]


def light():
    kit.LIGHT = dict(lx=-.7, ly=-.7, col="#fff8ea", op=.38, k=4)
    kit.SHDX = 6


def character_svg_inner(cid, fn):
    light()
    s = fn(cid)
    return s.replace(f'fill="{BNDS}"', 'class="bandana-shade"').replace(f'fill="{BND}"', 'class="bandana"')


# ---------------- anchors (200x240 space): [x, y, width] ----------------
# top: centre of the head top, head width. eyes: midpoint of the eyes, twice the
# distance between them (lenses sit at a quarter and three quarters of the width).
# hand: between the two raised front paws; the width is the held-object frame, 200
# for everyone, so held things keep one size and a hand accessory is drawn in
# avatar units around its grip point (the centre of its viewBox).
ANCHORS = {
    "kon": {"top": [100, 47, 100], "eyes": [100, 100, 80], "hand": [100, 184, 200]},
    "ken": {"top": [100, 52, 120], "eyes": [100, 105, 80], "hand": [100, 186, 200]},
    "yuki": {"top": [100, 70, 104], "eyes": [100, 117, 72], "hand": [100, 186, 200]},
    "obaachan": {"top": [100, 80, 124], "eyes": [100, 131, 112], "hand": [100, 198, 200]},
    "gensan": {"top": [100, 44, 104], "eyes": [100, 107, 92], "hand": [100, 196, 200]},
    "mike": {"top": [100, 58, 120], "eyes": [100, 108, 80], "hand": [100, 186, 200]},
    "shika": {"top": [100, 56, 104], "eyes": [100, 106, 80], "hand": [100, 186, 200]},
    "kero": {"top": [100, 62, 120], "eyes": [100, 81, 112], "hand": [100, 186, 200]},
    "tsuru": {"top": [100, 58, 104], "eyes": [100, 102, 80], "hand": [100, 186, 200]},
    "saru": {"top": [100, 54, 120], "eyes": [100, 106, 72], "hand": [100, 186, 200]},
    "rai": {"top": [100, 56, 120], "eyes": [100, 104, 80], "hand": [100, 186, 200]},
    "kuma": {"top": [100, 56, 128], "eyes": [100, 106, 88], "hand": [100, 186, 200]},
}

# ---------------- the wardrobe ----------------
SW = 2.5
VER, VERL, VERS = "#c63a22", "#e2553c", "#97291a"
IND, INDL = "#2a3a63", "#34446e"


def acc_part(n, d, fill, inner=""):
    return part("x", n, d, fill, inner, sw=SW)


LEAF = [(0, -10), (2, -5), (6.5, -7.5), (5, -2.5), (10, -2), (6, 2), (8, 5.5), (3, 4.5), (1, 8), (0, 6),
        (-1, 8), (-3, 4.5), (-8, 5.5), (-6, 2), (-10, -2), (-5, -2.5), (-6.5, -7.5), (-2, -5)]


def maple(cx, cy, r, rot, fill):
    import math
    ca, sa, k = math.cos(math.radians(rot)), math.sin(math.radians(rot)), r / 10
    pts = [f"{cx + k * (x * ca - y * sa):.1f} {cy + k * (x * sa + y * ca):.1f}" for x, y in LEAF]
    d = "M" + " L".join(pts) + " Z"
    a = math.radians(rot + 90)
    stem = ln(f"M{cx:.1f} {cy:.1f} L{cx + r * 1.15 * math.cos(a):.1f} {cy + r * 1.15 * math.sin(a):.1f}", c="#6b3f22", w=1.8)
    return stem + f'<path d="{d}" fill="{fill}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>' + ln(f"M{cx:.1f} {cy:.1f} L{cx - k * 6 * sa:.1f} {cy + k * -6 * ca:.1f}", c="#8f2716", w=1.2)


def sakura_flower(cx, cy, r, fill="#f2b8b0", rot=0):
    import math
    s = ""
    for i in range(5):
        a = math.radians(rot - 90 + i * 72)
        px, py = cx + r * .55 * math.cos(a), cy + r * .55 * math.sin(a)
        s += f'<ellipse cx="{px:.1f}" cy="{py:.1f}" rx="{r*.42:.1f}" ry="{r*.55:.1f}" transform="rotate({rot + i*72:.0f} {px:.1f} {py:.1f})" fill="{fill}" stroke="{INK}" stroke-width="{SW}"/>'
    for i in range(5):
        a = math.radians(rot - 90 + i * 72)
        px, py = cx + r * .55 * math.cos(a), cy + r * .55 * math.sin(a)
        s += f'<ellipse cx="{px:.1f}" cy="{py:.1f}" rx="{r*.3:.1f}" ry="{r*.42:.1f}" transform="rotate({rot + i*72:.0f} {px:.1f} {py:.1f})" fill="{fill}"/>'
        nx, ny = cx + r * .95 * math.cos(a), cy + r * .95 * math.sin(a)
        s += f'<path d="M{nx:.1f} {ny:.1f} l{-math.cos(a)*r*.2:.1f} {-math.sin(a)*r*.2:.1f}" stroke="#e98f86" stroke-width="1.6" stroke-linecap="round"/>'
    s += f'<circle cx="{cx}" cy="{cy}" r="{r*.22:.1f}" fill="#e8a23a" stroke="{INK}" stroke-width="1.8"/>'
    return s


def acc_hachimaki():
    band = "M2 62 Q50 72 98 62 L98 76 Q50 86 2 76 Z"
    s = acc_part("band", band, "#fffaf0", f'<path d="M60 52 H100 V92 H60 Z" fill="#e8dfcf"/><path d="M2 74 Q50 84 98 74 V80 H2 Z" fill="#e6dccb"/>')
    s += f'<circle cx="50" cy="73" r="6" fill="{VER}"/>'
    s += f'<path d="M86 72 L99 82 L93 90 L84 78 Z" fill="#fffaf0" stroke="{INK}" stroke-width="{SW}" stroke-linejoin="round"/>'
    s += f'<path d="M86 72 L97 66 L99 76 Z" fill="#e8dfcf" stroke="{INK}" stroke-width="{SW}" stroke-linejoin="round"/>'
    s += f'<ellipse cx="86" cy="73" rx="5" ry="4.5" fill="#fffaf0" stroke="{INK}" stroke-width="{SW}"/>'
    return s


def acc_mugiwara():
    ST, STS, STD = "#ecc97a", "#cda553", "#b38b3d"
    s = acc_part("brim", "M2 62 C2 52 26 48 50 48 C74 48 98 52 98 62 C98 72 74 76 50 76 C26 76 2 72 2 62 Z", ST,
                 f'<path d="M60 40 H100 V80 H60 Z" fill="{STS}"/>' + ln("M10 64 Q50 74 90 64 M18 69 Q50 77 82 69", c=STD, w=1.4))
    s += acc_part("crown", "M24 60 C22 40 34 26 50 26 C66 26 78 40 76 60 C66 64 34 64 24 60 Z", ST,
                  f'<path d="M58 20 H80 V66 H58 Z" fill="{STS}"/><path d="M20 50 C34 55 66 55 80 50 V62 H20 Z" fill="{VER}"/><path d="M62 50 H80 V62 H62 Z" fill="{VERS}"/>'
                  + ln("M34 34 Q50 30 66 34 M28 44 Q50 40 72 44", c=STD, w=1.4))
    return s


def acc_bonnet():
    s = acc_part("dome", "M8 76 C8 46 26 30 50 30 C74 30 92 46 92 76 Z", IND,
                 f'<path d="M62 28 H100 V80 H64 C70 62 70 44 62 28 Z" fill="#1d2a4a"/>'
                 + ln("M30 74 C28 56 34 42 42 36 M50 74 V32 M70 74 C72 56 66 42 58 36", c=INDL, w=2))
    s += acc_part("cuff", "M4 70 C24 64 76 64 96 70 L96 86 C76 80 24 80 4 86 Z", "#f3ead8",
                  f'<path d="M66 60 H100 V90 H66 Z" fill="#ddd2bd"/>' + "".join(ln(f"M{x} {71 - (2 if 20 < x < 80 else 0)} V{81 - (2 if 20 < x < 80 else 0)}", c="#c9bda3", w=1.6) for x in range(12, 92, 8)))
    s += acc_part("pom", "M50 12 C58 12 62 18 62 24 C62 31 57 35 50 35 C43 35 38 31 38 24 C38 18 42 12 50 12 Z", VER,
                  f'<circle cx="56" cy="28" r="7" fill="{VERS}"/>')
    return s


def acc_sakura():
    s = ln("M66 50 Q74 46 84 48", c="#6b3f22", w=2.2)
    s += f'<path d="M70 44 C74 38 80 38 82 42 C78 46 74 46 70 44 Z" fill="#7fa35a" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>'
    s += sakura_flower(80, 52, 13, rot=8)
    s += f'<circle cx="63" cy="46" r="4.6" fill="#f6ccc4" stroke="{INK}" stroke-width="2"/>'
    return s


def acc_momiji():
    s = ln("M8 74 Q50 40 92 74", c="#6b3f22", w=2.6)
    cols = ["#e8a23a", VER, "#e2632f", VER, "#e2632f", VER, "#e8a23a"]
    pos = [(8, 74, -50), (20, 60, -34), (34, 51, -16), (50, 48, 0), (66, 51, 16), (80, 60, 34), (92, 74, 50)]
    for (x, y, r), c in zip(pos, cols):
        s += maple(x, y - 2, 9.5 if c == VER else 8, r, c)
    return s


def acc_megane():
    F = "#2b2730"
    s = ""
    for cx in (25, 75):
        s += f'<circle cx="{cx}" cy="20" r="15" fill="#e8f0f4" fill-opacity=".28" stroke="{F}" stroke-width="3"/>'
        s += ln(f"M{cx-9} {14} Q{cx-6} {9} {cx-1} {8}", c="#fffaf0", w=2.2)
    s += ln("M40 19 Q50 13 60 19", c=F, w=3) + ln("M10 17 L1 13 M90 17 L99 13", c=F, w=3)
    return s


def acc_kitsune():
    face = ("M50 22 C64 22 74 26 80 32 L90 6 C96 18 98 34 94 48 C96 60 90 72 76 80 C68 86 60 92 50 96 "
            "C40 92 32 86 24 80 C10 72 4 60 6 48 C2 34 4 18 10 6 L20 32 C26 26 36 22 50 22 Z")
    holes = "M14 50 C14 42 20 38 25 38 C30 38 36 42 36 50 C36 58 30 62 25 62 C20 62 14 58 14 50 Z M64 50 C64 42 70 38 75 38 C80 38 86 42 86 50 C86 58 80 62 75 62 C70 62 64 58 64 50 Z"
    inner = (f'<path d="M60 0 H100 V100 H58 C70 80 74 56 60 0 Z" fill="#e8dfcf"/>'
             f'<path d="M12 12 L20 30 L14 34 Z M88 12 L80 30 L86 34 Z" fill="{VER}"/>'
             f'<path d="M40 30 C44 26 48 26 50 32 C52 26 56 26 60 30 C56 34 52 40 50 44 C48 40 44 34 40 30 Z" fill="{VER}"/>'
             f'<path d="M10 52 C12 64 20 70 30 68 M90 52 C88 64 80 70 70 68" fill="none" stroke="{VER}" stroke-width="3" stroke-linecap="round"/>'
             f'<path d="M28 76 C34 80 40 80 44 78 M72 76 C66 80 60 80 56 78" fill="none" stroke="{VER}" stroke-width="2.4" stroke-linecap="round"/>')
    d = face + " " + holes
    s = f'<path d="{d}" fill="#fffaf0" fill-rule="evenodd"/>'
    s += f'<clipPath id="x-mask"><path d="{d}" clip-rule="evenodd"/></clipPath><g clip-path="url(#x-mask)">{inner}</g>'
    s += f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{SW}" stroke-linejoin="round"/>'
    s += f'<path d="M44 86 Q50 82 56 86 Q54 92 50 93 Q46 92 44 86 Z" fill="{INK}"/>'
    s += ln("M14 40 Q25 33 36 40 M64 40 Q75 33 86 40", c=INK, w=2.2)
    return s


def acc_sensu():
    import math
    cx, cy, R, r0 = 96, 68, 42, 11
    a0, a1 = 222, 342
    def pt(a, r):
        return cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))
    x0, y0 = pt(a0, R); x1, y1 = pt(a1, R); u0, v0 = pt(a0, r0); u1, v1 = pt(a1, r0)
    paper = f"M{u0:.1f} {v0:.1f} L{x0:.1f} {y0:.1f} A{R} {R} 0 0 1 {x1:.1f} {y1:.1f} L{u1:.1f} {v1:.1f} A{r0} {r0} 0 0 0 {u0:.1f} {v0:.1f} Z"
    folds = ""
    n = 10
    for i in range(n):
        a = a0 + (a1 - a0) * i / n
        b = a0 + (a1 - a0) * (i + 1) / n
        if i % 2:
            p0 = pt(a, r0); p1 = pt(a, R); p2 = pt(b, R); p3 = pt(b, r0)
            folds += f'<path d="M{p0[0]:.1f} {p0[1]:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} L{p3[0]:.1f} {p3[1]:.1f} Z" fill="#e6dccb"/>'
    sun = f'<circle cx="{pt(270, 30)[0]:.1f}" cy="{pt(270, 30)[1]:.1f}" r="9" fill="{VER}"/>'
    waves = "".join(ln(f"M{pt(a0, rr)[0]:.1f} {pt(a0, rr)[1]:.1f} A{rr} {rr} 0 0 1 {pt(a1, rr)[0]:.1f} {pt(a1, rr)[1]:.1f}", c=IND, w=2) for rr in (16, 19))
    s = acc_part("paper", paper, "#fffaf0", folds + sun + waves)
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        p = pt(a, r0 - 2)
        s += ln(f"M{cx} {cy} L{p[0]:.1f} {p[1]:.1f}", c="#7a4f22", w=2.4)
    s += f'<circle cx="{cx}" cy="{cy}" r="3" fill="#7a4f22" stroke="{INK}" stroke-width="2"/>'
    return s


def acc_higasa():
    import math
    # handle in the right paw, shaft leaning out to the right, canopy beside the head
    hx, hy = 114, 176   # bottom of the handle (frame: grip point at 100, 160)
    tx, ty = 170, 60    # top of the shaft, under the canopy
    ux, uy = tx - hx, ty - hy
    n = math.hypot(ux, uy); ux, uy = ux / n, uy / n
    s = ln(f"M{hx} {hy} L{tx} {ty}", c=INK, w=6) + ln(f"M{hx} {hy} L{tx} {ty}", c="#c9a46e", w=3)
    gx, gy = hx + ux * 22, hy + uy * 22
    s += ln(f"M{hx} {hy} L{gx:.1f} {gy:.1f}", c=INK, w=8.5) + ln(f"M{hx} {hy} L{gx:.1f} {gy:.1f}", c=VERS, w=5)
    ang = math.degrees(math.atan2(uy, ux)) + 90
    can = "M-32 10 C-32 -12 -17 -24 0 -24 C17 -24 32 -12 32 10 C22 4 11 2 0 2 C-11 2 -22 4 -32 10 Z"
    inner = (f'<path d="M6 -32 H42 V20 H6 C13 4 13 -15 6 -32 Z" fill="#1d2a4a"/>'
             f'<path d="M-23 3 C-21 -10 -11 -17 0 -17 C11 -17 21 -10 23 3 C15 0 8 -1 0 -1 C-8 -1 -15 0 -23 3 Z" fill="none" stroke="#f3ead8" stroke-width="3.2"/>'
             + "".join(ln(f"M0 -23 L{x} 5", c=INDL, w=1.4) for x in (-24, -12, 12, 24)))
    body = f'<path d="{can}" fill="{IND}"/><clipPath id="x-can"><path d="{can}"/></clipPath><g clip-path="url(#x-can)">{inner}</g><path d="{can}" fill="none" stroke="{INK}" stroke-width="{SW}" stroke-linejoin="round"/>'
    body += f'<circle cx="0" cy="-26" r="3.2" fill="{VER}" stroke="{INK}" stroke-width="2"/>'
    return s + f'<g transform="translate({tx + ux * -6:.1f} {ty + uy * -6:.1f}) rotate({ang:.1f}) scale(1.2)">{body}</g>'


def acc_chochin():
    s = ln("M86 64 L128 26", c=INK, w=5.5) + ln("M86 64 L128 26", c="#c9a46e", w=2.8)
    s += ln("M128 26 V35", c=INK, w=2.2)
    s += f'<rect x="120" y="34" width="16" height="5" rx="1.5" fill="{INK}"/>'
    s += acc_part("body", "M128 38 C142 38 145 48 145 56 C145 66 142 74 128 74 C114 74 111 66 111 56 C111 48 114 38 128 38 Z", VER,
                  f'<path d="M132 34 H150 V80 H132 C138 68 138 46 132 34 Z" fill="{VERS}"/>'
                  + ln("M112 48 Q128 51 144 48 M111 56 Q128 59 145 56 M112 64 Q128 67 144 64", c="#8f2716", w=1.4))
    s += '<text x="128" y="61" text-anchor="middle" font-size="13" fill="#f3ead8">祭</text>'
    s += f'<rect x="120" y="73" width="16" height="5" rx="1.5" fill="{INK}"/>'
    s += f'<path d="M128 78 V84" stroke="{VER}" stroke-width="2.4" stroke-linecap="round"/>'
    return s


def acc_chawan():
    s = acc_part("cup", "M63 50 H97 C97 66 90 74 80 74 C70 74 63 66 63 50 Z", "#4a5a4a",
                 f'<path d="M84 46 H100 V78 H84 C90 66 90 56 84 46 Z" fill="#33413a"/>'
                 f'<path d="M63 50 H97 V56 C92 60 88 54 84 58 C80 62 76 56 72 59 C68 61 66 57 63 58 Z" fill="#9aa88c"/>')
    s += f'<ellipse cx="80" cy="50" rx="17" ry="4" fill="#9cbf62" stroke="{INK}" stroke-width="{SW}"/>'
    s += f'<ellipse cx="76" cy="49.5" rx="6" ry="1.4" fill="#c4dc8e"/>'
    s += f'<path d="M73 74 H87 V78 H73 Z" fill="#33413a" stroke="{INK}" stroke-width="2"/>'
    return s


def acc_ramen():
    s = ln("M86 46 L112 18 M92 48 L118 22", c=INK, w=4.6) + ln("M86 46 L112 18 M92 48 L118 22", c="#c9a46e", w=2.2)
    s += f'<path d="M63 44 L66 22 L80 24 L78 44 Z" fill="#26332b" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>'
    s += f'<ellipse cx="80" cy="48" rx="23" ry="6" fill="#f0d9a0" stroke="{INK}" stroke-width="{SW}"/>'
    s += ln("M64 48 q4 -3 8 0 q4 3 8 0 M70 51 q4 -3 8 0 q4 3 8 0", c="#d9b968", w=1.6)
    s += f'<ellipse cx="72" cy="45" rx="7" ry="4" fill="#fffaf0" stroke="{INK}" stroke-width="2"/><ellipse cx="72" cy="45" rx="3.4" ry="2.2" fill="#e8a23a"/>'
    s += f'<ellipse cx="89" cy="45" rx="6" ry="3.5" fill="#fffaf0" stroke="{INK}" stroke-width="2"/>' + ln("M86 45 q3 -2 5 0 q1 2 -2 2", c="#e2553c", w=1.6)
    s += acc_part("bowl", "M56 48 H104 C104 64 94 74 80 74 C66 74 56 64 56 48 Z", VER,
                  f'<path d="M86 44 H110 V80 H86 C94 68 94 56 86 44 Z" fill="{VERS}"/>'
                  f'<path d="M56 50 H104 V56 H56 Z" fill="#fffaf0"/>'
                  + ln("M60 53 h4 v-2 h-2 M68 53 h4 v-2 h-2 M76 53 h4 v-2 h-2 M84 53 h4 v-2 h-2 M92 53 h4 v-2 h-2", c=VER, w=1.2))
    s += f'<path d="M72 74 H88 V78 H72 Z" fill="{VERS}" stroke="{INK}" stroke-width="2"/>'
    return s


def hand_shift(fn):
    """Hand drawings were laid out around a grip at x=80; the frame is 200 wide, grip at x=100."""
    return lambda: f'<g transform="translate(20 0)">{fn()}</g>'


# id, slot, viewBox, label, drawing
ACCESSORIES = [
    ("hachimaki", "top", "0 0 100 100", "Hachimaki, bandeau blanc au soleil rouge", acc_hachimaki),
    ("mugiwara", "top", "0 0 100 100", "Chapeau de paille", acc_mugiwara),
    ("bonnet", "top", "0 0 100 100", "Bonnet d'hiver à pompon", acc_bonnet),
    ("sakura", "top", "0 0 100 100", "Fleur de cerisier dans les cheveux", acc_sakura),
    ("momiji", "top", "0 0 100 100", "Couronne de feuilles d'érable", acc_momiji),
    ("megane", "eyes", "0 0 100 40", "Lunettes rondes", acc_megane),
    ("kitsune", "eyes", "0 0 100 100", "Masque de kitsune", acc_kitsune),
    ("sensu", "hand", "0 0 200 120", "Éventail ouvert", hand_shift(acc_sensu)),
    ("higasa", "hand", "0 0 200 320", "Ombrelle", acc_higasa),
    ("chochin", "hand", "0 0 200 120", "Lanterne de papier 祭", hand_shift(acc_chochin)),
    ("chawan", "hand", "0 0 200 120", "Bol de thé matcha", hand_shift(acc_chawan)),
    ("ramen", "hand", "0 0 200 120", "Bol de ramen", hand_shift(acc_ramen)),
]


def export_all():
    import export  # importing it rewrites the other characters, identically

    for cid, fn, label in CHARS:
        export.build(f"avatar-{cid}.svg", f"avatar-{cid}", character_svg_inner(cid, fn), "0 0 200 240", label,
                     anims={"br", "bl"}, keep=("bandana", "bandana-shade"), css_extra=BANDANA_CSS)
        print(f"avatar-{cid}.svg", os.path.getsize(os.path.join(ART, f"avatar-{cid}.svg")))
    for aid, slot, vb, label, fn in ACCESSORIES:
        light()
        export.build(f"acc-{aid}.svg", f"acc-{aid}", fn(), vb, label, anims=set())
        print(f"acc-{aid}.svg", os.path.getsize(os.path.join(ART, f"acc-{aid}.svg")))
    with open(os.path.join(ART, "avatar-anchors.json"), "w") as f:
        f.write("{\n" + ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in ANCHORS.items()) + "\n}\n")


# ---------------- contact sheet ----------------
SAMPLES = [("vermillon", "#c63a22"), ("matcha", "#6f9a4a"), ("sakura", "#e9a1a8")]


def tile(cid, aid=None, size=110, bandana="#c63a22", bg="#f3ead8"):
    """One avatar composed as the app does: character box, accessory on its slot."""
    svg = open(os.path.join(ART, f"avatar-{cid}.svg")).read()
    acc = ""
    if aid:
        slot = next(a[1] for a in ACCESSORIES if a[0] == aid)
        x, y, w = ANCHORS[cid][slot]
        acc = (f'<img src="file://{os.path.abspath(os.path.join(ART, f"acc-{aid}.svg"))}" alt="" style="position:absolute;'
               f'left:{x / 200 * 100:.3f}%;top:{y / 240 * 100:.3f}%;width:{w / 200 * 100:.3f}%;transform:translate(-50%,-50%)">')
    return (f'<div style="position:relative;width:{size}px;height:{size * 1.2:.0f}px;--bandana:{bandana};background:{bg};'
            f'border:2px solid #0f1830;border-radius:10px;overflow:hidden">'
            f'<div style="position:absolute;inset:0">{svg.replace("<svg ", "<svg width=\"100%\" height=\"100%\" ", 1)}</div>{acc}</div>')


def sheet(path="/tmp/akane-avatars-sheet.html", size=96):
    ids = [c[0] for c in CHARS]
    row = lambda cells: f'<div style="display:flex;gap:6px;align-items:center">{cells}</div>'
    label = lambda t, w=86: f'<div style="width:{w}px;font:600 12px sans-serif;color:#1b1b1f">{t}</div>'
    out = [row(label("") + "".join(f'<div style="width:{size + 4}px;font:600 12px sans-serif;text-align:center">{c}</div>' for c in ids))]
    for name, hx in SAMPLES:
        out.append(row(label(name) + "".join(tile(c, None, size, hx) for c in ids)))
    out.append(row(label("40 px") + "".join(f'<div style="width:{size + 4}px;display:flex;justify-content:center">{tile(c, None, 40, "#2a3a63")}</div>' for c in ids)))
    for i, (aid, slot, vb, lab, fn) in enumerate(ACCESSORIES):
        out.append(row(label(f"{aid} ({slot})") + "".join(tile(c, aid, size, SAMPLES[(i + j) % 3][1]) for j, c in enumerate(ids))))
    html = f'<html><body style="margin:0;padding:10px;background:#e9dcc2;display:flex;flex-direction:column;gap:6px">{"".join(out)}</body></html>'
    open(path, "w").write(html)
    return path


if __name__ == "__main__":
    import sys
    if "--sheet" not in sys.argv:
        export_all()
    print(sheet())

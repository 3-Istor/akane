"""Le monde: the village's decor (PR 2), at kit.py's line, in art units (4 per world px) like build.py's props.

The great camphor tree of the square with its sacred rope, Tsuru's notice board, the bench, the crossroads sign
(its three arrows are what the `read` step of chapter 1 reads), the market's lantern garland and its three stalls
(fruit with red and green apples, vegetables, fish), the level-crossing sign. Each drawer takes the season.
"""
import math
import random

import build as b
from build import A, INK, PAPER, SNOW, STONE, VER, VERD, VERL, WOOD, WOODD, WOODL, ellipse, f, lit_rect, path, poly, rect, shadow

APPLE_RED, APPLE_REDD, APPLE_GREEN, APPLE_GREEND = "#d8342a", "#a52219", "#8fbf4a", "#6a9636"


def kusunoki(season):
    """The great camphor tree of the square: a thick twisted trunk girded with a shimenawa and shide (a sacred
    tree), and a wide crown of rounded leaf masses, evergreen (snow on top in winter, young pale leaves in spring)."""
    W, H = 176 * A, 200 * A
    cx = W / 2
    rnd = random.Random(23)
    o = shadow(cx, H - 22, 250, 30, ".22")
    trunk = (f"M{f(cx - 70)} {H - 24} C{f(cx - 52)} {H - 120} {f(cx - 40)} {H - 220} {f(cx - 90)} {H - 330} "
             f"L{f(cx - 60)} {H - 350} C{f(cx - 20)} {H - 290} {f(cx - 10)} {H - 300} {f(cx + 6)} {H - 360} "
             f"L{f(cx + 40)} {H - 356} C{f(cx + 30)} {H - 300} {f(cx + 50)} {H - 280} {f(cx + 100)} {H - 330} "
             f"L{f(cx + 116)} {H - 306} C{f(cx + 50)} {H - 230} {f(cx + 44)} {H - 120} {f(cx + 74)} {H - 24} Z")
    o += path(trunk, "#6b4a35")
    o += path(f"M{f(cx + 18)} {H - 30} C{f(cx + 20)} {H - 120} {f(cx + 30)} {H - 220} {f(cx + 70)} {H - 300}", sw=16, stroke="#55392a")
    o += path(f"M{f(cx - 50)} {H - 40} C{f(cx - 36)} {H - 130} {f(cx - 30)} {H - 220} {f(cx - 70)} {H - 320}", sw=8, stroke="#8a6448", extra=' opacity=".8"')
    for k in range(6):
        y = H - 60 - k * 38
        o += path(f"M{f(cx - 30 + rnd.uniform(-8, 8))} {f(y)} q10 -8 22 -2", sw=2.4, stroke="#3e2a1e")
    base = {"printemps": ("#6f9a52", "#9cc46e", "#c9e39a"), "ete": ("#3f6a3e", "#5a8a4e", "#7fae62"),
            "automne": ("#4a6a3a", "#6f8a44", "#b8a24a"), "hiver": ("#3f5e48", "#4f7556", "#6f9a72")}[season]
    blobs = [(cx, 250, 210), (cx - 190, 330, 150), (cx + 190, 320, 160), (cx - 110, 190, 150), (cx + 120, 180, 150),
             (cx, 130, 150), (cx - 250, 420, 100), (cx + 250, 410, 110), (cx - 60, 380, 150), (cx + 80, 380, 140)]
    o += "".join(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r + 4.5)}" fill="{INK}"/>' for x, y, r in blobs)
    o += "".join(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{base[0]}"/>' for x, y, r in blobs)
    o += "".join(f'<circle cx="{f(x - r * .2)}" cy="{f(y - r * .25)}" r="{f(r * .72)}" fill="{base[1]}"/>' for x, y, r in blobs)
    o += "".join(f'<circle cx="{f(x - r * .38)}" cy="{f(y - r * .42)}" r="{f(r * .36)}" fill="{base[2]}" opacity=".85"/>' for x, y, r in blobs[:6])
    for _ in range(46):
        x, y = cx + rnd.uniform(-300, 300), rnd.uniform(90, 470)
        if any((x - bx) ** 2 + (y - by) ** 2 < (r * .9) ** 2 for bx, by, r in blobs):
            o += path(f"M{f(x)} {f(y)} q6 -7 12 0", sw=2.2, stroke=base[0])
    if season == "hiver":
        for x, y, r in blobs[:6]:
            o += path(f"M{f(x - r * .8)} {f(y - r * .45)} Q{f(x)} {f(y - r * 1.12)} {f(x + r * .8)} {f(y - r * .45)} "
                      f"Q{f(x)} {f(y - r * .7)} {f(x - r * .8)} {f(y - r * .45)} Z", SNOW, sw=3)
    if season == "automne":
        for _ in range(10):
            x, y = cx + rnd.uniform(-220, 220), rnd.uniform(150, 420)
            o += ellipse(x, y, 7, 4, "#e8b23a", sw=1.6)
    # the shimenawa round the trunk, and its shide
    y0 = H - 210
    o += path(f"M{f(cx - 62)} {y0} Q{f(cx + 4)} {y0 + 26} {f(cx + 62)} {y0 - 2}", sw=24, stroke=INK)
    o += path(f"M{f(cx - 62)} {y0} Q{f(cx + 4)} {y0 + 26} {f(cx + 62)} {y0 - 2}", sw=16, stroke="#d9c08a")
    for i in range(9):
        t = (i + .5) / 9
        x = cx - 62 + t * 124
        y = y0 + 26 * 4 * t * (1 - t) - 2 * t
        o += path(f"M{f(x - 5)} {f(y - 6)} l10 10", sw=2.6, stroke="#a88c55")
    for sx in (-30, 18):
        x0, y1 = cx + sx, y0 + 22
        o += poly([(x0, y1), (x0 + 12, y1), (x0 + 12, y1 + 12), (x0 + 20, y1 + 12), (x0 + 20, y1 + 26), (x0 + 10, y1 + 26),
                   (x0 + 10, y1 + 40), (x0 + 2, y1 + 40), (x0 + 2, y1 + 26), (x0 - 4, y1 + 26), (x0 - 4, y1 + 12), (x0, y1 + 12)],
                  "#fffaf0", sw=2.4)
    return o


def keijiban(season):
    """Tsuru's notice board: two posts, a little gabled roof, a board with pinned papers, one with her red seal."""
    from glyph import text_path

    W, H = 72 * A, 64 * A
    o = shadow(W / 2, H - 8, 120, 10)
    for x in (34, W - 46):
        o += lit_rect(x, 64, 14, H - 70, WOOD, WOODD, WOODL, sw=3.4)
    o += lit_rect(20, 78, W - 40, 112, "#c79a62", "#a87d4a", "#ddb47e")
    o += rect(30, 88, W - 60, 92, "#b38653", sw=2.4)
    papers = [(40, 94, 62, 76, "#fffaf0", -3), (110, 98, 70, 54, "#f3ead8", 2), (190, 92, 56, 80, "#fffaf0", -1),
              (112, 156, 48, 22, "#e9dcc2", 0)]
    for x, y, w, h, fill, rot in papers:
        o += f'<g transform="rotate({rot} {f(x + w / 2)} {f(y + h / 2)})">' + rect(x, y, w, h, fill, sw=2.2)
        for k in range(1, 4):
            if y + 8 + k * 12 < y + h - 6:
                o += path(f"M{x + 8} {y + 8 + k * 12} h{w - 18}", sw=2, stroke="#7d766b")
        o += f'<circle cx="{f(x + w / 2)}" cy="{y + 4}" r="3.4" fill="{VER}" stroke="{INK}" stroke-width="1.4"/></g>'
    o += text_path("お知らせ", 71, 116, 15)
    o += rect(206, 146, 22, 22, VER, sw=1.8, rx=3) + text_path("鶴", 217, 163, 15, fill="#fffaf0")
    roof = f"M6 74 L{W / 2} 22 L{W - 6} 74 L{W - 20} 82 L{W / 2} 40 L20 82 Z"
    o += path(roof, b.ROOF)
    o += path(f"M22 70 L{W / 2} 30", sw=5, stroke=b.ROOFL, extra=' opacity=".8"')
    if season == "hiver":
        o += path(f"M4 72 L{W / 2} 18 L{W - 4} 72 Q{W - 40} 60 {W / 2} 34 Q40 60 4 72 Z", SNOW, sw=2.6)
    return o


def banc(season):
    """A wooden bench on stone feet."""
    W, H = 64 * A, 34 * A
    o = shadow(W / 2, H - 8, 110, 10)
    for x in (26, W - 52):
        o += lit_rect(x, 76, 26, H - 84, STONE, b.STONES, b.STONEL, sw=3)
    o += lit_rect(10, 60, W - 20, 22, WOOD, WOODD, WOODL)
    o += path(f"M20 68 H{W - 20}", sw=2, stroke=WOODD)
    o += lit_rect(14, 22, W - 28, 16, WOOD, WOODD, WOODL, sw=3.4)
    for x in (34, W - 46):
        o += rect(x, 36, 12, 26, WOODD, sw=2.6)
    if season == "hiver":
        o += path(f"M10 62 Q{W / 2} 50 {W - 10} 62 Z", SNOW, sw=2.2) + path(f"M14 24 Q{W / 2} 14 {W - 14} 24 Z", SNOW, sw=2)
    return o


ARROWS = (("いちば", -1, 70, "#e9d3a4"), ("じんじゃ", 0, 34, "#f3ead8"), ("えき", 1, 106, "#e3c697"))


def fleches(season):
    """The crossroads sign: a post with three wooden arrows, いちば to the west, じんじゃ up, えき to the east."""
    from glyph import text_path

    W, H = 48 * A, 72 * A
    cx = W / 2
    o = shadow(cx, H - 8, 46, 8)
    o += lit_rect(cx - 9, 40, 18, H - 46, WOOD, WOODD, WOODL, sw=3.4)
    for word, side, y, fill in ARROWS:
        if side == 0:
            pts = [(cx - 34, y + 34), (cx - 34, y + 10), (cx, y - 14), (cx + 34, y + 10), (cx + 34, y + 34)]
            o += poly(pts, fill, sw=3.2)
            o += text_path(word, cx, y + 26, 17)
        else:
            x0, x1 = (cx + 6, cx + 88) if side > 0 else (cx - 6, cx - 88)
            tip = x1 + side * 18
            pts = [(x0, y), (x1, y), (tip, y + 16), (x1, y + 32), (x0, y + 32)]
            o += poly(pts, fill, sw=3.2)
            o += text_path(word, (x0 + x1) / 2, y + 24, 17)
    if season == "hiver":
        o += path(f"M{f(cx - 36)} 44 Q{f(cx)} 12 {f(cx + 36)} 44 Q{f(cx)} 30 {f(cx - 36)} 44 Z", SNOW, sw=2)
    return o


def guirlande(season):
    """The market's garland: two red posts, a rope and seven paper lanterns, lit at night (light points)."""
    W, H = 416 * A, 96 * A
    o = shadow(32, H - 8, 30, 8) + shadow(1568, H - 8, 30, 8)
    for x in (16, 1552):
        o += lit_rect(x, 40, 32, H - 46, VER, VERD, VERL, sw=3.6)
        o += rect(x - 8, 30, 48, 16, "#2a2a3a", sw=3)
    o += path("M32 56 Q800 150 1568 56", sw=6)
    for i, (x, y, r) in enumerate(lantern_points()):
        X, Y = x * A, y * A
        col = VER if i % 2 == 0 else "#fffaf0"
        o += path(f"M{f(X)} {f(Y - 34)} V{f(Y - 22)}", sw=2.6)
        o += ellipse(X, Y, 18, 24, col, sw=3)
        o += path(f"M{f(X - 16)} {f(Y - 8)} Q{f(X)} {f(Y - 4)} {f(X + 16)} {f(Y - 8)} M{f(X - 16)} {f(Y + 8)} Q{f(X)} {f(Y + 12)} {f(X + 16)} {f(Y + 8)}",
                  sw=1.8, stroke=VERD if col == VER else "#c9b99a")
        o += rect(X - 9, Y - 28, 18, 6, "#2a2a3a", sw=2) + rect(X - 9, Y + 22, 18, 6, "#2a2a3a", sw=2)
        o += ellipse(X - 6, Y - 8, 4, 9, VERL if col == VER else "#ffffff", stroke=False, extra=' opacity=".6"')
    if season == "hiver":
        for x in (16, 1552):
            o += path(f"M{x - 10} 32 Q{x + 16} 18 {x + 42} 32 Z", SNOW, sw=2)
    return o


def lantern_points():
    """The seven lanterns of the garland, in world px, with their halo radius."""
    out = []
    for i in range(7):
        t = (i + 1) / 8
        x = 8 + t * 384
        y = 14 + 4 * 23.5 * t * (1 - t) + 12
        out.append([round(x, 1), round(y, 1), 30])
    return out


def _stall(season, goods):
    """A market stall: a wooden counter on legs, a striped awning on two poles, a price-less sign, its goods."""
    W, H = 104 * A, 72 * A
    o = shadow(W / 2, H - 10, 190, 14)
    for x in (22, W - 34):
        o += lit_rect(x, 40, 12, H - 48, WOOD, WOODD, WOODL, sw=3)
    o += lit_rect(14, 150, W - 28, 112, "#b07c50", "#8a5f3c", "#c9925e")
    for k in range(1, 4):
        o += path(f"M18 {150 + k * 28} H{W - 18}", sw=2, stroke="#7a5236")
    o += rect(8, 140, W - 16, 22, "#c9925e", sw=3.4)
    o += goods
    # awning: alternate vermilion and paper stripes, scalloped edge
    n = 8
    for i in range(n):
        x0 = 4 + i * (W - 8) / n
        x1 = x0 + (W - 8) / n
        col = VER if i % 2 == 0 else "#fffaf0"
        o += poly([(x0 + 6, 26), (x1 + 6, 26), (x1, 66), (x0, 66)], col, sw=2.6)
        o += path(f"M{f(x0)} 66 Q{f((x0 + x1) / 2)} 84 {f(x1)} 66 Z", col, sw=2.6)
    o += path(f"M10 26 H{W + 2}", sw=4)
    if season == "hiver":
        o += path(f"M8 28 Q{W / 2} 6 {W} 28 Z", SNOW, sw=2.4)
    return o


def apple(x, y, r, red=True):
    fill, dark = (APPLE_RED, APPLE_REDD) if red else (APPLE_GREEN, APPLE_GREEND)
    return (f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{fill}" stroke="{INK}" stroke-width="2.6"/>'
            f'<path d="M{f(x + r * .1)} {f(y - r * .2)} A{f(r * .8)} {f(r * .8)} 0 0 1 {f(x + r * .3)} {f(y + r * .75)}" fill="none" stroke="{dark}" stroke-width="{f(r * .35)}" opacity=".5"/>'
            f'<ellipse cx="{f(x - r * .35)}" cy="{f(y - r * .35)}" rx="{f(r * .22)}" ry="{f(r * .3)}" fill="#ffffff" opacity=".55"/>'
            f'<path d="M{f(x)} {f(y - r * .85)} l2 -{f(r * .45)}" stroke="#5a3a28" stroke-width="2.4" stroke-linecap="round"/>'
            f'<path d="M{f(x + 2)} {f(y - r * 1.1)} q8 -6 14 -2 q-6 6 -14 2 Z" fill="#6a9a52" stroke="{INK}" stroke-width="1.4"/>')


def crate(x, y, w, h):
    return lit_rect(x, y, w, h, "#d9b98a", "#b8956a", "#ecd2a8", sw=2.6) + path(f"M{x + 4} {y + h / 2} h{w - 8}", sw=1.6, stroke="#a07c52")


def etal_ringo(season):
    """Obaachan's fruit stall: a crate of red apples, a crate of green ones (「あおりんご」)."""
    goods = crate(36, 112, 150, 40) + crate(230, 112, 150, 40)
    rnd = random.Random(5)
    for k, (x0, red) in enumerate(((44, True), (238, False))):
        for row in range(2):
            for i in range(5 - row):
                x = x0 + 18 + i * 28 + row * 14 + rnd.uniform(-2, 2)
                y = 114 - row * 18 + rnd.uniform(-2, 2)
                goods += apple(x, y, 15, red)
    return _stall(season, goods)


def etal_yasai(season):
    """The vegetable stall: white radishes (daikon), cabbages, a few carrots."""
    goods = crate(36, 116, 150, 36) + crate(230, 116, 150, 36)
    for i in range(4):
        x = 56 + i * 34
        goods += f'<g transform="rotate({-20 + i * 6} {x} 110)">' + ellipse(x, 110, 12, 34, "#f6f1e6", sw=2.6) + \
            path(f"M{x - 8} 80 q-10 -22 -2 -30 M{x} 78 q0 -24 8 -30 M{x + 6} 80 q12 -18 18 -22", sw=4, stroke="#6a9a52") + "</g>"
    for i in range(3):
        x = 262 + i * 44
        goods += f'<circle cx="{x}" cy="112" r="22" fill="#9cc46e" stroke="{INK}" stroke-width="2.6"/>' + \
            path(f"M{x - 16} 104 q16 -12 32 0 M{x - 12} 116 q12 -8 24 0", sw=2, stroke="#5f8f4e")
    return _stall(season, goods)


def etal_sakana(season):
    """The fish stall: fish laid on ice in a shallow box."""
    goods = lit_rect(36, 118, 344, 34, "#d6e6ee", "#b9cfd9", "#ffffff", sw=2.6)
    for i in range(5):
        x, y = 70 + i * 66, 112 + (i % 2) * 8
        goods += f'<g transform="rotate({-8 + (i % 3) * 8} {x} {y})">'
        goods += path(f"M{x - 30} {y} Q{x - 6} {y - 16} {x + 22} {y} Q{x - 6} {y + 14} {x - 30} {y} Z", "#8fa6b8", sw=2.6)
        goods += path(f"M{x + 20} {y} l14 -12 v24 Z", "#7a90a2", sw=2.4)
        goods += f'<circle cx="{x - 20}" cy="{y - 2}" r="3" fill="{INK}"/>' + path(f"M{x - 14} {y - 6} q4 6 0 12", sw=1.6, stroke="#5f7486")
        goods += "</g>"
    return _stall(season, goods)


def fumikiri(season):
    """The level-crossing sign: a black and yellow post with the crossed boards and two red lamps."""
    W, H = 40 * A, 80 * A
    cx = W / 2
    o = shadow(cx, H - 8, 36, 8)
    o += rect(cx - 8, 70, 16, H - 78, "#f3ead8", sw=3)
    for k in range(7):
        o += rect(cx - 6, 80 + k * 30, 12, 15, "#2a2a3a", stroke=False)
    for rot in (28, -28):
        o += f'<g transform="rotate({rot} {cx} 60)">' + rect(cx - 70, 50, 140, 20, "#e8b23a", sw=3) + \
            "".join(rect(cx - 66 + k * 28, 52, 14, 16, "#2a2a3a", stroke=False) for k in range(5)) + "</g>"
    o += rect(cx - 40, 98, 80, 26, "#2a2a3a", sw=2.6, rx=12)
    for x in (cx - 24, cx + 24):
        o += f'<circle cx="{x}" cy="111" r="10" fill="#d8342a" stroke="{INK}" stroke-width="2.4"/>'
    if season == "hiver":
        o += path(f"M{cx - 60} 40 Q{cx} 30 {cx + 60} 40 Z", SNOW, sw=2)
    return o


# id: (drawer, world w, world h, anchor, seasonal, sway, lights)
PROPS = {
    "kusunoki": (kusunoki, 176, 200, (88, 194), True, .5, []),
    "keijiban": (keijiban, 72, 64, (36, 62), True, 0, []),
    "banc": (banc, 64, 34, (32, 31), True, 0, []),
    "fleches": (fleches, 48, 72, (24, 70), True, 0, []),
    "guirlande": (guirlande, 416, 96, (8, 94), True, 0, lantern_points()),
    "etal-ringo": (etal_ringo, 104, 72, (52, 68), True, 0, []),
    "etal-yasai": (etal_yasai, 104, 72, (52, 68), True, 0, []),
    "etal-sakana": (etal_sakana, 104, 72, (52, 68), True, 0, []),
    "fumikiri": (fumikiri, 40, 80, (20, 78), True, 0, [[14, 27.7, 16], [26, 27.7, 16]]),
}
LABELS = {
    "kusunoki": "Le grand camphrier de la place, ceint de sa corde sacrée", "keijiban": "Le panneau d'affichage de Tsuru",
    "banc": "Un banc de bois", "fleches": "Le panneau du carrefour : いちば, じんじゃ, えき",
    "guirlande": "La guirlande de lanternes du marché", "etal-ringo": "L'étal de fruits : pommes rouges et vertes",
    "etal-yasai": "L'étal de légumes", "etal-sakana": "L'étal de poissons", "fumikiri": "Le passage à niveau",
}

"""Le monde: the objects that are words (backend/content/monde/objets.json), drawn as small square icons for the
inventory, the stalls one picks from and the boards one listens to. 48 x 48 CSS px, drawn in 192 units, at
kit.py's line. An object with no drawing yet shows the furoshiki bundle (`furoshiki.svg`): never a broken image.
"""
import props
from build import INK, SNOW, VER, VERD, ellipse, f, lit_rect, path, poly, rect

U = 192  # units of an icon


def _svg(inner, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {U} {U}" width="48" height="48" role="img" '
            f'aria-label="{label}">{inner}</svg>\n')


def _shadow(w=120):
    return f'<ellipse cx="96" cy="172" rx="{w / 2}" ry="10" fill="{INK}" opacity=".16"/>'


def ringo(red):
    return _shadow(100) + props.apple(96, 104, 58, red).replace('stroke-width="2.6"', 'stroke-width="5"').replace(
        'stroke-width="1.4"', 'stroke-width="3"').replace('stroke-width="2.4"', 'stroke-width="5"')


def kago_ringo():
    o = _shadow(160)
    for x, y, red in ((62, 70, True), (100, 60, True), (132, 74, False), (82, 84, True), (118, 88, True)):
        o += props.apple(x, y, 24, red).replace('stroke-width="2.6"', 'stroke-width="3.6"')
    o += path("M40 92 Q96 6 152 92", sw=16) + path("M40 92 Q96 6 152 92", sw=9, stroke="#c9925e")
    o += poly([(26, 92), (166, 92), (148, 168), (44, 168)], "#c9925e", sw=5)
    for k in range(1, 5):
        y = 92 + k * 15
        o += path(f"M{f(28 + k * 3.6)} {y} H{f(164 - k * 3.6)}", sw=3, stroke="#8a5f3c")
    for k in range(1, 8):
        x = 26 + k * 17.5
        o += path(f"M{f(x)} 94 L{f(x + (96 - x) * .14)} 166", sw=2.6, stroke="#a87d4a")
    o += rect(22, 84, 148, 14, "#b07c50", sw=4.4, rx=6)
    return o


def noren():
    from glyph import text_path

    o = _shadow(150)
    o += path("M20 30 H172", sw=12) + path("M20 30 H172", sw=6, stroke="#8a5f3c")
    for i in range(3):
        x = 26 + i * 48
        o += poly([(x, 34), (x + 44, 34), (x + 44, 150), (x, 150)], "#2a3a63", sw=4.4)
        o += path(f"M{x + 4} 40 V146", sw=3, stroke="#34446e")
    o += f'<circle cx="96" cy="92" r="26" fill="none" stroke="#fffaf0" stroke-width="7"/>'
    o += text_path("茜", 96, 103, 28, fill="#fffaf0")
    return o


def sakana():
    o = _shadow(150)
    o += path("M26 100 Q74 48 140 96 Q74 146 26 100 Z", "#8fa6b8", sw=5)
    o += path("M44 108 Q80 128 120 108", sw=3, stroke="#d6e6ee")
    o += path("M136 96 L172 66 L166 98 L174 130 Z", "#7a90a2", sw=5)
    o += path("M70 64 Q86 54 102 64", "#7a90a2", sw=4)
    o += f'<circle cx="52" cy="92" r="9" fill="#fffaf0" stroke="{INK}" stroke-width="3"/><circle cx="54" cy="92" r="4.4" fill="{INK}"/>'
    o += path("M70 80 Q78 98 70 116", sw=3, stroke="#5f7486")
    return o


def yasai():
    o = _shadow(160)
    o += f'<g transform="rotate(-24 70 110)">' + ellipse(70, 110, 22, 60, "#f6f1e6", sw=5) + \
        path("M56 56 q-14 -26 -4 -40 M70 52 q0 -30 10 -40 M82 56 q16 -22 26 -28", sw=7, stroke="#6a9a52") + "</g>"
    o += f'<circle cx="130" cy="122" r="40" fill="#9cc46e" stroke="{INK}" stroke-width="5"/>'
    o += path("M98 110 q32 -22 64 0 M104 132 q26 -14 52 0", sw=4, stroke="#5f8f4e")
    o += f'<g transform="rotate(30 150 70)">' + poly([(140, 40), (162, 40), (151, 110)], "#e2632f", sw=4.4) + \
        path("M146 40 q-6 -14 0 -22 M154 40 q6 -14 0 -22", sw=4, stroke="#6a9a52") + "</g>"
    return o


def furoshiki():
    """The fallback: a wrapped cloth bundle with a blank paper label (the object's name is written beside it)."""
    o = _shadow(150)
    o += path("M40 150 Q24 96 60 76 Q96 60 132 76 Q168 96 152 150 Q96 168 40 150 Z", "#6f9a4a", sw=5)
    o += path("M54 130 Q96 146 138 130", sw=3, stroke="#4f7d43")
    for x, y in ((64, 104), (96, 92), (128, 108), (80, 132), (116, 134)):
        o += f'<circle cx="{x}" cy="{y}" r="6" fill="none" stroke="#d9e8c4" stroke-width="3"/>'
    o += path("M76 76 Q64 40 86 34 Q96 50 96 70 Q96 50 106 34 Q128 40 116 76 Z", "#6f9a4a", sw=5)
    o += rect(104, 128, 54, 30, "#fffaf0", sw=3.6, rx=3) + path("M112 140 h36 M112 148 h26", sw=2.4, stroke="#7d766b")
    return o


# ---------------------------------------------------------------- PR 5: the gifts of the requests of the day

def origami():
    """A paper crane (Tsuru's), folded from red paper."""
    o = _shadow(130)
    o += poly([(28, 118), (96, 96), (164, 118), (96, 150)], "#e0583a", sw=5)
    o += poly([(96, 96), (60, 40), (110, 104)], "#c63a22", sw=4.4)
    o += poly([(96, 96), (150, 52), (100, 106)], "#e0583a", sw=4.4)
    o += poly([(28, 118), (12, 76), (40, 112)], "#c63a22", sw=4) + poly([(164, 118), (184, 86), (152, 116)], "#c63a22", sw=4)
    o += path("M96 98 L96 148", sw=2.4, stroke="#9e2c18")
    return o


def onigiri():
    o = _shadow(140)
    o += path("M96 30 Q150 92 156 132 Q156 160 96 160 Q36 160 36 132 Q42 92 96 30 Z", "#fbf8f0", sw=5)
    o += rect(62, 112, 68, 48, "#1f2a22", sw=4, rx=6)
    o += path("M74 60 Q90 48 104 52", sw=4, stroke="#ffffff")
    for x, y in ((80, 86), (110, 92), (96, 104)):
        o += ellipse(x, y, 3, 2, "#e8e2d2", stroke=False)
    return o


def bentou():
    o = _shadow(160)
    o += rect(28, 70, 136, 90, "#c63a22", sw=5, rx=10)
    o += rect(36, 78, 120, 74, "#fbf3e2", sw=3, rx=6)
    o += path("M96 80 V150", sw=3, stroke="#9e2c18")
    o += ellipse(66, 112, 20, 18, "#ffffff", sw=2.4) + ellipse(66, 110, 5, 5, "#c63a22", stroke=False)
    o += ellipse(122, 100, 16, 10, "#e8b23a", sw=2.4) + ellipse(126, 130, 14, 10, "#6a9a52", sw=2.4)
    o += path("M24 66 Q96 40 168 66", sw=6, stroke="#2a3a63")
    return o


def washi():
    """Sheets of handmade paper, one rolled, for Gen-san's lanterns."""
    o = _shadow(160)
    o += poly([(30, 140), (150, 120), (164, 160), (44, 176)], "#f6efdc", sw=4.4)
    o += poly([(36, 126), (150, 106), (160, 138), (46, 158)], "#efe4c8", sw=4.4)
    o += rect(48, 54, 108, 36, "#f6efdc", sw=4.4, rx=16) + ellipse(152, 72, 10, 18, "#e6d9b8", sw=3.6)
    o += path("M60 64 H140", sw=2.4, stroke="#d9c9a4")
    return o


def ema():
    """A wooden ema plaque with its red cord and a fox drawn on it."""
    o = path("M70 40 Q96 14 122 40", sw=5, stroke="#c63a22")
    o += poly([(40, 60), (96, 34), (152, 60), (152, 160), (40, 160)], "#d9b98a", sw=5)
    o += path("M46 66 L96 42 L146 66", sw=3, stroke="#a8844f")
    o += poly([(76, 128), (80, 90), (92, 104), (100, 104), (112, 90), (116, 128), (96, 142)], "#e0583a", sw=3.6)
    o += path("M60 150 h72", sw=3, stroke="#8a6448")
    return o


def chawan():
    """A tea bowl with frothy green matcha (Yuki's)."""
    o = _shadow(150)
    o += path("M36 84 Q40 160 96 160 Q152 160 156 84 Z", "#3d4a6a", sw=5)
    o += path("M50 120 Q96 136 142 120", sw=3, stroke="#5a6a8e")
    o += ellipse(96, 84, 60, 16, "#8fbf5a", sw=4.4) + ellipse(84, 80, 22, 6, "#b7dc86", stroke=False)
    o += rect(78, 156, 36, 10, "#2a3550", sw=3)
    return o


def enpitsu():
    o = _shadow(150)
    o += f'<g transform="rotate(-30 96 100)">' + rect(30, 86, 112, 28, "#e8b23a", sw=4.4)
    o += poly([(142, 86), (176, 100), (142, 114)], "#f1d6a0", sw=4) + poly([(166, 96), (176, 100), (166, 104)], "#0f1830", stroke=False)
    o += rect(18, 86, 14, 28, "#e0583a", sw=4) + path("M34 100 H140", sw=2.4, stroke="#b8841f") + "</g>"
    return o


def obi():
    """A folded obi sash dyed madder red, a band of indigo through it (Shika's)."""
    o = _shadow(160)
    o += rect(26, 70, 140, 60, "#b8452e", sw=5, rx=6)
    o += rect(26, 90, 140, 20, "#2a3a63", sw=3)
    o += path("M40 80 H150 M40 122 H150", sw=2.4, stroke="#8f3220")
    o += poly([(120, 130), (150, 130), (160, 170), (124, 160)], "#b8452e", sw=4)
    return o


def ishi():
    """A smooth river stone with a white band (Kero's)."""
    o = _shadow(140)
    o += ellipse(96, 112, 62, 44, "#7d8a92", sw=5)
    o += path("M44 110 Q96 86 148 116", sw=10, stroke="#f3ead8")
    o += path("M60 90 Q80 78 104 80", sw=5, stroke="#a9b6be")
    return o


def kitte():
    """A postage stamp with a red torii and the mountain."""
    o = _shadow(130)
    o += rect(46, 40, 100, 120, "#fffaf0", sw=5)
    for k in range(6):
        o += f'<circle cx="{46 + k * 20}" cy="40" r="5" fill="#93ac6e"/><circle cx="{46 + k * 20}" cy="160" r="5" fill="#93ac6e"/>'
    o += rect(58, 52, 76, 96, "#cfe6f0", sw=3)
    o += poly([(62, 140), (96, 80), (130, 140)], "#6f8fa4", sw=3) + poly([(84, 100), (96, 80), (108, 100)], "#ffffff", stroke=False)
    o += rect(74, 118, 44, 6, "#c63a22", stroke=False) + rect(80, 122, 6, 24, "#c63a22", stroke=False) + rect(106, 122, 6, 24, "#c63a22", stroke=False)
    return o


def yakan():
    """Obaachan's old copper kettle (the first thing for Suzu, the winter arc)."""
    o = _shadow(160)
    o += path("M40 150 Q30 90 96 80 Q162 90 152 150 Z", "#c0743e", sw=5)
    o += path("M56 130 Q96 146 136 130", sw=3, stroke="#9a5a2e")
    o += path("M60 100 Q72 92 90 92", sw=5, stroke="#e8a66e")
    o += path("M150 112 Q176 100 182 76", sw=12) + path("M150 112 Q176 100 182 76", sw=6, stroke="#c0743e")
    o += path("M60 84 Q96 20 132 84", sw=8, stroke="#0f1830") + ellipse(96, 78, 16, 8, "#9a5a2e", sw=3)
    return o


OBJETS = {
    "ringo-aka": (lambda: ringo(True), "Une pomme rouge"),
    "ringo-ao": (lambda: ringo(False), "Une pomme verte"),
    "kago-ringo": (kago_ringo, "Un panier de pommes"),
    "noren": (noren, "Un noren indigo marqué 茜"),
    "sakana": (sakana, "Un poisson"),
    "yasai": (yasai, "Des légumes : un radis, un chou, une carotte"),
    "furoshiki": (furoshiki, "Un baluchon de tissu"),
    "origami": (origami, "Une grue en papier"), "onigiri": (onigiri, "Une boule de riz"),
    "bentou": (bentou, "Une boîte à bentō"), "washi": (washi, "Du papier washi"), "ema": (ema, "Une plaque ema"),
    "chawan": (chawan, "Un bol de matcha"), "enpitsu": (enpitsu, "Un crayon"), "obi": (obi, "Une ceinture obi teinte"),
    "ishi": (ishi, "Une jolie pierre de rivière"), "kitte": (kitte, "Un timbre"),
    "yakan": (yakan, "La vieille bouilloire de cuivre d'Obaachan"),
}


def drawings():
    """{file name: svg} for frontend/public/monde/objets/."""
    return {f"{k}.svg": _svg(fn(), label) for k, (fn, label) in OBJETS.items()}

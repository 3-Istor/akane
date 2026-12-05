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


OBJETS = {
    "ringo-aka": (lambda: ringo(True), "Une pomme rouge"),
    "ringo-ao": (lambda: ringo(False), "Une pomme verte"),
    "kago-ringo": (kago_ringo, "Un panier de pommes"),
    "noren": (noren, "Un noren indigo marqué 茜"),
    "sakana": (sakana, "Un poisson"),
    "yasai": (yasai, "Des légumes : un radis, un chou, une carotte"),
    "furoshiki": (furoshiki, "Un baluchon de tissu"),
}


def drawings():
    """{file name: svg} for frontend/public/monde/objets/."""
    return {f"{k}.svg": _svg(fn(), label) for k, (fn, label) in OBJETS.items()}

"""Le monde: the village's buildings seen from the front in three quarters, at kit.py's line (art units, 4 per
world px). The station (its name board あかね, the clock five minutes fast, a bench, the platform's edge), the
two-storey machiya along the square (lattice, noren, hanging sign), your house (the little copper roof of the
bible, its door and letterbox) and a neighbour's house. Each drawer takes the season (snow on the roofs in winter).
"""
import build as b
from build import A, INK, PAPER, SNOW, VER, VERD, WOOD, WOODD, WOODL, ellipse, f, lit_rect, path, poly, rect, shadow

PLASTER, PLASTERS = "#f1e8d6", "#ddd0b8"
DARKWOOD, DARKWOODS = "#4a3426", "#33241a"
COPPER, COPPERD, COPPERL = "#3f8f80", "#2c6a5e", "#6fb8a6"  # verdigris copper
TILE_ROOF, TILE_ROOFD, TILE_ROOFL = b.ROOF, b.ROOFD, b.ROOFL


def roof(x0, x1, y_eave, y_ridge, fill, dark, light, season, overhang=24):
    """A tiled roof seen from the front: a trapezoid with a ridge, tile lines, a light edge, snow in winter."""
    mid = (x0 + x1) / 2
    pts = [(x0 - overhang, y_eave), (x0 + 40, y_ridge), (x1 - 40, y_ridge), (x1 + overhang, y_eave)]
    o = poly(pts, fill)
    n = int((x1 - x0) / 26)
    for i in range(1, n):
        x = x0 + i * (x1 - x0) / n
        top = x0 + 40 + (x - x0) * ((x1 - 40) - (x0 + 40)) / (x1 - x0)
        o += path(f"M{f(top)} {f(y_ridge + 4)} L{f(x + (x - mid) * .08)} {f(y_eave - 4)}", sw=2.2, stroke=dark)
    o += path(f"M{f(x0 - overhang + 8)} {f(y_eave - 6)} H{f(x1 + overhang - 8)}", sw=6, stroke=light, extra=' opacity=".7"')
    o += rect(x0 + 30, y_ridge - 14, x1 - x0 - 60, 18, dark)
    if season == "hiver":
        o += poly([(x0 - overhang + 4, y_eave - 2), (x0 + 42, y_ridge - 8), (x1 - 42, y_ridge - 8), (x1 + overhang - 4, y_eave - 2),
                   (x1 - 10, y_eave - 18), (mid, y_ridge + 20), (x0 + 10, y_eave - 18)], SNOW, sw=2.6)
        for x in range(int(x0 - overhang + 20), int(x1 + overhang - 10), 46):
            o += path(f"M{x} {f(y_eave)} l5 16 l5 -16 Z", "#e6eef4", sw=1.4)
    return o


def lattice(x, y, w, h, color="#3a2a1c", step=14):
    o = rect(x, y, w, h, DARKWOOD, sw=3)
    for k in range(1, int(w / step)):
        o += path(f"M{f(x + k * step)} {y + 2} V{y + h - 2}", sw=2.2, stroke="#8a6448")
    return o


def machiya(season):
    """A two-storey townhouse of the village: dark wood and plaster, lattice front, an indigo noren, a sign."""
    from glyph import text_path

    W, H = 128 * A, 120 * A
    o = shadow(W / 2, H - 10, 240, 16)
    o += lit_rect(30, 230, W - 60, H - 240, PLASTER, PLASTERS, "#fffaf0")
    o += rect(30, 230, W - 60, 22, DARKWOOD, sw=3)
    o += lattice(50, 270, 160, 140)
    o += rect(240, 262, 152, 170, DARKWOODS, sw=3)
    # the noren: three indigo panels with the white mark
    for i in range(3):
        x = 244 + i * 49
        o += poly([(x, 262), (x + 46, 262), (x + 46, 336), (x, 336)], "#2a3a63", sw=2.6)
    o += f'<circle cx="318" cy="300" r="15" fill="none" stroke="#fffaf0" stroke-width="5"/>'
    o += rect(412, 280, 50, 120, "#6b4a2e", sw=3)
    o += path(f"M30 430 H{W - 30}", sw=4)
    # upper floor
    o += roof(30, W - 30, 236, 196, TILE_ROOF, TILE_ROOFD, TILE_ROOFL, season, overhang=18)
    o += lit_rect(60, 110, W - 120, 92, PLASTER, PLASTERS, "#fffaf0")
    o += lattice(90, 126, 140, 60) + lattice(280, 126, 140, 60)
    o += roof(60, W - 60, 116, 54, TILE_ROOF, TILE_ROOFD, TILE_ROOFL, season, overhang=26)
    # the hanging sign
    o += path("M432 252 V266", sw=3) + rect(404, 262, 56, 22, "#d9b98a", sw=2.6) + text_path("みせ", 432, 280, 15)
    return o


def maison(season):
    """Your house: the little house with a copper roof of the bible (an old shed Gen-san renovated), a sliding
    door, a round window, a letterbox where Tsuru writes your name, a pot of flowers."""
    W, H = 128 * A, 120 * A
    o = shadow(W / 2, H - 10, 230, 16)
    o += lit_rect(52, 210, W - 104, H - 222, "#e9dcc2", "#d3c2a2", "#fbf3e2")
    for x in range(64, W - 52, 36):
        o += path(f"M{x} 214 V{H - 16}", sw=2, stroke="#c9b48e")
    o += rect(52, 210, W - 104, 18, WOOD, sw=3)
    # door
    o += rect(150, 270, 120, 186, "#8a5f3c", sw=3.4)
    for k in range(1, 4):
        o += path(f"M152 {270 + k * 46} H268", sw=2.2, stroke="#5a3a28")
    o += path("M210 272 V454", sw=2.6, stroke="#5a3a28")
    o += f'<circle cx="252" cy="364" r="5" fill="#e8b23a" stroke="{INK}" stroke-width="2"/>'
    # round window
    o += f'<circle cx="370" cy="320" r="44" fill="#f6efdc" stroke="{INK}" stroke-width="4"/>'
    o += path("M326 320 H414 M370 276 V364", sw=2.4, stroke="#8a6448")
    o += path("M340 296 Q370 286 398 300", sw=3, stroke="#ffffff", extra=' opacity=".8"')
    # letterbox
    o += lit_rect(84, 300, 40, 52, VER, VERD, b.VERL, sw=3) + rect(90, 310, 28, 5, INK, stroke=False)
    o += path("M104 352 V440", sw=5)
    # flowers
    o += lit_rect(300, 420, 60, 36, "#b07c50", "#8a5f3c", "#c9925e", sw=2.6)
    flower = {"printemps": "#f29ab4", "ete": "#7fa8e0", "automne": "#e8b23a", "hiver": "#c63a22"}[season]
    for x, y in ((314, 404), (330, 396), (346, 406)):
        o += path(f"M{x} {y + 6} V420", sw=2.4, stroke="#4f7d43")
        o += f'<circle cx="{x}" cy="{y}" r="8" fill="{flower}" stroke="{INK}" stroke-width="2"/>'
    # the copper roof
    o += roof(52, W - 52, 220, 110, COPPER, COPPERD, COPPERL, season, overhang=34)
    o += path(f"M{f(W / 2 - 20)} 96 Q{f(W / 2)} 78 {f(W / 2 + 20)} 96", sw=5)
    return o


def maison_b(season):
    """A neighbour's house: plaster and dark wood under a tiled roof, a sliding window, a small garden fence."""
    W, H = 128 * A, 120 * A
    o = shadow(W / 2, H - 10, 230, 16)
    o += lit_rect(48, 200, W - 96, H - 212, PLASTER, PLASTERS, "#fffaf0")
    o += rect(48, 200, W - 96, 18, DARKWOOD, sw=3)
    o += rect(80, 270, 110, 186, DARKWOODS, sw=3.4) + path("M135 272 V454", sw=2.4, stroke="#6b4a35")
    o += lattice(250, 260, 170, 90)
    o += path(f"M250 380 H420", sw=3, stroke=DARKWOOD)
    for x in range(56, W - 48, 30):
        o += rect(x, 440, 12, 30, "#d9c08a", sw=2)
    o += path(f"M50 448 H{W - 50}", sw=3, stroke="#a88c55")
    o += roof(48, W - 48, 210, 96, TILE_ROOF, TILE_ROOFD, TILE_ROOFL, season, overhang=30)
    return o


def eki(season):
    """The village station: a long wooden building, its name board あかね, a round clock (five minutes fast), the
    ticket window, a bench, two lanterns lit at night, and the platform's edge in front."""
    from glyph import text_path

    W, H = 256 * A, 176 * A
    o = shadow(W / 2, H - 12, 480, 20)
    o += lit_rect(60, 330, W - 120, H - 352, "#e9dcc2", "#d3c2a2", "#fbf3e2")
    for x in range(80, W - 60, 48):
        o += path(f"M{x} 336 V{H - 26}", sw=2, stroke="#c9b48e")
    o += rect(60, 330, W - 120, 22, WOOD, sw=3)
    # the entrance: glass doors in a dark frame
    o += rect(410, 420, 204, 256, DARKWOOD, sw=3.4)
    for k in range(4):
        o += rect(420 + k * 48, 432, 40, 232, "#9fc0cc", sw=2.4)
        o += path(f"M{428 + k * 48} 444 L{448 + k * 48} 470", sw=3, stroke="#ffffff", extra=' opacity=".7"')
    # ticket window and timetable
    o += rect(150, 450, 150, 90, "#9fc0cc", sw=3) + rect(150, 540, 150, 18, WOOD, sw=2.6)
    o += path("M225 452 V538", sw=2.4, stroke=DARKWOOD)
    o += rect(700, 430, 120, 150, "#fffaf0", sw=2.6)
    for k in range(6):
        o += path(f"M712 {452 + k * 20} h{60 + (k % 3) * 14}", sw=2, stroke="#7d766b")
    o += text_path("じこくひょう", 760, 446, 13)
    # bench
    o += lit_rect(840, 600, 120, 18, WOOD, WOODD, WOODL, sw=2.6) + rect(850, 618, 10, 40, WOODD, sw=2) + rect(940, 618, 10, 40, WOODD, sw=2)
    # roof and its overhang on posts
    o += roof(40, W - 40, 340, 160, TILE_ROOF, TILE_ROOFD, TILE_ROOFL, season, overhang=36)
    for x in (70, W - 86):
        o += lit_rect(x, 336, 16, H - 356, WOOD, WOODD, WOODL, sw=3)
    # the name board
    o += rect(W / 2 - 150, 230, 300, 78, "#fffaf0", sw=4, rx=6)
    o += rect(W / 2 - 142, 238, 284, 62, "none", sw=2, rx=4)
    o += text_path("あかね", W / 2, 286, 46)
    # the clock over the board
    cx, cy = W / 2, 188
    o += f'<circle cx="{cx}" cy="{cy}" r="30" fill="#fffaf0" stroke="{INK}" stroke-width="4"/>'
    for k in range(12):
        import math
        a = math.radians(k * 30)
        o += path(f"M{f(cx + 24 * math.sin(a))} {f(cy - 24 * math.cos(a))} L{f(cx + 27 * math.sin(a))} {f(cy - 27 * math.cos(a))}", sw=2)
    o += path(f"M{cx} {cy} L{cx + 4} {cy - 20}", sw=3.4) + path(f"M{cx} {cy} L{cx + 15} {cy + 6}", sw=3)
    # lanterns
    for lx in (330, W - 330):
        o += path(f"M{lx} 352 V368", sw=2.6) + ellipse(lx, 394, 18, 24, VER, sw=3)
        o += rect(lx - 9, 366, 18, 6, "#2a2a3a", sw=2) + rect(lx - 9, 416, 18, 6, "#2a2a3a", sw=2)
    # the platform's edge (yellow tactile line)
    o += rect(20, H - 30, W - 40, 22, "#c4bcae", sw=3)
    o += rect(24, H - 26, W - 48, 6, "#e8b23a", stroke=False)
    return o


FACADES = {
    "machiya": (machiya, 128, 120, (64, 116), True, 0, []),
    "maison": (maison, 128, 120, (64, 116), True, 0, []),
    "maison-b": (maison_b, 128, 120, (64, 116), True, 0, []),
    "eki": (eki, 256, 176, (128, 170), True, 0, [[82.5, 98.5, 34], [173.5, 98.5, 34]]),
}
LABELS = {"machiya": "Une maison de ville en bois, son noren indigo", "maison": "Ta maison au petit toit de cuivre",
          "maison-b": "La maison d'un voisin", "eki": "La gare du village, あかね"}

"""Le monde, ma maison (PR 3): the room of your house and its furniture, at kit.py's line.

- `room()`: the room seen from above in three quarters (backend/content/monde/zones/maison.json, 10 x 8 tiles):
  the back wall of warm plaster between dark posts, its beam, a window cut out (the engine draws the sky of the
  hour and the season's view behind it, then the light falling in), the wooden floor and the genkan on the left, six
  tatami on the right with their dark borders. No light baked in: the engine lights the room for the hour.
- `window_view(season)`: what one sees through the window (no sky: the engine paints it): far hills, a branch of
  the season, snow on the sill in winter.
- `FURNITURE`: each object of objets.json that goes in the house, drawn as it stands in the room, in world px
  (`w`, `h`), with its ground anchor, the height of its top for what is put on it (`top`), light points (lit at
  night) and the spout of its steam (`steam`). Pieces that turn have a side view (`<art>-cote`).

Every drawing is also the object's icon in the bag (frontend/public/monde/objets/<art>.svg). build.py rasterizes
the room, the views and the furniture into the WebP atlases `maison@2x` and `maison@3x`.
Design: docs/superpowers/specs/2026-12-05-monde.md (sections 6 and 10).
"""
import random

from build import INK, SNOW, VER, VERD, VERL, WOOD, WOODD, WOODL, ellipse, f, lit_rect, path, poly, rect, shadow

A = 4  # art units per world px
T = 32
PLASTER, PLASTERS, PLASTERL = "#efe2c6", "#dccaa6", "#f8efdc"
POST, POSTD = "#5a3a28", "#3f281b"
TATAMI, TATAMID, TATAMIL = "#cfc58a", "#b5aa6e", "#ddd49e"
HERI = "#2f3d2e"
PLANK, PLANKD, PLANKL = "#b5875a", "#8e6640", "#c99c6e"
STONE, STONED = "#a9a196", "#7d766b"
COPPER = "#3f8f80"


# ---------------------------------------------------------------- the room

def room():
    """320 x 256 world px, drawn in world px (A = 1): the ground of the zone `maison`."""
    W, H = 10 * T, 8 * T
    o = []
    # the wall, with the window cut out (evenodd: the engine draws the sky and the view behind)
    wx0, wy0, wx1, wy1 = 6 * T + 4, 8, 8 * T - 4, 2 * T - 10
    o.append(f'<path d="M0 0 H{W} V{2 * T} H0 Z M{wx0} {wy0} V{wy1} H{wx1} V{wy0} Z" fill="{PLASTER}" fill-rule="evenodd"/>')
    rnd = random.Random(31)
    for _ in range(46):  # the plaster's grain
        x, y = rnd.uniform(4, W - 4), rnd.uniform(14, 2 * T - 8)
        if wx0 - 4 < x < wx1 + 4 and y < wy1 + 4:
            continue
        o.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rnd.uniform(.5, 1.1))}" fill="{PLASTERS}" opacity=".7"/>')
    o.append(rect(0, 0, W, 7, POST, sw=.9))  # the beam under the ceiling (nageshi)
    o.append(rect(0, 5, W, 2, POSTD, stroke=False))
    for x in (0, 4 * T - 3, W - 6):  # posts (hashira)
        o.append(rect(x, 0, 6, 2 * T, POST, sw=.9))
        o.append(rect(x + 1, 1, 1.4, 2 * T - 2, "#7a5238", stroke=False))
    o.append(rect(0, 2 * T - 5, W, 5, POSTD, sw=.9))  # baseboard
    # the window frame: a wooden sill, the shoji bars, a little curtain rail
    o.append(rect(wx0 - 4, wy0 - 3, wx1 - wx0 + 8, 3, POST, sw=.8))
    o.append(rect(wx0 - 6, wy1, wx1 - wx0 + 12, 4, WOODL, sw=.9))
    o.append(f'<rect x="{wx0}" y="{wy0}" width="{wx1 - wx0}" height="{wy1 - wy0}" fill="none" stroke="{POST}" stroke-width="2.4"/>')
    mid = (wx0 + wx1) / 2
    o.append(path(f"M{f(mid)} {wy0} V{wy1}", sw=2, stroke=POST))
    for k in (1, 2):
        y = wy0 + k * (wy1 - wy0) / 3
        o.append(path(f"M{wx0} {f(y)} H{wx1}", sw=.9, stroke=POST))
    o.append(f'<rect x="{wx0}" y="{wy0}" width="{wx1 - wx0}" height="{wy1 - wy0}" fill="none" stroke="{INK}" stroke-width=".9"/>')
    # a soft shade where the wall meets the floor
    o.append(f'<defs><linearGradient id="sh" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{INK}" stop-opacity=".22"/>'
             f'<stop offset="1" stop-color="{INK}" stop-opacity="0"/></linearGradient></defs>')
    # the wooden floor (x 0 to 4 tiles, rows 2 to 6, and row 7 after the genkan)
    o.append(rect(0, 2 * T, 4 * T, 5 * T, PLANK, stroke=False))
    o.append(rect(3 * T, 7 * T, W - 3 * T, T, PLANK, stroke=False))
    for y in range(2 * T + 8, 8 * T, 8):
        x0 = 0 if y < 7 * T else 3 * T
        x1 = 4 * T if y < 7 * T else W
        o.append(path(f"M{x0} {y} H{x1}", sw=.6, stroke=PLANKD))
        for k in range(3):
            jx = x0 + 18 + ((y * 7 + k * 53) % max(1, x1 - x0 - 30))
            o.append(path(f"M{jx} {y - 8} V{y}", sw=.5, stroke=PLANKD))
    for y in range(2 * T + 2, 8 * T, 8):
        x0, x1 = (0, 4 * T) if y < 7 * T else (3 * T, W)
        o.append(path(f"M{x0} {y} H{x1}", sw=.8, stroke=PLANKL, extra=' opacity=".6"'))
    # six tatami (two tiles each) with their borders, laid in the classic pattern
    mats = [(4, 2, 2, 1), (6, 2, 2, 1), (8, 2, 2, 1), (4, 3, 1, 2), (5, 3, 2, 1), (7, 3, 1, 2), (8, 3, 2, 1),
            (5, 4, 2, 1), (8, 4, 2, 1), (4, 5, 2, 1), (6, 5, 1, 2), (7, 5, 2, 1), (9, 5, 1, 2), (4, 6, 2, 1), (7, 6, 2, 1)]
    for x, y, w, h in mats:
        X, Y, Wd, Hd = x * T, y * T, w * T, h * T
        o.append(rect(X + .5, Y + .5, Wd - 1, Hd - 1, TATAMI, sw=.7))
        for k in range(1, (Hd if w > h else Wd) // 3):
            if w > h:
                o.append(path(f"M{X + 2} {Y + k * 3} H{X + Wd - 2}", sw=.35, stroke=TATAMID))
            else:
                o.append(path(f"M{X + k * 3} {Y + 2} V{Y + Hd - 2}", sw=.35, stroke=TATAMID))
        o.append(rect(X + 2, Y + 2, Wd - 4, 2, TATAMIL, stroke=False, extra=' opacity=".7"'))
        if w > h:  # the heri runs along the long sides
            o.append(rect(X + .5, Y + .5, Wd - 1, 2.6, HERI, stroke=False) + rect(X + .5, Y + Hd - 3.1, Wd - 1, 2.6, HERI, stroke=False))
        else:
            o.append(rect(X + .5, Y + .5, 2.6, Hd - 1, HERI, stroke=False) + rect(X + Wd - 3.1, Y + .5, 2.6, Hd - 1, HERI, stroke=False))
    o.append(path(f"M{4 * T} {2 * T} V{7 * T}", sw=1.2))  # the step up onto the tatami
    # the genkan: grey stone, a step lower, the threshold
    o.append(rect(0, 7 * T, 3 * T, T, STONE, sw=.9))
    for k in range(3):
        o.append(rect(k * T + 2, 7 * T + 3, T - 4, T - 6, "#b9b1a5", sw=.6, rx=2))
    o.append(rect(0, 7 * T - 2, 3 * T, 3, POST, sw=.8))
    o.append(f'<rect x="0" y="{2 * T}" width="{W}" height="14" fill="url(#sh)"/>')
    # the front edge of the room
    o.append(rect(0, H - 3, W, 3, POSTD, stroke=False))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
            f'aria-label="Ta maison, la pièce">{"".join(o)}</svg>\n')


WINDOW = (6 * T + 4, 8, 2 * T - 8, 2 * T - 18)  # x, y, w, h of the opening in world px (the engine needs it)


def window_view(season):
    """What one sees through the window: hills, a branch of the season (no sky: the engine paints it)."""
    W, H = WINDOW[2], WINDOW[3]
    hill = {"printemps": "#8fb07a", "ete": "#6f9a5a", "automne": "#b88a4a", "hiver": "#e9eef3"}[season]
    hill2 = {"printemps": "#7a9f68", "ete": "#5f8a4e", "automne": "#a0703a", "hiver": "#d6dfe8"}[season]
    o = [f'<path d="M0 {H * .62} Q{W * .3} {H * .38} {W * .55} {H * .58} T{W} {H * .5} V{H} H0 Z" fill="{hill2}"/>',
         f'<path d="M0 {H * .8} Q{W * .4} {H * .6} {W} {H * .78} V{H} H0 Z" fill="{hill}"/>']
    # a far roof of the village, copper
    o.append(poly([(W * .62, H * .74), (W * .72, H * .64), (W * .82, H * .74)], COPPER, sw=.5))
    o.append(rect(W * .64, H * .74, W * .16, H * .1, "#efe2c6", sw=.5))
    rnd = random.Random(f"fenetre-{season}")
    if season in ("printemps", "automne", "ete"):
        twig = "#5a3a28"
        o.append(path(f"M{W + 2} {H * .12} Q{W * .7} {H * .18} {W * .42} {H * .1}", sw=1.6, stroke=twig))
        o.append(path(f"M{W * .7} {H * .17} Q{W * .62} {H * .3} {W * .5} {H * .34}", sw=1, stroke=twig))
        cols = {"printemps": ("#f4b6c2", "#f9dbe2"), "ete": ("#5f8f4e", "#8db86a"), "automne": ("#c63a22", "#e98a3a")}[season]
        for _ in range(16):
            x, y = rnd.uniform(W * .42, W), rnd.uniform(H * .04, H * .36)
            r = rnd.uniform(1.6, 2.6)
            o.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{rnd.choice(cols)}" stroke="{INK}" stroke-width=".3"/>')
    else:
        o.append(path(f"M{W + 2} {H * .14} Q{W * .7} {H * .2} {W * .44} {H * .12}", sw=1.6, stroke="#5a3a28"))
        o.append(path(f"M{W + 2} {H * .12} Q{W * .7} {H * .16} {W * .44} {H * .09}", sw=1.4, stroke=SNOW))
        o.append(rect(0, H - 3, W, 3, SNOW, stroke=False))
    if season == "ete":  # a wind chime (fūrin) hanging at the top
        o.append(path(f"M{W * .25} 0 V{H * .2}", sw=.4, stroke=INK))
        o.append(f'<path d="M{W * .25 - 3} {H * .2 + 3} Q{W * .25} {H * .2 - 3} {W * .25 + 3} {H * .2 + 3} Z" fill="#cfe6ee" stroke="{INK}" stroke-width=".4"/>')
        o.append(rect(W * .25 - 1, H * .2 + 3, 2, 5, VERL, stroke=False))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
            f'aria-label="La vue par la fenêtre">{"".join(o)}</svg>\n')


# ---------------------------------------------------------------- furniture (drawn in units, A per world px)

SW = 4.2


def tsukue(side=False):
    """The desk Gen-san made: a top of light wood, a drawer with a round pull, four square legs."""
    if side:
        W, H = 40 * A, 72 * A
        o = shadow(W / 2, H - 12, 62, 12)
        o += lit_rect(36, 112, W - 72, 24, WOODL, WOOD, "#d8a878")  # the top, seen along its depth
        o += poly([(36, 112), (W - 36, 112), (W - 44, 82), (44, 82)], "#d8a878")
        for x in (44, W - 60):
            for y in (H - 16,):
                o += lit_rect(x, 136, 16, y - 136, WOOD, WOODD, WOODL, sw=3.4)
        o += rect(56, 140, W - 112, 30, WOODD, sw=3)
        o += path(f"M44 240 H{W - 44}", sw=6, stroke=WOODD)
        return o, W // A, H // A, (20, 68), 30
    W, H = 68 * A, 52 * A
    o = shadow(W / 2, H - 14, 120, 14)
    o += poly([(14, 60), (W - 14, 60), (W - 26, 34), (26, 34)], "#d8a878")  # the top
    o += path(f"M34 40 H{W - 34}", sw=3, stroke="#ecc79a")
    o += lit_rect(14, 60, W - 28, 22, WOODL, WOOD, "#d8a878")
    o += lit_rect(W / 2 - 50, 82, 100, 36, WOOD, WOODD, WOODL)  # the drawer
    o += ellipse(W / 2, 100, 7, 7, "#e8b23a", sw=2.6)
    for x in (20, W - 38):
        o += lit_rect(x, 82, 18, H - 100, WOOD, WOODD, WOODL, sw=3.4)
    return o, W // A, H // A, (34, 46), 27


def isu(color, side=False):
    """A wooden chair with a straight back; red, black (lacquered) or small (a stool-like child's chair)."""
    seat, seatd, seatl = {"aka": (VER, VERD, VERL), "kuro": ("#2a2a3a", "#14141e", "#4a4a62"),
                          "chiisai": ("#b07c50", "#8a5f3c", "#d0a070")}[color]
    small = color == "chiisai"
    W, H = 30 * A, (34 if small else 44) * A
    o = shadow(W / 2, H - 10, 44, 9)
    if side:
        if not small:
            o += lit_rect(W - 34, 14, 12, H - 64, seat, seatd, seatl, sw=3.4)
        o += lit_rect(18, H - 68, W - 36, 14, seat, seatd, seatl)
        o += lit_rect(22, H - 54, 10, 44, seatd, seatd, seat, sw=3) + lit_rect(W - 34, H - 54, 10, 44, seatd, seatd, seat, sw=3)
        return o, W // A, H // A, (15, H // A - 4), 0
    if not small:  # the back, seen behind the seat
        o += lit_rect(20, 14, W - 40, 26, seat, seatd, seatl)
        o += rect(26, 40, 10, 50, seatd, sw=3) + rect(W - 36, 40, 10, 50, seatd, sw=3)
        o += path(f"M30 26 H{W - 30}", sw=2.4, stroke=seatl)
    o += poly([(12, H - 66), (W - 12, H - 66), (W - 20, H - 80), (20, H - 80)], seatl)
    o += lit_rect(12, H - 66, W - 24, 14, seat, seatd, seatl)
    for x in (16, W - 28):
        o += lit_rect(x, H - 52, 12, 42, seatd, seatd, seat, sw=3)
    return o, W // A, H // A, (15, H // A - 4), 0


def teeburu(side=False):
    """A low table (chabudai-like, rectangular) for the tatami."""
    if side:
        W, H = 40 * A, 56 * A
        o = shadow(W / 2, H - 10, 64, 10)
        o += poly([(24, 140), (W - 24, 140), (W - 34, 30), (34, 30)], "#c9925e")
        o += lit_rect(24, 140, W - 48, 16, "#a8743e", "#8a5f3c", "#c9925e")
        o += rect(34, 156, 14, 52, WOODD, sw=3) + rect(W - 48, 156, 14, 52, WOODD, sw=3)
        return o, W // A, H // A, (20, 52), 24
    W, H = 68 * A, 34 * A
    o = shadow(W / 2, H - 10, 124, 12)
    o += poly([(10, 66), (W - 10, 66), (W - 22, 36), (22, 36)], "#c9925e")
    o += path(f"M30 44 H{W - 30}", sw=3, stroke="#e0ae78")
    o += lit_rect(10, 66, W - 20, 16, "#a8743e", "#8a5f3c", "#c9925e")
    for x in (22, W - 40):
        o += lit_rect(x, 82, 18, H - 94, WOODD, WOODD, WOOD, sw=3.2)
    return o, W // A, H // A, (34, 30), 9


def tana():
    """A shelf against the wall: two shelves with books and a little bowl."""
    W, H = 68 * A, 70 * A
    o = shadow(W / 2, H - 12, 124, 12)
    o += lit_rect(10, 20, W - 20, H - 32, WOOD, WOODD, WOODL)
    o += rect(24, 34, W - 48, 86, "#5a3a28", sw=3) + rect(24, 136, W - 48, 86, "#5a3a28", sw=3)
    cols = ["#2a3a63", VER, "#4f7d43", "#e8b23a", "#7a5aa0", "#2a3a63", "#c9925e"]
    x = 30
    for i, c in enumerate(cols):
        w = 14 + (i * 5) % 9
        h = 60 + (i * 13) % 24
        o += rect(x, 120 - h, w, h, c, sw=2.6)
        x += w + 2
    o += ellipse(W - 60, 206, 24, 12, "#efe2c6", sw=3)
    o += path(f"M{W - 84} 206 Q{W - 60} 228 {W - 36} 206", "#efe2c6", sw=3)
    o += rect(30, 168, 60, 52, "#d9b98a", sw=3)
    o += poly([(6, 22), (W - 6, 22), (W - 18, 6), (18, 6)], "#b07c50")
    return o, W // A, H // A, (34, 66), 54


def hako():
    """A wooden box, open on top (things go in it)."""
    W, H = 28 * A, 24 * A
    o = shadow(W / 2, H - 8, 46, 8)
    o += poly([(10, 34), (W - 10, 34), (W - 18, 16), (18, 16)], "#5a3a28")
    o += lit_rect(10, 34, W - 20, H - 44, "#d9b98a", "#b8956a", "#ecd2a8")
    o += path(f"M14 60 H{W - 14}", sw=2.4, stroke="#a07c52")
    return o, W // A, H // A, (14, 22), 8


def yunomi():
    """A teacup of green glaze, steaming (the engine draws the steam)."""
    o = f'<ellipse cx="96" cy="170" rx="56" ry="9" fill="{INK}" opacity=".16"/>'
    o += path("M48 70 L56 160 Q96 176 136 160 L144 70 Z", "#6f9a7a", sw=5)
    o += path("M60 98 Q96 108 132 98", sw=4, stroke="#9cc4a4")
    o += path("M70 120 Q96 128 122 120", sw=3, stroke="#5a8064")
    o += ellipse(96, 70, 48, 12, "#d9e8c4", sw=5)
    o += ellipse(96, 72, 38, 7, "#a8c47a", stroke=False)
    o += path("M58 84 V140", sw=5, stroke="#ffffff", extra=' opacity=".45"')
    return o, 19, 19, (9.5, 17), 0


def nabe():
    """A clay pot (donabe) with its lid, simmering."""
    o = f'<ellipse cx="96" cy="172" rx="76" ry="10" fill="{INK}" opacity=".16"/>'
    o += path("M24 96 Q24 168 96 168 Q168 168 168 96 Z", "#7a4a2c", sw=5)
    o += path("M40 124 Q96 140 152 124", sw=3, stroke="#a8683c")
    o += ellipse(96, 96, 74, 16, "#e3c697", sw=5)
    o += path("M40 88 Q96 44 152 88", "#c9925e", sw=5)
    o += ellipse(96, 52, 14, 8, "#7a4a2c", sw=4)
    o += path("M18 104 h-10 M174 104 h10", sw=8)
    return o, 26, 26, (13, 24), 0


def hana():
    """Flowers in a small vase (ikebana-like): two camellias and a branch."""
    o = f'<ellipse cx="96" cy="174" rx="40" ry="8" fill="{INK}" opacity=".16"/>'
    o += path("M70 104 Q60 140 74 168 H118 Q132 140 122 104 Z", "#2a3a63", sw=5)
    o += path("M80 116 Q96 122 112 116", sw=3, stroke="#5a6a8e")
    o += path("M96 104 Q90 60 60 34 M96 104 Q104 70 132 50 M96 104 V40", sw=4.4, stroke="#4f7d43")
    for x, y, c in ((60, 36, VER), (132, 50, "#f29ab4"), (96, 38, VER)):
        o += f'<circle cx="{x}" cy="{y}" r="16" fill="{c}" stroke="{INK}" stroke-width="4"/><circle cx="{x}" cy="{y}" r="5" fill="#e8b23a"/>'
    o += ellipse(118, 80, 12, 6, "#6a9a52", sw=3)
    return o, 24, 24, (12, 23), 0


def jisho():
    """A thick dictionary, its title in vermilion: 辞書."""
    from glyph import text_path

    o = f'<ellipse cx="96" cy="160" rx="72" ry="9" fill="{INK}" opacity=".16"/>'
    o += poly([(26, 112), (150, 112), (166, 88), (44, 88)], "#f3ead8", sw=5)
    o += lit_rect(26, 112, 124, 40, "#2a3a63", "#1d2a4a", "#3d4f80")
    o += poly([(150, 112), (166, 88), (166, 128), (150, 152)], "#1d2a4a", sw=5)
    o += text_path("辞書", 88, 142, 26, fill="#e8b23a")
    return o, 22, 22, (11, 20), 0


def chouchin():
    """A red paper lantern hanging on the wall (lit at night)."""
    from glyph import text_path

    W, H = 24 * A, 34 * A
    o = path(f"M{W / 2} 0 V18", sw=3)
    o += rect(W / 2 - 18, 14, 36, 10, "#2a2a3a", sw=3)
    o += ellipse(W / 2, 70, 38, 48, VER, sw=4.4)
    for dy in (-30, -12, 6, 24):
        o += path(f"M{W / 2 - 36} {70 + dy} Q{W / 2} {78 + dy} {W / 2 + 36} {70 + dy}", sw=1.8, stroke=VERD)
    o += ellipse(W / 2 - 14, 56, 8, 18, VERL, stroke=False, extra=' opacity=".6"')
    o += text_path("灯", W / 2, 82, 30, fill="#1d1d28")
    o += rect(W / 2 - 18, 116, 36, 10, "#2a2a3a", sw=3)
    return o, W // A, H // A, (W // A // 2, H // A // 2), 0


def omamori():
    """A shrine charm: a little brocade pouch with its knotted cord, 守."""
    from glyph import text_path

    W, H = 16 * A, 22 * A
    o = path(f"M{W / 2 - 8} 4 Q{W / 2} -6 {W / 2 + 8} 4", sw=3, stroke=VER)
    o += f'<path d="M10 22 Q{W / 2} 6 {W - 10} 22 V{H - 6} H10 Z" fill="{VER}" stroke="{INK}" stroke-width="3.6"/>'
    o += rect(16, 30, W - 32, H - 44, "#e8b23a", sw=2.4)
    o += text_path("守", W / 2, 66, 22, fill=VERD)
    return o, W // A, H // A, (W // A // 2, H // A // 2), 0


def ukiyoe():
    """A framed woodblock print: the great wave, Fuji small behind."""
    W, H = 28 * A, 28 * A
    o = rect(4, 4, W - 8, H - 8, "#3f281b", sw=3.6)
    o += rect(12, 12, W - 24, H - 24, "#efe2c6", sw=2)
    o += path(f"M12 {H - 30} Q40 70 70 60 Q92 52 96 74 Q80 70 76 84 Q90 100 {W - 12} {H - 40} V{H - 12} H12 Z", "#2a3a63", sw=2.4)
    o += path("M70 60 Q76 52 84 56 M76 66 Q82 60 90 64", sw=2.6, stroke="#ffffff")
    o += poly([(W - 46, H - 48), (W - 34, H - 64), (W - 22, H - 48)], "#5a6a8e", sw=1.6)
    o += poly([(W - 38, H - 59), (W - 34, H - 64), (W - 30, H - 59)], "#ffffff", stroke=False)
    o += rect(W - 30, 18, 10, 22, VER, sw=1.4)
    return o, W // A, H // A, (W // A // 2, H // A // 2), 0


def kagami():
    """A round mirror on a lacquered stand, catching the light of the window."""
    W, H = 26 * A, 26 * A
    o = ellipse(W / 2, H / 2, 46, 46, "#2a2a3a", sw=4.4)
    o += ellipse(W / 2, H / 2, 38, 38, "#cfe0ea", sw=2.4)
    o += path(f"M{W / 2 - 22} {H / 2 - 4} L{W / 2 + 4} {H / 2 - 28} M{W / 2 - 16} {H / 2 + 10} L{W / 2 + 16} {H / 2 - 22}", sw=5, stroke="#ffffff", extra=' opacity=".75"')
    o += rect(W / 2 - 6, 2, 12, 10, "#e8b23a", sw=2.4)
    return o, W // A, H // A, (W // A // 2, H // A // 2), 0


def kaban():
    """Ken's kind of travel bag: canvas, a leather strap, a ticket tucked in the pocket."""
    W, H = 26 * A, 22 * A
    o = shadow(W / 2, H - 6, 44, 7)
    o += path(f"M30 30 Q{W / 2} -6 {W - 30} 30", sw=7, stroke="#6b4a2e")
    o += path(f"M14 32 Q{W / 2} 22 {W - 14} 32 L{W - 10} {H - 10} H10 Z", "#c9a36a", sw=4.4)
    o += rect(24, 50, W - 48, 26, "#a8823e", sw=3)
    o += rect(30, 40, 22, 14, "#f3ead8", sw=2)
    o += rect(W / 2 - 4, 30, 8, H - 40, "#6b4a2e", stroke=False)
    return o, W // A, H // A, (13, 20), 0


def kasa():
    """A folded paper umbrella (wagasa), leaning, vermilion."""
    W, H = 16 * A, 40 * A
    o = shadow(W / 2, H - 6, 22, 6)
    o += path(f"M{W / 2 + 6} 18 L{W / 2 - 4} {H - 8}", sw=4)
    o += f'<path d="M{W / 2 + 4} 14 Q{W / 2 + 22} 60 {W / 2 + 10} 118 Q{W / 2} 124 {W / 2 - 8} 116 Q{W / 2 - 12} 60 {W / 2 + 4} 14 Z" fill="{VER}" stroke="{INK}" stroke-width="3.6"/>'
    o += path(f"M{W / 2 + 4} 20 Q{W / 2 + 6} 70 {W / 2 + 2} 118", sw=2, stroke=VERD)
    o += rect(W / 2 - 6, 112, 14, 8, "#2a2a3a", sw=2.4)
    return o, W // A, H // A, (8, 38), 0


def denki():
    """A floor lamp of paper and wood (an andon): its glow is lit at night by the engine."""
    W, H = 22 * A, 44 * A
    o = shadow(W / 2, H - 6, 36, 7)
    o += rect(14, 20, W - 28, 112, "#fff3d6", sw=4.2)
    o += path(f"M{W / 2} 20 V132 M14 56 H{W - 14} M14 94 H{W - 14}", sw=2.4, stroke=WOODD)
    o += rect(8, 14, W - 16, 10, WOOD, sw=3)
    o += rect(8, 130, W - 16, 10, WOOD, sw=3)
    for x in (14, W - 22):
        o += rect(x, 140, 8, H - 146, WOODD, sw=2.6)
    o += rect(20, 30, 14, 96, "#ffffff", stroke=False, extra=' opacity=".5"')
    return o, W // A, H // A, (11, 42), 0


# art: (drawer, label, side drawer or None, lights [x, y, r] in world px from the drawing's top left, steam [x, y])
FURNITURE = {
    "tsukue": (lambda: tsukue(), "Un bureau de bois clair", lambda: tsukue(True), [], None),
    "isu-aka": (lambda: isu("aka"), "Une chaise rouge", lambda: isu("aka", True), [], None),
    "isu-kuro": (lambda: isu("kuro"), "Une chaise noire laquée", lambda: isu("kuro", True), [], None),
    "isu-chiisai": (lambda: isu("chiisai"), "Une petite chaise", lambda: isu("chiisai", True), [], None),
    "teeburu": (lambda: teeburu(), "Une table basse", lambda: teeburu(True), [], None),
    "tana": (tana, "Une étagère avec des livres", None, [], None),
    "hako": (hako, "Une boîte de bois ouverte", None, [], None),
    "yunomi": (yunomi, "Une tasse de thé vert", None, [], [9.5, 3]),
    "nabe": (nabe, "Une marmite de terre qui mijote", None, [], [13, 4]),
    "hana": (hana, "Des fleurs dans un vase", None, [], None),
    "jisho": (jisho, "Un dictionnaire, 辞書", None, [], None),
    "chouchin": (chouchin, "Une lanterne de papier rouge, 灯", None, [[12, 18, 34]], None),
    "omamori": (omamori, "Une amulette du sanctuaire, 守", None, [], None),
    "ukiyoe": (ukiyoe, "Une estampe : la grande vague", None, [], None),
    "kagami": (kagami, "Un miroir rond", None, [], None),
    "kaban": (kaban, "Un sac de voyage", None, [], None),
    "kasa": (kasa, "Un parapluie de papier", None, [], None),
    "denki": (denki, "Une lampe de papier (andon)", None, [[11, 18, 46]], None),
}
ICON_UNITS = 192  # the icons of objets.py (apples, fish...) are 192 units, drawn as 48 px squares


def drawings():
    """{name: (svg text, meta)} for every piece of furniture and its side view. `meta` is what art.json keeps under
    `obj:<name>`: w, h, anchor, top (px above the anchor where things lie), lights, steam."""
    out = {}
    for art, (fn, label, side, lights, steam) in FURNITURE.items():
        for name, drawer in ((art, fn), (f"{art}-cote", side)):
            if drawer is None:
                continue
            inner, w, h, anchor, top = drawer()
            units = ICON_UNITS if inner.startswith('<ellipse cx="96"') else None
            vb = f"0 0 {units} {units}" if units else f"0 0 {w * A} {h * A}"
            text = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="{w}" height="{h}" role="img" '
                    f'aria-label="{label}">{inner}</svg>\n')
            meta = {"w": w, "h": h, "anchor": list(anchor), "top": top}
            if lights and name == art:
                meta["lights"] = lights
            if steam and name == art:
                meta["steam"] = steam
            out[name] = (text, meta)
    return out

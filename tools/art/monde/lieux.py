"""Le monde, PR 5 (« Le village entier »): the places the retained words open, at kit.py's line (art units, 4 per
world px), like facades.py. The kissaten of Yuki (its furin in summer), Gen-san's workshop (paper lanterns on the
shelves), the little school (terakoya, the noon bell), the dye house (vats of madder and indigo) and its drying
cloths, Kero's boat, the bell tower of the neighbouring temple (joya no kane), the short garland of a district, and
the small things the secrets hide in (the tanuki teapot, the post box, the stone engraved 茜, the stone frog, Ken's
snowman, the rain cat). Each drawer takes the season. Design: docs/superpowers/specs/2026-12-05-monde.md (PR 5).
"""
import build as b
from build import A, GOLD, GOLDD, INK, SNOW, VER, VERD, VERL, WOOD, WOODD, WOODL, ellipse, f, lit_rect, path, poly, rect, shadow
from facades import DARKWOOD, DARKWOODS, PLASTER, PLASTERS, TILE_ROOF, TILE_ROOFD, TILE_ROOFL, lattice, roof

INDIGO, INDIGOD, INDIGOL = "#2a3a63", "#1d2a4a", "#4a5f92"
MADDER, MADDERD = "#b8452e", "#8f3220"
CREAM = "#fffaf0"
STONE, STONED, STONEL = b.STONE, b.STONES, b.STONEL


def _text(t, x, y, size, fill=INK):
    from glyph import text_path

    return text_path(t, x, y, size, fill=fill)


def _sign(x, y, w, h, text, size):
    return rect(x, y, w, h, "#d9b98a", sw=2.6, rx=3) + _text(text, x + w / 2, y + h / 2 + size * .36, size)


def _lantern(x, y, col, s=1.0):
    o = path(f"M{f(x)} {f(y - 30 * s)} V{f(y - 20 * s)}", sw=2.4)
    o += ellipse(x, y, 15 * s, 20 * s, col, sw=2.8)
    o += path(f"M{f(x - 13 * s)} {f(y - 6 * s)} Q{f(x)} {f(y - 2 * s)} {f(x + 13 * s)} {f(y - 6 * s)}", sw=1.6,
              stroke=VERD if col == VER else "#c9b99a")
    o += rect(x - 8 * s, y - 25 * s, 16 * s, 5 * s, "#2a2a3a", sw=1.8) + rect(x - 8 * s, y + 19 * s, 16 * s, 5 * s, "#2a2a3a", sw=1.8)
    o += ellipse(x - 5 * s, y - 6 * s, 3.4 * s, 8 * s, VERL if col == VER else "#ffffff", stroke=False, extra=' opacity=".6"')
    return o


# ---------------------------------------------------------------- the places

def kissaten(season):
    """Yuki's kissaten near the station: a wooden front with a wide warm window, an indigo awning, the noren with
    the white mark, a small board ユキ, a pot of tea leaves; in summer a furin hangs under the eave."""
    W, H = 128 * A, 120 * A
    o = shadow(W / 2, H - 10, 232, 16)
    o += lit_rect(44, 206, W - 88, H - 218, "#ead7b8", "#d3bd98", "#fbf1dc")
    for x in range(58, W - 44, 30):
        o += path(f"M{x} 212 V{H - 16}", sw=1.8, stroke="#c9ad84")
    o += rect(44, 206, W - 88, 18, WOOD, sw=3)
    # the wide window, warm inside: a table, two cups
    o += rect(72, 262, 190, 128, "#f6d79a", sw=3.4)
    o += rect(72, 262, 190, 128, "#ffe9b8", stroke=False, extra=' opacity=".5"')
    o += path("M167 264 V388", sw=2.6, stroke=DARKWOOD) + path("M74 326 H260", sw=2.2, stroke=DARKWOOD)
    o += rect(96, 350, 56, 10, WOOD, sw=2) + rect(182, 350, 56, 10, WOOD, sw=2)
    o += rect(110, 336, 14, 14, CREAM, sw=1.8, rx=3) + rect(200, 336, 14, 14, CREAM, sw=1.8, rx=3)
    o += path("M86 276 L118 300", sw=4, stroke="#ffffff", extra=' opacity=".7"')
    # the door and its noren
    o += rect(296, 262, 132, 194, DARKWOODS, sw=3.4)
    for i in range(2):
        x = 300 + i * 63
        o += poly([(x, 262), (x + 60, 262), (x + 60, 344), (x, 344)], INDIGO, sw=2.6)
    o += f'<circle cx="362" cy="300" r="15" fill="none" stroke="{CREAM}" stroke-width="5"/>'
    o += path("M352 300 h20", sw=3, stroke=CREAM)
    # the awning over the window, striped
    o += poly([(60, 242), (276, 242), (290, 272), (46, 272)], CREAM, sw=3)
    for k in range(6):
        x0 = 60 + k * 36
        o += poly([(x0, 243), (x0 + 18, 243), (x0 + 16 + 4, 271), (x0 - 2, 271)], INDIGO, stroke=False)
    o += path("M46 272 H290", sw=3)
    # the board ユキ and a pot
    o += path("M450 236 V250", sw=2.6) + _sign(424, 248, 54, 30, "ユキ", 18)
    o += lit_rect(442, 410, 44, 46, "#b07c50", "#8a5f3c", "#c9925e", sw=2.6)
    o += ellipse(464, 404, 26, 10, "#4f7d43", sw=2.4)
    # the roof
    o += roof(44, W - 44, 216, 104, TILE_ROOF, TILE_ROOFD, TILE_ROOFL, season, overhang=32)
    if season == "ete":  # the furin: a glass bell with a paper strip, under the eave
        o += path("M120 222 V236", sw=2) + ellipse(120, 246, 12, 11, "#cfe6f0", sw=2.4)
        o += path("M114 246 q6 -6 12 0", sw=1.6, stroke=VER)
        o += path("M120 256 V266", sw=1.6) + rect(113, 266, 14, 26, "#fff3c4", sw=1.8)
    return o


def atelier(season):
    """Gen-san's workshop: a dark wooden front open on its shelves of paper lanterns (red and white), a long sign
    こうぼう, a pile of shavings, a plank leaning on the wall."""
    W, H = 128 * A, 120 * A
    o = shadow(W / 2, H - 10, 236, 16)
    o += lit_rect(40, 200, W - 80, H - 212, "#5a4030", "#463224", "#7a5a44")
    for x in range(54, W - 40, 34):
        o += path(f"M{x} 206 V{H - 16}", sw=1.8, stroke="#3a281c")
    o += rect(40, 200, W - 80, 18, DARKWOODS, sw=3)
    # the open front: shelves inside, warm
    o += rect(76, 250, 300, 206, "#f0d9a8", sw=3.4)
    o += rect(76, 250, 300, 206, "#ffe7b0", stroke=False, extra=' opacity=".45"')
    for y in (318, 392):
        o += rect(78, y, 296, 10, WOOD, sw=2)
    cols = (VER, CREAM, VER, CREAM, VER)
    for i, x in enumerate(range(110, 360, 58)):
        o += _lantern(x, 294, cols[i % 5], .9)
        o += _lantern(x + 26, 368, cols[(i + 1) % 5], .8)
    o += rect(100, 420, 120, 30, WOOD, sw=2.4)  # the workbench edge
    # a plank leaning, shavings
    o += poly([(410, 456), (428, 456), (452, 256), (440, 254)], WOODL, sw=2.6)
    for k in range(5):
        x = 392 + k * 14
        o += path(f"M{x} 458 q6 -10 12 0", sw=2, stroke="#c9925e")
    # the long sign
    o += rect(150, 214, 212, 34, CREAM, sw=3, rx=4) + _text("こうぼう", 256, 240, 24)
    o += roof(40, W - 40, 210, 98, TILE_ROOF, TILE_ROOFD, TILE_ROOFL, season, overhang=30)
    return o


def terakoya(season):
    """The little school (寺子屋): plaster and wood, shoji windows, an open door on low desks, the small bronze bell
    of noon under the eave, a sign てらこや."""
    W, H = 128 * A, 120 * A
    o = shadow(W / 2, H - 10, 232, 16)
    o += lit_rect(44, 206, W - 88, H - 218, PLASTER, PLASTERS, "#fffaf0")
    o += rect(44, 206, W - 88, 18, DARKWOOD, sw=3)
    # shoji: paper squares in a wooden grid
    for x0 in (70, 330):
        o += rect(x0, 262, 112, 112, "#fbf6ea", sw=3)
        for k in range(1, 4):
            o += path(f"M{x0 + k * 28} 264 V372", sw=1.8, stroke="#8a6448")
            o += path(f"M{x0 + 2} {262 + k * 28} H{x0 + 110}", sw=1.8, stroke="#8a6448")
    # the door, open on low desks and a brush stand
    o += rect(204, 270, 104, 186, "#e9d6b0", sw=3.4)
    o += rect(214, 396, 84, 12, WOOD, sw=2) + rect(220, 408, 8, 22, WOODD, sw=1.6) + rect(284, 408, 8, 22, WOODD, sw=1.6)
    o += path("M240 392 V372 M252 392 V368 M264 392 V374", sw=2.2)
    o += path("M206 272 H306", sw=3)
    # the bell of noon
    o += path("M256 222 V236", sw=2.4) + poly([(242, 236), (270, 236), (276, 262), (236, 262)], GOLD, sw=2.6)
    o += path("M240 256 H272", sw=1.6, stroke=GOLDD) + ellipse(256, 266, 4, 4, GOLDD, sw=1.6)
    o += rect(392, 226, 72, 26, "#d9b98a", sw=2.4, rx=3) + _text("てらこや", 428, 245, 15)
    o += roof(44, W - 44, 216, 100, TILE_ROOF, TILE_ROOFD, TILE_ROOFL, season, overhang=32)
    return o


def someya(season):
    """The dye house (染め物屋): dark wood, an indigo noren marked with a madder circle, two vats in front, one of
    madder red and one of indigo, a sign そめもの."""
    W, H = 128 * A, 120 * A
    o = shadow(W / 2, H - 10, 232, 16)
    o += lit_rect(44, 206, W - 88, H - 218, "#e2d3b6", "#cbb894", "#f6ecd6")
    o += rect(44, 206, W - 88, 18, DARKWOOD, sw=3)
    o += lattice(70, 270, 140, 100)
    o += rect(250, 262, 170, 194, DARKWOODS, sw=3.4)
    for i in range(3):
        x = 254 + i * 55
        o += poly([(x, 262), (x + 52, 262), (x + 52, 350), (x, 350)], INDIGO, sw=2.6)
    o += f'<circle cx="335" cy="304" r="18" fill="{MADDER}" stroke="{CREAM}" stroke-width="4"/>'
    for x, fill, top in ((100, MADDER, MADDERD), (190, INDIGO, INDIGOD)):
        o += lit_rect(x - 40, 392, 80, 64, WOOD, WOODD, WOODL, sw=3)
        o += ellipse(x, 392, 40, 10, top, sw=2.6) + ellipse(x, 393, 32, 6, fill, stroke=False)
        o += path(f"M{x - 40} 420 H{x + 40}", sw=2.4, stroke=WOODD)
    o += rect(392, 226, 76, 26, "#d9b98a", sw=2.4, rx=3) + _text("そめもの", 430, 245, 15)
    o += roof(44, W - 44, 216, 102, TILE_ROOF, TILE_ROOFD, TILE_ROOFL, season, overhang=32)
    return o


def nuno(season):
    """Cloths drying in the wind by the dye house: two poles, a bar, three long cloths (madder, indigo, pale)."""
    W, H = 72 * A, 80 * A
    o = shadow(W / 2, H - 8, 120, 10)
    for x in (24, W - 40):
        o += lit_rect(x, 30, 16, H - 40, WOOD, WOODD, WOODL, sw=2.6)
    o += rect(14, 26, W - 28, 14, WOODD, sw=2.6)
    cloth = {"hiver": (MADDER, INDIGO, "#e9e2d6")}.get(season, (MADDER, INDIGO, "#f1d6a0"))
    for i, col in enumerate(cloth):
        x = 52 + i * 62
        o += poly([(x, 40), (x + 50, 40), (x + 54, 250), (x + 28, 236), (x + 4, 254)], col, sw=2.8)
        o += path(f"M{x + 8} 60 V220", sw=4, stroke="#ffffff", extra=' opacity=".25"')
    if season == "hiver":
        o += poly([(14, 28), (W - 14, 28), (W - 20, 18), (20, 18)], SNOW, sw=2)
    return o


def etabli(season):
    """Gen-san's workbench in front of the workshop: a half-made lantern, tools, and a folded old letter under a
    stone (the letter never sent, bible-lore.md 6.3)."""
    W, H = 72 * A, 44 * A
    o = shadow(W / 2, H - 6, 130, 10)
    o += lit_rect(20, 70, W - 40, 26, WOOD, WOODD, WOODL, sw=3)
    for x in (34, W - 50):
        o += rect(x, 96, 16, H - 104, WOODD, sw=2.4)
    # the frame of a lantern being made: bamboo ribs
    o += ellipse(84, 46, 28, 30, "none", sw=2.6)
    for k in range(-2, 3):
        o += path(f"M{84 + k * 10} 18 Q{84 + k * 16} 46 {84 + k * 10} 74", sw=1.6, stroke="#8a6448")
    # the letter, yellowed, under a small stone
    o += poly([(150, 64), (214, 58), (220, 72), (156, 78)], "#efe2bf", sw=2.4)
    o += path("M164 68 L204 64", sw=1.4, stroke="#a8946a")
    o += ellipse(200, 58, 14, 9, STONE, sw=2.2)
    if season == "hiver":
        o += rect(22, 64, W - 44, 7, SNOW, stroke=False, extra=' opacity=".9"')
    return o


def fune(season):
    """Kero's small boat on the river, moored: a wooden hull, a pole, a shamisen lying on the seat."""
    W, H = 80 * A, 36 * A
    o = ellipse(W / 2, H - 18, 150, 14, "#3f6f84", stroke=False, extra=' opacity=".35"')
    o += poly([(20, 70), (W - 20, 70), (W - 50, 124), (50, 124)], WOOD, sw=3)
    o += rect(30, 66, W - 60, 12, WOODL, sw=2.6)
    o += rect(140, 82, 40, 10, WOODD, sw=2)
    o += path("M60 20 L110 120", sw=5, stroke="#6b4a2e")
    o += ellipse(232, 86, 16, 12, "#e9dcc2", sw=2.2) + path("M246 82 L290 70", sw=3)
    if season == "hiver":
        o += rect(34, 64, W - 68, 6, SNOW, stroke=False)
    return o


def shoro(season):
    """The bell tower of the neighbouring temple, small: four posts, a roof, the great bronze bell (bonshō) and its
    log striker; on the night of 31 December one may strike it (a secret)."""
    W, H = 52 * A, 80 * A
    o = shadow(W / 2, H - 8, 90, 10)
    for x in (24, W - 40):
        o += lit_rect(x, 80, 16, H - 92, WOOD, WOODD, WOODL, sw=2.6)
    o += poly([(68, 112), (140, 112), (148, 226), (60, 226)], "#5f7a6a", sw=3)
    o += path("M64 150 H144 M62 190 H146", sw=2, stroke="#3f5a4a")
    o += ellipse(104, 226, 44, 8, "#3f5a4a", sw=2.4)
    o += path("M104 92 V112", sw=4)
    o += rect(150, 160, 56, 14, WOODL, sw=2.2) + path("M178 120 V160", sw=1.6)
    o += poly([(4, 88), (W - 4, 88), (W - 40, 28), (40, 28)], TILE_ROOF, sw=3)
    o += path(f"M10 84 H{W - 10}", sw=4, stroke=TILE_ROOFL, extra=' opacity=".7"')
    if season == "hiver":
        o += poly([(10, 84), (W - 10, 84), (W - 42, 30), (42, 30)], SNOW, sw=2)
    return o


def guirlande_courte(season):
    """A district's short garland: two red posts and five paper lanterns, lit by the district's retained words
    (GET /api/map), the light points below (one per lantern)."""
    W, H = 192 * A, 96 * A
    o = shadow(32, H - 8, 28, 8) + shadow(W - 32, H - 8, 28, 8)
    for x in (16, W - 48):
        o += lit_rect(x, 40, 32, H - 46, VER, VERD, VERL, sw=3.4)
        o += rect(x - 8, 30, 48, 16, "#2a2a3a", sw=3)
    o += path(f"M32 56 Q{W / 2} 140 {W - 32} 56", sw=5)
    for i, (x, y, _r) in enumerate(short_points()):
        X, Y = x * A, y * A
        o += _lantern(X, Y + 4, VER if i % 2 == 0 else CREAM, 1.05)
    if season == "hiver":
        for x in (16, W - 48):
            o += path(f"M{x - 10} 32 Q{x + 16} 18 {x + 42} 32 Z", SNOW, sw=2)
    return o


def short_points():
    """The five lanterns of a short garland, in world px, with their halo radius."""
    out = []
    for i in range(5):
        t = (i + 1) / 6
        x = 8 + t * 176
        y = 14 + 4 * 21 * t * (1 - t) + 13
        out.append([round(x, 1), round(y, 1), 26])
    return out


def panneau_brume(season):
    """The sign at the edge of the mist: a small wooden board on a stake, 「もう すこし」 (a little more) in two lines,
    a wisp of mist curling at its foot. Never a padlock (bible-lore.md section 7)."""
    W, H = 40 * A, 52 * A
    o = shadow(W / 2, H - 8, 52, 8)
    o += lit_rect(W / 2 - 7, 92, 14, H - 98, WOOD, WOODD, WOODL, sw=3.2)
    o += rect(10, 14, W - 20, 86, "#e6d2a8", sw=3.4, rx=5)
    o += rect(16, 20, W - 32, 5, "#f4e6c6", stroke=False)
    o += _text("もう", W / 2, 52, 26) + _text("すこし", W / 2, 86, 24)
    o += path(f"M8 {H - 22} q18 -14 36 -2 t36 -4 t40 4", sw=4, stroke="#f6f1e6") + path(f"M14 {H - 14} q22 -8 44 0 t50 -2", sw=3, stroke="#ece6da")
    if season == "hiver":
        o += path(f"M10 16 Q{W / 2} 2 {W - 10} 16 Z", SNOW, sw=2.2)
    return o


# ---------------------------------------------------------------- the small things of the secrets

def chagama(season):
    """The tanuki teapot (ぶんぶく茶釜) on Obaachan's stall: an iron kettle with a tanuki's head and tail."""
    W, H = 28 * A, 28 * A
    o = shadow(W / 2, H - 6, 40, 6)
    o += ellipse(56, 72, 40, 30, "#4a4a52", sw=3) + ellipse(44, 62, 12, 8, "#6a6a72", stroke=False, extra=' opacity=".7"')
    o += rect(36, 38, 40, 10, "#3a3a42", sw=2.4)
    o += path("M94 70 q14 -2 10 18 q-6 10 -16 4", "#8a6a4a", sw=2.4)  # the tail
    o += ellipse(26, 56, 16, 14, "#8a6a4a", sw=2.4)  # the head
    o += ellipse(22, 58, 7, 5, "#3a2a1a", stroke=False) + ellipse(30, 58, 7, 5, "#3a2a1a", stroke=False)
    o += ellipse(22, 57, 1.8, 1.8, CREAM, stroke=False) + ellipse(30, 57, 1.8, 1.8, CREAM, stroke=False)
    o += path("M16 44 l4 -6 l4 6 M30 44 l4 -6 l4 6", sw=2)
    return o


def yuubinbako(season):
    """Tsuru's red post box on the square (where a card from Ken sometimes waits, on Mondays)."""
    W, H = 24 * A, 44 * A
    o = shadow(W / 2, H - 6, 34, 6)
    o += lit_rect(20, 40, 56, 116, VER, VERD, VERL, sw=3)
    o += ellipse(48, 40, 28, 10, VER, sw=3) + ellipse(48, 36, 20, 6, VERL, stroke=False, extra=' opacity=".6"')
    o += rect(30, 70, 36, 6, INK, stroke=False)
    o += rect(34, 92, 28, 20, CREAM, sw=1.8) + path("M38 98 h20 M38 104 h14", sw=1.4, stroke="#7d766b")
    o += rect(26, 156, 44, 14, "#2a2a3a", sw=2)
    if season == "hiver":
        o += ellipse(48, 30, 28, 8, SNOW, sw=1.6)
    return o


def ishi_akane(season):
    """A low stone by the path engraved 茜, the village's name; in spring the grass half hides it."""
    W, H = 32 * A, 26 * A
    o = shadow(W / 2, H - 6, 50, 7)
    o += poly([(14, 92), (22, 30), (60, 14), (104, 26), (116, 92)], STONE, sw=3)
    o += path("M30 34 Q40 26 56 22", sw=4, stroke=STONEL)
    o += _text("茜", 66, 74, 40, fill=MADDERD)
    if season in ("printemps", "ete"):
        for x in range(10, 120, 9):
            h = 26 if season == "printemps" else 14
            o += path(f"M{x} 100 l{3 if x % 2 else -3} -{h}", sw=2.4, stroke="#5f7f46")
    if season == "hiver":
        o += path("M22 34 Q60 6 104 28 L100 36 Q60 18 28 40 Z", SNOW, sw=1.6)
    return o


def kaeru_ishi(season):
    """A stone frog near the bridge (かえる: a frog, and to come home), the travellers' good luck charm."""
    W, H = 28 * A, 24 * A
    o = shadow(W / 2, H - 6, 46, 7)
    o += ellipse(56, 64, 42, 26, STONE, sw=3)
    for x in (34, 78):
        o += ellipse(x, 38, 13, 12, STONE, sw=3) + ellipse(x, 38, 5, 5, STONED, stroke=False)
    o += path("M40 70 Q56 80 72 70", sw=2.4)
    o += path("M18 84 q8 -6 16 0 M78 84 q8 -6 16 0", sw=2.4)
    o += path("M30 52 Q44 46 60 48", sw=3, stroke=STONEL)
    if season == "hiver":
        o += path("M18 54 Q56 30 94 54 L90 48 Q56 26 22 48 Z", SNOW, sw=1.6)
    return o


def yukidaruma(season):
    """Ken's snowman on the square, two balls, coal eyes, Ken's orange scarf, a bucket for a hat."""
    W, H = 32 * A, 44 * A
    o = shadow(W / 2, H - 6, 52, 8)
    o += ellipse(64, 128, 46, 40, SNOW, sw=3) + ellipse(52, 116, 22, 16, "#ffffff", stroke=False, extra=' opacity=".7"')
    o += ellipse(64, 66, 32, 30, SNOW, sw=3)
    o += ellipse(54, 62, 4, 4, INK, stroke=False) + ellipse(74, 62, 4, 4, INK, stroke=False)
    o += poly([(64, 70), (84, 74), (64, 76)], "#e8862e", sw=1.6)
    o += path("M38 92 Q64 104 90 92 L92 100 Q64 112 36 100 Z", "#e8862e", sw=2.4) + rect(76, 98, 12, 26, "#e8862e", sw=2.2)
    o += poly([(44, 38), (84, 38), (78, 14), (50, 14)], "#5a7f96", sw=2.6)
    for y in (118, 140):
        o += ellipse(64, y, 3.4, 3.4, INK, stroke=False)
    o += path("M20 110 L2 90 M108 110 L126 92", sw=3, stroke=WOODD)
    return o


def neko(season):
    """A cat sheltering under the kissaten's awning on a rainy day, curled up, one eye open."""
    W, H = 28 * A, 20 * A
    o = shadow(W / 2, H - 4, 44, 6)
    o += ellipse(60, 50, 42, 22, "#8c8c94", sw=3)
    o += path("M98 52 Q112 36 94 30", "none", sw=8, stroke=INK) + path("M98 52 Q112 36 94 30", "none", sw=5, stroke="#8c8c94")
    o += ellipse(30, 42, 18, 15, "#8c8c94", sw=3)
    o += poly([(18, 32), (20, 18), (30, 28)], "#8c8c94", sw=2.4) + poly([(32, 28), (42, 18), (42, 32)], "#8c8c94", sw=2.4)
    o += path("M22 42 q4 3 8 0", sw=2) + ellipse(38, 41, 3, 3.4, "#e8b23a", sw=1.4)
    o += path("M44 46 h14 M44 50 h12", sw=1.2, stroke="#5a5a62")
    return o


LIEUX = {
    # id: (drawer, world w, world h, anchor in world px, seasonal, sway degrees, lights [x, y, radius])
    "kissaten": (kissaten, 128, 120, (64, 116), True, 0, [[41.5, 81, 46]]),
    "atelier": (atelier, 128, 120, (64, 116), True, 0, [[56, 74, 34], [108, 92, 30]]),
    "terakoya": (terakoya, 128, 120, (64, 116), True, 0, []),
    "someya": (someya, 128, 120, (64, 116), True, 0, []),
    "nuno": (nuno, 72, 80, (36, 77), True, 2.4, []),
    "etabli": (etabli, 72, 44, (36, 41), True, 0, []),
    "fune": (fune, 80, 36, (40, 31), True, 0, []),
    "shoro": (shoro, 52, 80, (26, 77), True, 0, []),
    "guirlande-courte": (guirlande_courte, 192, 96, (8, 94), True, 0, short_points()),
    "panneau-brume": (panneau_brume, 40, 52, (20, 50), True, 0, []),
    "chagama": (chagama, 28, 28, (14, 26), False, 0, []),
    "yuubinbako": (yuubinbako, 24, 44, (12, 42), True, 0, []),
    "ishi-akane": (ishi_akane, 32, 26, (16, 24), True, 0, []),
    "kaeru-ishi": (kaeru_ishi, 28, 24, (14, 22), True, 0, []),
    "yukidaruma": (yukidaruma, 32, 44, (16, 42), False, 0, []),
    "neko": (neko, 28, 20, (14, 18), False, 0, []),
}
LABELS = {
    "kissaten": "Le kissaten de Yuki", "atelier": "L'atelier de Gen-san, ses lanternes de papier",
    "terakoya": "La petite école, sa cloche de midi", "someya": "La teinturerie, ses cuves de garance et d'indigo",
    "nuno": "Des tissus teints qui sèchent au vent", "etabli": "L'établi de Gen-san et une vieille lettre",
    "fune": "Le bateau de Kero", "shoro": "Le clocher du temple voisin", "guirlande-courte": "Une guirlande de lanternes", "panneau-brume": "Le panneau de la brume : もう すこし",
    "chagama": "La théière tanuki", "yuubinbako": "La boîte aux lettres", "ishi-akane": "Une pierre gravée 茜",
    "kaeru-ishi": "Une grenouille de pierre", "yukidaruma": "Le bonhomme de neige de Ken", "neko": "Un chat à l'abri",
}

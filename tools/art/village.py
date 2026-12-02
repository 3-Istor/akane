"""The village square (村の広場): the backdrop of the Village tab.

Run: cd tools/art && python3 village.py

Writes frontend/src/art/scene-village.svg (viewBox 0 0 780 460): dusk over the
hills and a small torii, two machiya with lit shoji and noren, a notice board
(the square's own), cedars, a garland of paper lanterns that sway and glow, and
an open ground in the lower third where the app stands the learners' avatars.
"""
import os

import kit
from kit import INK, ln
import b3
import export

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "frontend", "src", "art")
W, H = 780, 460
VER, VERS, PAPER, WARM = "#c63a22", "#97291a", "#f3ead8", "#fffaf0"
WOOD, WOODS, ROOF, ROOFS = "#6b4a2e", "#4f3520", "#3d4660", "#2a3248"
LIT = "#f7c35a"


def poly(pts, fill, sw=2.6):
    return b3.poly(pts, fill, sw=sw)


def sky():
    s = ('<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a3a63"/>'
         '<stop offset=".45" stop-color="#7a5a78"/><stop offset=".78" stop-color="#e9a27a"/><stop offset="1" stop-color="#f3c99a"/>'
         '</linearGradient></defs>')
    s += f'<rect width="{W}" height="{H}" fill="url(#sky)"/>'
    s += "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff6e6" opacity=".8"/>' for x, y, r in
                 ((60, 30, 1.6), (150, 54, 1.2), (250, 22, 1.4), (520, 40, 1.2), (640, 20, 1.6), (720, 60, 1.1), (420, 18, 1)))
    s += f'<path d="M610 74 A22 22 0 1 1 588 50 A17 17 0 1 0 610 74 Z" fill="#f6e2b0" stroke="{INK}" stroke-width="2"/>'
    # hills, the far torii on the right one
    s += '<path d="M0 230 L80 196 L170 214 L260 172 L360 206 L450 180 L560 210 L660 168 L780 200 V300 H0 Z" fill="#8a7390"/>'
    s += f'<g transform="translate(0 0)">{b3.torii(486, 196, .11, "#b8543c", "#9a4430", "#5a4a60", sw=1.2)}</g>'
    s += '<path d="M0 262 L120 236 L240 252 L330 228 L470 254 L600 232 L780 250 V320 H0 Z" fill="#6d5f7c"/>'
    s += '<g class="mi"><path d="M-30 262 H420 a10 10 0 0 1 0 20 H-30 Z M480 250 H820 V268 H480 a9 9 0 0 1 0 -18 Z" fill="#f3d8c0" opacity=".45"/></g>'
    return s


def cedar(x, base, h, w):
    return b3.cedar(x, base, h, w, "#4f7556", "#2f4a3a")


def machiya(x0, x1, base, sign, flip=False):
    """A two-storey town house: tiled roof, wooden lattice, lit shoji, a noren with a kanji."""
    g = ""
    top, mid = base - 150, base - 82
    g += poly([(x0, base), (x1, base), (x1, top + 20), (x0, top + 20)], WOOD)
    g += poly([(x0 + 4, top + 26), (x1 - 4, top + 26), (x1 - 4, mid - 10), (x0 + 4, mid - 10)], "#e9c98f", 2)
    g += "".join(ln(f"M{x} {top + 26} V{mid - 10}", c=WOODS, w=2.2) for x in range(int(x0) + 14, int(x1) - 4, 10))
    g += f'<g class="gl"><rect x="{x0 + 6}" y="{top + 28}" width="{x1 - x0 - 12}" height="{mid - top - 40}" fill="{LIT}" opacity=".35"/></g>'
    # upper roof
    g += poly([(x0 - 14, top + 24), (x1 + 14, top + 24), (x1 - 6, top), (x0 + 6, top)], ROOF)
    g += "".join(ln(f"M{x} {top + 2} L{x + (6 if flip else -6)} {top + 22}", c=ROOFS, w=1.8) for x in range(int(x0) + 10, int(x1), 9))
    # lower eave
    g += poly([(x0 - 18, mid + 6), (x1 + 18, mid + 6), (x1 + 4, mid - 12), (x0 - 4, mid - 12)], ROOF)
    g += "".join(ln(f"M{x} {mid - 10} V{mid + 4}", c=ROOFS, w=1.6) for x in range(int(x0) - 8, int(x1) + 12, 8))
    # ground floor: lattice and a lit doorway with its noren
    door_w = (x1 - x0) * .42
    dx = x1 - door_w - 10 if not flip else x0 + 10
    g += f'<rect x="{dx}" y="{mid + 12}" width="{door_w}" height="{base - mid - 12}" fill="{LIT}" stroke="{INK}" stroke-width="2.4"/>'
    g += ln(f"M{dx + door_w / 2} {mid + 12} V{base}", c="#d39a3a", w=2)
    nx = dx + 2
    for i in range(3):
        px = nx + i * (door_w - 4) / 3
        g += f'<g class="sw" style="transform-origin:50% 0%;animation-delay:{-i * .7}s">'
        g += poly([(px, mid + 12), (px + (door_w - 4) / 3 - 1, mid + 12), (px + (door_w - 4) / 3 - 1, mid + 44), (px, mid + 44)], "#2a3a63", 2)
        g += '</g>'
    g += f'<text x="{dx + door_w / 2}" y="{mid + 36}" text-anchor="middle" font-size="18" fill="{PAPER}">{sign}</text>'
    lx = x0 + 6 if not flip else dx + door_w + 6
    lw = (x1 - x0) - door_w - 22
    g += poly([(lx, mid + 14), (lx + lw, mid + 14), (lx + lw, base - 4), (lx, base - 4)], WOODS, 2.2)
    g += "".join(ln(f"M{x} {mid + 16} V{base - 6}", c="#8a6040", w=2) for x in range(int(lx) + 6, int(lx + lw), 7))
    return g


def notice_board(cx, base):
    """高札: the square's notice board, a few papers pinned on it."""
    g = ln(f"M{cx - 44} {base} V{base - 96} M{cx + 44} {base} V{base - 96}", c=INK, w=9)
    g += ln(f"M{cx - 44} {base} V{base - 96} M{cx + 44} {base} V{base - 96}", c=WOOD, w=5)
    g += poly([(cx - 58, base - 94), (cx + 58, base - 94), (cx + 48, base - 116), (cx - 48, base - 116)], ROOF, 2.4)
    g += poly([(cx - 40, base - 92), (cx + 40, base - 92), (cx + 40, base - 44), (cx - 40, base - 44)], "#8a5f3c", 2.4)
    for i, (px, py, rot) in enumerate(((-30, -86, -4), (-2, -88, 3), (22, -84, -2))):
        g += f'<g transform="rotate({rot} {cx + px + 10} {base + py + 16})">'
        g += poly([(cx + px, base + py), (cx + px + 20, base + py), (cx + px + 20, base + py + 32), (cx + px, base + py + 32)], WARM, 1.8)
        g += ln(f"M{cx + px + 4} {base + py + 8} h12 M{cx + px + 4} {base + py + 14} h10 M{cx + px + 4} {base + py + 20} h12", c="#9c937f", w=1.4)
        g += f'<circle cx="{cx + px + 10}" cy="{base + py + 2}" r="2" fill="{VER}"/></g>'
    g += f'<text x="{cx}" y="{base - 99}" text-anchor="middle" font-size="14" fill="{LIT}">広場</text>'
    return g


def lanterns():
    """A garland of chochin across the top, swaying and glowing."""
    rope = "M-10 34 Q195 92 390 52 Q585 12 790 70"
    g = ln(rope, c=INK, w=3)
    import math

    def y_at(x):
        # the rope, sampled: two quadratic arcs
        if x <= 390:
            t = (x + 10) / 400
            return (1 - t) ** 2 * 34 + 2 * (1 - t) * t * 92 + t * t * 52
        t = (x - 390) / 400
        return (1 - t) ** 2 * 52 + 2 * (1 - t) * t * 12 + t * t * 70

    for i, x in enumerate(range(40, 780, 74)):
        y = y_at(x)
        col, sh = (VER, VERS) if i % 3 else (WARM, "#e2d4bc")
        g += f'<g class="sw" style="transform-origin:{x}px {y:.0f}px;transform-box:view-box;animation-delay:{-i * .45:.2f}s">'
        g += ln(f"M{x} {y:.0f} V{y + 8:.0f}", c=INK, w=2)
        g += f'<rect x="{x - 8}" y="{y + 7:.0f}" width="16" height="4" rx="1.4" fill="{INK}"/>'
        g += f'<g class="gl" style="animation-delay:{-i * .3:.1f}s"><circle cx="{x}" cy="{y + 26:.0f}" r="22" fill="{LIT}" opacity=".22"/></g>'
        g += f'<ellipse cx="{x}" cy="{y + 25:.0f}" rx="13" ry="15" fill="{col}" stroke="{INK}" stroke-width="2.4"/>'
        g += f'<path d="M{x + 4} {y + 11:.0f} Q{x + 14} {y + 25:.0f} {x + 4} {y + 39:.0f} Q{x + 12} {y + 25:.0f} {x + 4} {y + 11:.0f} Z" fill="{sh}"/>'
        g += ln(f"M{x - 12} {y + 20:.0f} Q{x} {y + 23:.0f} {x + 12} {y + 20:.0f} M{x - 12} {y + 30:.0f} Q{x} {y + 33:.0f} {x + 12} {y + 30:.0f}", c=INK, w=1.2, extra=' opacity=".45"')
        g += f'<rect x="{x - 7}" y="{y + 39:.0f}" width="14" height="4" rx="1.4" fill="{INK}"/>'
        g += '</g>'
    return g


def ground():
    g = f'<path d="M0 300 Q390 282 780 300 V460 H0 Z" fill="#c9a27a" stroke="{INK}" stroke-width="3"/>'
    g += '<path d="M0 330 Q390 314 780 330 V460 H0 Z" fill="#d6b48a"/>'
    # paving stones, lighter toward the middle where the lantern light falls
    import random
    rnd = random.Random(7)
    for row, y in enumerate(range(338, 460, 22)):
        off = 0 if row % 2 else 30
        for x in range(-30 + off, 800, 60):
            w = 48 + rnd.randint(-6, 6)
            g += f'<rect x="{x}" y="{y}" width="{w}" height="16" rx="5" fill="#e3c69c" stroke="#a8825c" stroke-width="1.6"/>'
    g += '<ellipse cx="390" cy="392" rx="300" ry="54" fill="#fff2d6" opacity=".22"/>'
    g += "".join(ln(f"M{x} {y} l-3 -9 M{x + 5} {y} l1 -11 M{x + 10} {y} l4 -8", c="#5a7444", w=2.2)
                 for x, y in ((14, 312), (120, 306), (640, 306), (752, 314)))
    return g


def scene():
    o = sky()
    o += cedar(30, 300, 230, 52) + cedar(752, 300, 250, 56)
    o += machiya(64, 214, 306, "茶")
    o += machiya(566, 716, 306, "本", flip=True)
    o += notice_board(390, 300)
    o += ground()
    o += lanterns()
    return o


if __name__ == "__main__":
    kit.LIGHT = None
    name, used = export.build("scene-village.svg", "village", scene(), f"0 0 {W} {H}",
                              "La place du village au crépuscule : guirlande de lanternes, maisons aux noren, panneau du village, torii sur la colline")
    print(name, os.path.getsize(os.path.join(ART, name)), used)

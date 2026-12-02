"""Home-made stickers for la place and the village: 21 animated SVGs.

Run: cd tools/art && python3 stickers.py

Writes frontend/src/art/sticker-<id>.svg (viewBox 0 0 240 240). Character
stickers: a paper disc in a soft colour, the character (the avatar drawing,
neck cloth in vermilion) and a prop or a gesture. Word stickers: a wooden ema
plaque with the word, its kanji-free kana drawn as paths (glyph.py), a seal.
Animations are CSS keyframes inside each file, cut under prefers-reduced-motion
(export.build). The ids must match backend/app/services/stickers.py and
frontend/src/lib/stickers.js; `--sheet` writes /tmp/akane-stickers-sheet.html.
"""
import os
import sys

import kit
from kit import INK, ln, part
import cast2
from cast2 import BND, BNDS
import avatars
import b5
import export
from glyph import F as FONT, GS, CM, UPM

ART = avatars.ART
VER, VERS, PAPER, WARM = "#c63a22", "#97291a", "#f3ead8", "#fffaf0"

# Gestures the other files do not use. Registered here only: export.py's own files stay identical.
EXTRA_KF = {
    "wave": ("wv", "transform-box:fill-box;transform-origin:20% 95%;animation:{k} 1.3s ease-in-out infinite",
             "0%,100%{transform:rotate(-12deg)}50%{transform:rotate(16deg)}"),
    "clap-l": ("cpl", "animation:{k} .9s ease-in-out infinite",
               "0%,100%{transform:translateX(-8px)}45%,55%{transform:translateX(3px)}"),
    "clap-r": ("cpr", "animation:{k} .9s ease-in-out infinite",
               "0%,100%{transform:translateX(8px)}45%,55%{transform:translateX(-3px)}"),
    "bow": ("bow", "transform-box:fill-box;transform-origin:50% 100%;animation:{k} 2.8s ease-in-out infinite",
            "0%,25%,100%{transform:translateY(0) scale(1,1)}45%,65%{transform:translateY(9px) scale(1.02,.94)}"),
    "bob": ("bob", "animation:{k} 1.9s ease-in-out infinite",
            "0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}"),
    "wobble": ("wob", "transform-box:fill-box;transform-origin:50% 0%;animation:{k} 2.6s ease-in-out infinite",
               "0%,100%{transform:rotate(-4deg)}50%{transform:rotate(4deg)}"),
    "note": ("nt", "animation:{k} 2.2s ease-out infinite",
             "0%{opacity:0;transform:translate(0,8px)}25%{opacity:1}100%{opacity:0;transform:translate(12px,-26px)}"),
}
for name, spec in EXTRA_KF.items():
    export.KF[name] = spec
    export.SHORT[spec[0]] = name


def vermilion(s):
    """The avatar's neck cloth (sentinels) in the default vermilion."""
    return s.replace(f'fill="{BNDS}"', f'fill="{VERS}"').replace(f'fill="{BND}"', f'fill="{VER}"')


def light():
    kit.LIGHT = dict(lx=-.7, ly=-.7, col="#fff8ea", op=.38, k=4)
    kit.SHDX = 6


def disc(col):
    """The sticker's paper: a soft disc, a warm white die-cut rim, an ink line."""
    return (f'<circle cx="124" cy="128" r="104" fill="{INK}"/>'
            f'<circle cx="120" cy="124" r="104" fill="{WARM}" stroke="{INK}" stroke-width="3"/>'
            f'<circle cx="120" cy="124" r="94" fill="{col}"/>')


def star(x, y, r, c, delay=0):
    return b5.star(x, y, r, c, delay=delay)


def at(inner, x=20, y=0, s=1.0, cls=""):
    g = f'<g transform="translate({x} {y}) scale({s})">{inner}</g>'
    return f'<g class="{cls}">{g}</g>' if cls else g


def steam(x, y, n=2, col=WARM):
    out = ""
    for i in range(n):
        cls = "st" if i == 0 else ("st st2" if i == 1 else "st st3")
        dx = x + i * 12
        out += f'<path class="{cls}" d="M{dx} {y} q-6 -8 0 -16 q6 -8 0 -16" fill="none" stroke="{col}" stroke-width="3.6" stroke-linecap="round"/>'
    return out


def note(x, y, delay=0, col=INK):
    return (f'<g class="nt" style="animation-delay:{delay}s"><ellipse cx="{x}" cy="{y}" rx="6" ry="4.6" fill="{col}" transform="rotate(-20 {x} {y})"/>'
            + ln(f"M{x + 5} {y - 1} V{y - 22} q6 3 9 9", c=col, w=2.6) + '</g>')


# ---------------- props, drawn around the paws (100, 186) of the avatar space ----------------
def paw(x, y, fill, shade):
    return (f'<ellipse cx="{x}" cy="{y}" rx="10" ry="9" fill="{fill}" stroke="{INK}" stroke-width="3"/>'
            f'<ellipse cx="{x - 2}" cy="{y + 3}" rx="5.5" ry="4" fill="{shade}"/>')


def book():
    return (f'<path d="M66 176 Q84 168 100 176 Q116 168 134 176 L134 204 Q116 196 100 204 Q84 196 66 204 Z" fill="{WARM}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
            f'<path d="M100 176 V204" stroke="{INK}" stroke-width="2.4"/>'
            + ln("M72 182 Q84 177 94 182 M72 189 Q84 184 94 189 M106 182 Q116 177 128 182 M106 189 Q116 184 128 189", c="#9c937f", w=1.8)
            + f'<path d="M62 204 Q82 196 100 206 Q118 196 138 204 L138 208 Q118 200 100 210 Q82 200 62 208 Z" fill="#2a3a63" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>')


def paper():
    """Tsuru holds her own brush (cast2): the sheet she just wrote on, the ink appearing."""
    return (f'<path d="M96 196 L176 190 L178 222 L98 228 Z" fill="{WARM}" stroke="{INK}" stroke-width="2.8" stroke-linejoin="round"/>'
            f'<g class="ink"><text x="137" y="219" text-anchor="middle" font-size="24" fill="{INK}">あ</text></g>')


def towel():
    return (f'<path d="M64 58 Q100 40 136 58 L132 72 Q100 60 68 72 Z" fill="{WARM}" stroke="{INK}" stroke-width="2.8" stroke-linejoin="round"/>'
            + ln("M74 62 Q100 52 126 62", c="#8fb0d0", w=2.2) + ln("M76 67 Q100 57 124 67", c="#8fb0d0", w=2.2))


def onsen_water():
    return (f'<path d="M8 212 Q40 200 72 212 Q104 224 136 212 Q168 200 200 212 V250 H8 Z" fill="#8fb0d0" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
            + ln("M28 224 q10 -5 20 0 M120 228 q10 -5 20 0 M164 220 q8 -4 16 0", c=WARM, w=2.4))


def bento():
    return (f'<rect x="68" y="176" width="64" height="34" rx="5" fill="{VER}" stroke="{INK}" stroke-width="3"/>'
            f'<rect x="68" y="176" width="64" height="9" fill="{VERS}" stroke="{INK}" stroke-width="2.4"/>'
            f'<path d="M100 166 C92 166 88 174 92 178 C96 182 104 182 108 178 C112 174 108 166 100 166 Z" fill="#2a3a63" stroke="{INK}" stroke-width="2.4"/>'
            f'<path d="M86 176 L100 172 L114 176" fill="none" stroke="#2a3a63" stroke-width="5" stroke-linecap="round"/>'
            + "".join(f'<circle cx="{x}" cy="{y}" r="1.6" fill="{WARM}"/>' for x in range(76, 130, 8) for y in (194, 202)))


def fish():
    body = "M58 186 C74 170 116 168 134 184 C116 200 74 202 58 186 Z"
    return (f'<path d="M132 184 L156 170 L152 186 L156 202 Z" fill="#7d93a8" stroke="{INK}" stroke-width="2.8" stroke-linejoin="round"/>'
            + part("fi", "body", body, "#9fb4c6", f'<path d="M50 188 C80 196 110 196 140 186 V210 H50 Z" fill="#7d93a8"/>', sw=2.8)
            + f'<circle cx="74" cy="182" r="3.4" fill="{INK}"/><circle cx="73" cy="181" r="1" fill="{WARM}"/>'
            + ln("M88 176 q4 8 0 18", c="#5f7489", w=2) + ln("M104 180 q6 -4 12 0 M106 188 q6 -4 12 0", c="#e8f0f4", w=1.8))


def ladle_steam():
    return steam(168, 90, 3)


def ramen_held():
    return f'<g transform="translate(20 140)">{avatars.acc_ramen()}</g>'


# ---------------- the stickers ----------------
def kon_wave(p):
    K = kit.KO
    front = (f'<path d="M100 160 C104 165 105 168 103 171 C102 173 101 173 100 173 C99 173 98 173 97 171 C95 168 96 165 100 160 Z" fill="{PAPER}"/>'
             + paw(83, 184, K["O"], K["D"]))
    arm = (f'<g class="wv">' + part(p, "arm", "M118 168 C126 150 136 128 146 112 L160 120 C152 138 140 160 130 176 Z", K["O"],
                                    f'<path d="M140 100 H170 V180 H140 Z" fill="{K["OS"]}"/>')
           + f'<ellipse cx="153" cy="110" rx="12" ry="11" fill="{K["C"]}" stroke="{INK}" stroke-width="3"/>'
           + f'<ellipse cx="153" cy="106" rx="4" ry="3" fill="{K["B"]}"/></g>')
    k = kit.kon(p, "A", False, pose=dict(eyes="happy", mouth="open", paws=False, front=front + arm))
    return disc("#f6d2b0") + at(k, 20, 2) + star(200, 54, 10, "#e8b23a") + star(36, 70, 8, VER, .5)


def kon_tea(p):
    return disc("#cfd3e6") + at(b5.done(p), -6, -22)


def kon_stamp(p):
    return disc("#f2c4b4") + at(b5.stamp(p), -6, -26, 1.0)


def ken_eat(p):
    c = vermilion(avatars.av_ken(p)) + ramen_held() + steam(88, 162, 2)
    return disc("#f3dca6") + at(c, 20, 0, cls="bob")


def yuki_clap(p):
    W, WS = "#fbf7ef", "#dcd3c3"
    c = vermilion(avatars.av_yuki(p))
    paws = f'<g class="cpl">{paw(86, 178, W, WS)}</g><g class="cpr">{paw(114, 178, W, WS)}</g>'
    return (disc("#d8e4c8") + at(c + paws, 20, 0) + star(44, 74, 10, "#e8b23a") + star(198, 64, 9, VER, .4)
            + star(206, 150, 7, "#e8b23a", .8))


def obaachan_ladle(p):
    c = kit.baachan(p, False, ladle=True)
    return disc("#e9d6bc") + at(c + ladle_steam(), 20, 0)


def gensan_lantern(p):
    return disc("#cbd3e8") + at(kit.gen(p, False, lantern=True), 16, 0)


def mike_book(p):
    return disc("#f1d6d0") + at(vermilion(cast2.mike(p, False)) + book(), 20, 0)


def shika_bow(p):
    petals = "".join(f'<g class="sw" style="animation-delay:{d}s"><path d="M{x} {y} q8 -8 14 2 q-8 8 -14 -2 Z" fill="#f2b8b0" stroke="{INK}" stroke-width="1.8"/></g>'
                     for x, y, d in ((40, 60, 0), (196, 92, .8), (186, 40, 1.4)))
    return disc("#e4dcc0") + petals + at(vermilion(cast2.shika(p, False)), 20, 0, cls="bow")


def kero_shamisen(p):
    return (disc("#cfe0c2") + at(vermilion(cast2.kero(p, False)), 20, 0, cls="bob")
            + note(178, 84) + note(196, 58, 1.1, VER) + note(160, 46, .5))


def tsuru_brush(p):
    return disc("#e8e2d4") + at(vermilion(cast2.tsuru(p, False)) + paper(), 20, -6)


def saru_onsen(p):
    c = vermilion(cast2.saru(p, False)) + towel()
    return (f'<clipPath id="onsen"><circle cx="120" cy="124" r="94"/></clipPath>' + disc("#d4e0ea")
            + at(c, 20, 0, cls="bob") + steam(56, 92, 2) + steam(170, 100, 2)
            + f'<g clip-path="url(#onsen)">{at(onsen_water(), 20, -26)}</g>')


def rai_bento(p):
    return disc("#f0cfb8") + at(vermilion(cast2.rai(p, False)) + bento(), 20, 0, cls="hop") + star(200, 70, 9, "#e8b23a")


def kuma_fish(p):
    return disc("#cfdbe4") + at(vermilion(cast2.kuma(p, False)) + fish(), 20, 0) + star(48, 70, 10, "#e8b23a") + star(196, 58, 8, VER, .6)


# Word stickers: (id, kana, plaque colour, ink, the French and English sense for the label)
WORDS = [
    ("ganbatte", "がんばって", "#f6d2b0", VER, "Courage !"),
    ("sugoi", "すごい", "#f3dca6", INK, "Génial !"),
    ("otsukare", "おつかれ", "#cfd3e6", "#2a3a63", "Bon travail"),
    ("arigatou", "ありがとう", "#f1d6d0", VER, "Merci"),
    ("ohayou", "おはよう", "#f8e4b0", "#b8601a", "Bonjour (le matin)"),
    ("oyasumi", "おやすみ", "#2a3a63", "#f3ead8", "Bonne nuit"),
    ("hatena", "？", "#d8e4c8", INK, "Hein ?"),
]


def text_width(t, size):
    return sum(GS[CM[ord(ch)]].width for ch in t) * size / UPM


def word(wid, kana, col, ink):
    size = 72 if len(kana) == 1 else min(44, 148 / max(1, text_width(kana, 1)))
    hang = (ln("M120 22 L84 52 M120 22 L156 52", c=INK, w=3) + f'<circle cx="120" cy="22" r="5" fill="#c9a46e" stroke="{INK}" stroke-width="2.4"/>')
    shape = "M26 70 L56 46 H184 L214 70 V178 Q214 190 202 190 H38 Q26 190 26 178 Z"
    wood = "#e9c98f" if col != "#2a3a63" else "#2a3a63"
    plaque = (f'<path d="{shape}" fill="{INK}" transform="translate(5 5)"/>'
              + part("w", "ema", shape, wood, f'<path d="M150 40 H220 V200 H164 C178 150 176 90 150 40 Z" fill="#000" opacity=".08"/>', sw=3)
              + f'<path d="M38 76 L62 58 H178 L202 76 V172 Q202 178 196 178 H44 Q38 178 38 172 Z" fill="{col}" stroke="{INK}" stroke-width="2" stroke-opacity=".35"/>')
    y = 136 + size * .36
    words = f'<text x="120" y="{y:.0f}" text-anchor="middle" font-size="{size:.0f}" fill="{ink}">{kana}</text>'
    seal = (f'<g class="ink"><rect x="174" y="150" width="22" height="22" rx="3" fill="{VER}" stroke="{VERS}" stroke-width="2" transform="rotate(-8 185 161)"/>'
            f'<text x="185" y="168" text-anchor="middle" font-size="15" fill="{WARM}">狐</text></g>')
    deco = ""
    if wid == "ganbatte":
        deco = star(44, 98, 9, "#e8b23a") + star(198, 100, 7, VER, .5)
    elif wid == "sugoi":
        deco = star(40, 96, 10, "#e8b23a") + star(200, 96, 10, "#e8b23a", .4) + star(120, 62, 7, VER, .8)
    elif wid == "oyasumi":
        deco = (f'<path d="M188 74 A13 13 0 1 1 174 58 A10 10 0 1 0 188 74 Z" fill="#f2b33a" stroke="{INK}" stroke-width="2"/>'
                + star(56, 82, 6, "#f3ead8") + star(74, 96, 4, "#f3ead8", .6))
    elif wid == "ohayou":
        deco = (f'<circle cx="190" cy="80" r="12" fill="#f2b33a" stroke="{INK}" stroke-width="2.2"/>'
                + ln("M190 60 V64 M208 80 H204 M203 67 L200 70", c="#b8601a", w=2.2))
    elif wid == "hatena":
        deco = (f'<path d="M50 160 C46 140 52 124 58 112 C66 122 70 134 68 148 Z" fill="#e2632f" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>'
                f'<path d="M190 160 C194 140 188 124 182 112 C174 122 170 134 172 148 Z" fill="#e2632f" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>')
    elif wid == "arigatou":
        deco = avatars.sakura_flower(48, 92, 11) + avatars.sakura_flower(196, 100, 8, rot=20)
    elif wid == "otsukare":
        deco = (f'<path d="M180 96 H204 L201 120 Q192 124 183 120 Z" fill="#e9dcc2" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>'
                f'<ellipse cx="192" cy="96" rx="12" ry="3" fill="#7fa35a" stroke="{INK}" stroke-width="2"/>' + steam(188, 88, 2))
    return f'<g class="wob">{hang}{plaque}{deco}{words}{seal}</g>'


# id, drawing, label (aria-label of the file; the app gives its own, translated)
CHARACTER_STICKERS = [
    ("kon-wave", kon_wave, "Kon salue de la patte"),
    ("kon-tea", kon_tea, "Kon boit un thé fumant"),
    ("kon-stamp", kon_stamp, "Kon appose son tampon"),
    ("ken-eat", ken_eat, "Ken mange un bol de ramen"),
    ("yuki-clap", yuki_clap, "Yuki applaudit"),
    ("obaachan-ladle", obaachan_ladle, "La grand-mère et sa louche fumante"),
    ("gensan-lantern", gensan_lantern, "Gen-san et sa lanterne"),
    ("mike-book", mike_book, "Mike lit un livre"),
    ("shika-bow", shika_bow, "Shika salue d'une révérence"),
    ("kero-shamisen", kero_shamisen, "Kero joue du shamisen"),
    ("tsuru-brush", tsuru_brush, "Tsuru calligraphie"),
    ("saru-onsen", saru_onsen, "Saru au bain chaud"),
    ("rai-bento", rai_bento, "Rai livre un bentō"),
    ("kuma-fish", kuma_fish, "Kuma et son poisson"),
]
IDS = [c[0] for c in CHARACTER_STICKERS] + [f"word-{w[0]}" for w in WORDS]


def export_all():
    for sid, fn, label in CHARACTER_STICKERS:
        light()
        export.build(f"sticker-{sid}.svg", f"sticker-{sid}", fn(sid.replace("-", "")[:6]), "0 0 240 240", label)
        print(f"sticker-{sid}.svg", os.path.getsize(os.path.join(ART, f"sticker-{sid}.svg")))
    for wid, kana, col, ink, label in WORDS:
        light()
        export.build(f"sticker-word-{wid}.svg", f"sticker-word-{wid}", word(wid, kana, col, ink), "0 0 240 240",
                     f"{kana} : {label}")
        print(f"sticker-word-{wid}.svg", os.path.getsize(os.path.join(ART, f"sticker-word-{wid}.svg")))


def sheet(path="/tmp/akane-stickers-sheet.html"):
    cells = "".join(
        f'<figure style="margin:0;width:150px;text-align:center;font:600 12px sans-serif">'
        f'<div style="width:150px;height:150px">{open(os.path.join(ART, f"sticker-{i}.svg")).read()}</div>{i}</figure>'
        for i in IDS)
    open(path, "w").write(f'<html><body style="margin:0;padding:12px;background:#f3ead8;display:flex;flex-wrap:wrap;gap:10px">{cells}</body></html>')
    return path


if __name__ == "__main__":
    if "--sheet" not in sys.argv:
        export_all()
    print(sheet())

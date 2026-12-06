"""Le monde d'Akane: la lisière, the woods beyond the map, seen on a wide screen around a zone.

Run with build.py (it calls `write_all`), or alone: cd tools/art/monde && python3 lisiere.py

Writes, deterministically, frontend/public/monde/lisiere-<season>.svg: one seamless tile of 256 x 256 world px
(8 x 8 tiles) of a dense wood seen from above in three quarters, in the line of the ground's wood edge (round
crowns cut in paper, an ink rim, a lighter cheek), with cedars among them; blossoms in spring, deep greens in
summer, reds and ambers in autumn, snow on the crowns in winter. The engine (src/monde/engine.js) repeats it behind
a zone, only where the screen shows more than the zone (a PC or a tablet in landscape), dims it and lights it by the
hour, under the zone's paper shadow: scenery, never a place to walk. Regenerate, never edit by hand.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from kit import INK  # noqa: E402

ROOT = os.path.join(HERE, "..", "..", "..")
OUT = os.path.join(ROOT, "frontend", "public", "monde")

S = 256  # the tile's side, world px
SEASONS = ("printemps", "ete", "automne", "hiver")

# floor between the crowns, crowns (fill, cheek), cedars (fill, cheek), accents dotted on some crowns
PALETTE = {
    "printemps": {"floor": "#34503c", "crowns": [("#557f52", "#6f9a62"), ("#4a7449", "#62905a"), ("#d99aa8", "#f0c2cc")],
                  "cedar": ("#3d5e46", "#557a5a"), "accent": "#f4b6c2"},
    "ete": {"floor": "#2c4a33", "crowns": [("#4b7a45", "#649656"), ("#3f6d3e", "#578a4f"), ("#5a8a4c", "#77a45a")],
            "cedar": ("#335640", "#4a7452"), "accent": None},
    "automne": {"floor": "#3d3e2c", "crowns": [("#b8401f", "#d9653a"), ("#c9772e", "#e3a04a"), ("#6a6a3a", "#85854a")],
                "cedar": ("#3f5a44", "#577656"), "accent": None},
    "hiver": {"floor": "#3a4f48", "crowns": [("#4f6a58", "#64806c"), ("#45604f", "#5a7663")],
              "cedar": ("#3f5a4a", "#55715e"), "accent": None},
}
SNOW = "#f7f9fb"


def f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def wrapped(x, y, r):
    """The copies of a shape of radius r at (x, y) needed for the tile to repeat without a seam."""
    out = []
    for dx in (-S, 0, S):
        for dy in (-S, 0, S):
            cx, cy = x + dx, y + dy
            if -r <= cx <= S + r and -r <= cy <= S + r:
                out.append((cx, cy))
    return out


def crown(x, y, r, fill, cheek, snow, accent, rnd):
    o = f'<circle cx="{f(x)}" cy="{f(y + r * .22)}" r="{f(r)}" fill="{INK}" opacity=".28"/>'  # its shadow below
    o += f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r + 1.1)}" fill="{INK}"/><circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{fill}"/>'
    o += f'<circle cx="{f(x - r * .3)}" cy="{f(y - r * .32)}" r="{f(r * .45)}" fill="{cheek}"/>'
    if snow:
        o += (f'<path d="M{f(x - r * .86)} {f(y - r * .2)} Q{f(x - r * .5)} {f(y - r * 1.02)} {f(x + r * .15)} {f(y - r * .9)} '
              f'Q{f(x + r * .7)} {f(y - r * .7)} {f(x + r * .82)} {f(y - r * .1)} Q{f(x + r * .3)} {f(y - r * .45)} '
              f'{f(x - r * .1)} {f(y - r * .38)} Q{f(x - r * .55)} {f(y - r * .3)} {f(x - r * .86)} {f(y - r * .2)} Z" '
              f'fill="{SNOW}" stroke="{INK}" stroke-width=".8"/>')
    if accent:
        for _ in range(4):
            a, d = rnd.uniform(0, math.tau), rnd.uniform(0, r * .7)
            o += f'<circle cx="{f(x + d * math.cos(a))}" cy="{f(y + d * math.sin(a))}" r="1.6" fill="{accent}" stroke="{INK}" stroke-width=".4"/>'
    return o


def cedar(x, y, r, fill, cheek, snow):
    """A cedar seen from above: a star of nine points, a lighter heart."""
    pts = []
    for i in range(18):
        a = math.radians(-90 + i * 20)
        rr = r if i % 2 == 0 else r * .62
        pts.append(f"{f(x + rr * math.cos(a))} {f(y + rr * math.sin(a))}")
    o = f'<circle cx="{f(x)}" cy="{f(y + r * .25)}" r="{f(r * .9)}" fill="{INK}" opacity=".28"/>'
    o += f'<path d="M{" L".join(pts)} Z" fill="{fill}" stroke="{INK}" stroke-width="1.1" stroke-linejoin="round"/>'
    o += f'<circle cx="{f(x - r * .12)}" cy="{f(y - r * .15)}" r="{f(r * .3)}" fill="{SNOW if snow else cheek}"/>'
    return o


def tile(season):
    p = PALETTE[season]
    rnd = random.Random(f"lisiere-{season}")
    winter = season == "hiver"
    # Crowns placed on a jittered grid, so the wood is dense with no holes and no visible pattern.
    shapes = []
    step = 32
    for gy in range(S // step):
        for gx in range(S // step):
            x = gx * step + step / 2 + rnd.uniform(-9, 9) + (step / 2 if gy % 2 else 0)
            y = gy * step + step / 2 + rnd.uniform(-8, 8)
            x %= S
            if rnd.random() < .22:
                shapes.append(("cedar", x, y, rnd.uniform(15, 19)))
            else:
                shapes.append(("crown", x, y, rnd.uniform(15, 21)))
    # a few small crowns in the gaps
    for _ in range(14):
        shapes.append(("crown", rnd.uniform(0, S), rnd.uniform(0, S), rnd.uniform(8, 11)))
    shapes.sort(key=lambda s: s[2])  # back to front
    o = [f'<rect width="{S}" height="{S}" fill="{p["floor"]}"/>']
    for kind, x, y, r in shapes:
        if kind == "cedar":
            fill, cheek = p["cedar"]
        else:
            fill, cheek = rnd.choice(p["crowns"])
        accent = p["accent"] if kind == "crown" and p["accent"] and fill != "#d99aa8" and rnd.random() < .35 else None
        seed = rnd.random()
        for cx, cy in wrapped(x, y, r + 4):
            sub = random.Random(seed)
            o.append(cedar(cx, cy, r, fill, cheek, winter) if kind == "cedar" else crown(cx, cy, r, fill, cheek, winter, accent, sub))
    # a veil of the wood's floor over everything: the wood stays soft and far, the zone stays the thing in focus
    o.append(f'<rect width="{S}" height="{S}" fill="{p["floor"]}" opacity=".38"/>')
    inner = "".join(o)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {S} {S}" width="{S}" height="{S}" role="img" '
            f'aria-label="La lisière, le bois au-delà du monde">{inner}</svg>\n')


def write_all():
    os.makedirs(OUT, exist_ok=True)
    for season in SEASONS:
        with open(os.path.join(OUT, f"lisiere-{season}.svg"), "w", encoding="utf-8") as fh:
            fh.write(tile(season))


if __name__ == "__main__":
    write_all()
    for season in SEASONS:
        size = os.path.getsize(os.path.join(OUT, f"lisiere-{season}.svg"))
        print(f"lisiere-{season}.svg: {size // 1024} KB")

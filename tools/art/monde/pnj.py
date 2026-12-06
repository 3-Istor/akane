"""Le monde: the village's inhabitants as the engine draws them, from the cast of kit.py and cast2.py.

Each one sits in the avatars' 200x240 box (40x48 world px), in their canonical outfit: no coloured neck cloth (a
player who took the same animal wears one, plus a traveller's bag and their name: never mistaken for the
inhabitant, bible-lore.md section 4). Two frames: eyes open, eyes closed (the `bl` parts squashed), for the blink.
Obaachan holds her ladle, Gen-san his lit lantern (a light point, lit at night by the engine), Tsuru her brush,
Rai his bento in its furoshiki.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

import kit  # noqa: E402
import cast2  # noqa: E402
from cast2 import BND, BNDS  # noqa: E402

# id: (drawer, neck cloth fill, fold, lights in world px [x, y, r])
CAST = {
    "obaachan": (lambda p: kit.baachan(p, False, ladle=True), "#3d4a6a", "#2a3550", []),
    "gensan": (lambda p: kit.gen(p, False, lantern=True), "#6b4a2e", "#4a321d", [[36.6, 27, 26]]),
    "tsuru": (lambda p: cast2.tsuru(p, False), "#2a3a63", "#1d2a4a", []),
    "rai": (lambda p: cast2.rai(p, False), "#4f7d43", "#3a5e31", []),
    # PR 5: the inhabitants of the places the retained words open.
    "yuki": (lambda p: kit.yuki(p, False, bowl=True), "#2a3a63", "#1d2a4a", []),
    "mike": (lambda p: cast2.mike(p, False), "#8a5f3c", "#6b4a2e", []),
    "shika": (lambda p: cast2.shika(p, False), "#b8452e", "#8f3220", []),
    "kero": (lambda p: cast2.kero(p, False), "#3f6f84", "#2c5466", []),
    "kuma": (lambda p: cast2.kuma(p, False), "#5a4a3a", "#3f3428", []),
}
LABELS = {"obaachan": "Obaachan, la grand-mère tanuki, sa louche à la main", "gensan": "Gen-san, le hibou lanternier",
          "tsuru": "Tsuru, la grue postière", "rai": "Rai, le panda roux livreur de bentō",
          "yuki": "Yuki, la lapine du kissaten, son bol de matcha", "mike": "Mike, la chatte bibliothécaire",
          "shika": "Shika, le cerf teinturier", "kero": "Kero, la grenouille passeur", "kuma": "Kuma, l'ours pêcheur"}
BLINK = '<style>.bl{transform-box:fill-box;transform-origin:50% 50%;transform:scaleY(.1)}</style>'


def light():
    kit.LIGHT = dict(lx=-.7, ly=-.7, col="#fff8ea", op=.38, k=4)
    kit.SHDX = 6


def sprite(npc: str) -> tuple[str, str, list]:
    """(eyes open, eyes closed) as whole SVG files, and the light points."""
    fn, fill, fold, lights = CAST[npc]
    light()
    inner = fn(npc[:2]).replace(f'fill="{BNDS}"', f'fill="{fold}"').replace(f'fill="{BND}"', f'fill="{fill}"')
    kit.LIGHT = None
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 240" width="40" height="48" role="img" '
            f'aria-label="{LABELS[npc]}">')
    still = inner.replace(' class="br"', "").replace(' class="hd"', "").replace(' class="tl"', "")
    return head + still.replace(' class="bl"', "") + "</svg>\n", head + BLINK + still + "</svg>\n", lights

"""Vendor KanjiCanvas's reference patterns into frontend/src/vendor/kanjicanvas/patterns.json.

KanjiCanvas (Dominik Klein, MIT, https://github.com/asdfjkl/kanjicanvas) publishes 2 213 kanji patterns in
docs/resources/javascript/ref-patterns.js, and keeps the jTegaki drawings of the hiragana and katakana in
hiragana/ and katakana/ without converting them. This script:

- reads the kanji patterns as they are, coordinates rounded to one decimal (6.7 MB becomes about 2 MB);
- converts each kana drawing with the same steps the recogniser applies to what the learner writes
  (moment normalisation, then a point every 20 units, as kanji-canvas.js does);
- writes one JSON array [[char, strokeCount, strokes], ...] and copies LICENSE.TXT next to it.

    git clone --depth 1 https://github.com/asdfjkl/kanjicanvas /tmp/kanjicanvas
    python3 -I tools/writing/vendor_kanjicanvas.py --repo /tmp/kanjicanvas

Standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "frontend" / "src" / "vendor" / "kanjicanvas"
SIZE = 256.0
INTERVAL = 20.0


def round_pattern(strokes: list) -> list:
    return [[[round(x, 1), round(y, 1)] for x, y in stroke] for stroke in strokes]


def read_kanji(repo: Path) -> list:
    src = (repo / "docs" / "resources" / "javascript" / "ref-patterns.js").read_text(encoding="utf-8")
    start = src.index("KanjiCanvas.refPatterns = [")
    body = src[src.index("[", start): src.rindex("]") + 1]
    body = body.rstrip()
    # The array ends with "],\n]": drop the trailing comma JSON does not allow.
    head, tail = body[:-1].rstrip(), "]"
    if head.endswith(","):
        head = head[:-1]
    data = json.loads(head + tail)
    return [[c, n, round_pattern(strokes)] for c, n, strokes in data]


def aran(width: float, height: float) -> float:
    r1 = width / height if height > width else (height / width if width else 1.0)
    return math.sqrt(math.sin((math.pi / 2.0) * r1))


def moment_normalize(pattern: list) -> list:
    """kanji-canvas.js momentNormalize, on a list of strokes."""
    xs = [p[0] for s in pattern for p in s]
    ys = [p[1] for s in pattern for p in s]
    old_w, old_h = abs(max(xs) - min(xs)), abs(max(ys) - min(ys))
    r2 = aran(old_w, old_h)
    aw, ah = SIZE, SIZE
    if old_h > old_w:
        aw = r2 * SIZE
    else:
        ah = r2 * SIZE
    x_off, y_off = (SIZE - aw) / 2, (SIZE - ah) / 2
    m00 = len(xs)
    xc, yc = sum(xs) / m00, sum(ys) / m00
    mu20 = sum((x - xc) ** 2 for x in xs)
    mu02 = sum((y - yc) ** 2 for y in ys)
    alpha = aw / (4 * math.sqrt(mu20 / m00)) if mu20 else 0.0
    beta = ah / (4 * math.sqrt(mu02 / m00)) if mu02 else 0.0
    return [[[alpha * (x - xc) + aw / 2 + x_off, beta * (y - yc) + ah / 2 + y_off] for x, y in s] for s in pattern]


def extract_features(pattern: list, interval: float = INTERVAL) -> list:
    """kanji-canvas.js extractFeatures: the first point, then one each `interval` along the stroke."""
    out = []
    for stroke in pattern:
        kept = []
        dist = 0.0
        for j, p in enumerate(stroke):
            if j == 0:
                kept.append(p)
            else:
                q = stroke[j - 1]
                dist += math.hypot(p[0] - q[0], p[1] - q[1])
            if dist >= interval and j > 1:
                dist -= interval
                kept.append(p)
        if len(kept) == 1:
            kept.append(stroke[-1])
        elif dist > 0.75 * interval:
            kept.append(stroke[-1])
        out.append(kept)
    return out


def read_xml(path: Path) -> tuple[str, list]:
    root = ET.parse(path).getroot()
    char = chr(int(path.stem, 16))
    strokes = []
    for stroke in root.iter("stroke"):
        pts = [[int(p.attrib["x"]), int(p.attrib["y"])] for p in stroke.iter("point")]
        if pts:
            strokes.append(pts)
    return char, strokes


def read_kana(repo: Path) -> list:
    out = []
    for folder in ("hiragana", "katakana"):
        for path in sorted((repo / folder).glob("*.xml")):
            char, strokes = read_xml(path)
            out.append([char, len(strokes), round_pattern(extract_features(moment_normalize(strokes)))])
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", type=Path, required=True, help="a clone of github.com/asdfjkl/kanjicanvas")
    args = ap.parse_args()
    kanji = read_kanji(args.repo)
    kana = read_kana(args.repo)
    seen = {c for c, _, _ in kanji}
    data = kanji + [k for k in kana if k[0] not in seen]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "patterns.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    shutil.copyfile(args.repo / "LICENSE.TXT", OUT_DIR / "LICENSE.TXT")
    print(f"{len(kanji)} kanji, {len(kana)} kana -> {OUT_DIR / 'patterns.json'}")


if __name__ == "__main__":
    main()

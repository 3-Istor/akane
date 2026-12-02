"""Build backend/content/kanji/kanji.json: the kanji of Akane's words, their strokes, components and sound families.

Offline tool, never run by the app. Standard library only, except KANJIDIC2, read through `jamdict`
(`pip install jamdict jamdict-data`, in a scratch virtualenv: it is not a dependency of the app).

Sources (licences and attribution in docs/content-sources.md):
- KanjiVG (https://kanjivg.tagaini.net, CC BY-SA 3.0, Ulrich Apel and contributors): stroke paths, stroke order,
  the structure of each kanji (its top-level components) and the phonetic element (`kvg:phon`).
  Get it with `git clone --depth 1 https://github.com/KanjiVG/kanjivg.git` and pass `--kanjivg <clone>/kanji`.
- KANJIDIC2 (EDRDG, CC BY-SA 4.0): on and kun readings, grade (to know which kanji are jōyō), and the English and
  French meanings of each kanji.

The keywords of the components (`meanings.json`) are written by hand for Akane. `--missing` lists the components
that still need one.

    python3 tools/kanji/build_kanji.py --kanjivg /tmp/kanjivg/kanji [--missing]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORDS_DIR = ROOT / "backend" / "content" / "words"
OUT_DIR = ROOT / "backend" / "content" / "kanji"
KVG = "{http://kanjivg.tagaini.net}"
JOYO_GRADES = {1, 2, 3, 4, 5, 6, 8}


def is_kanji(ch: str) -> bool:
    return "一" <= ch <= "鿿" or "㐀" <= ch <= "䶿"


def kanji_of_words(words: list[dict]) -> list[str]:
    """Every kanji of the words, in order of the most frequent word that uses it (lowest freq_rank first)."""
    first: dict[str, int] = {}
    for w in sorted(words, key=lambda w: w["freq_rank"]):
        for ch in w["jp"]:
            if is_kanji(ch) and ch not in first:
                first[ch] = w["freq_rank"]
    return sorted(first, key=lambda c: (first[c], c))


# ---------------------------------------------------------------- SVG paths

_TOKEN = re.compile(r"[A-Za-z]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def _cubic(p0, p1, p2, p3, steps=12):
    out = []
    for i in range(1, steps + 1):
        t = i / steps
        u = 1 - t
        out.append((
            u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t * t * t * p3[0],
            u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t * t * t * p3[1],
        ))
    return out


def path_points(d: str) -> list[tuple[float, float]]:
    """A polyline that follows an SVG path (M, C, S, L, H, V, Z, absolute or relative), as KanjiVG writes them."""
    tokens = _TOKEN.findall(d)
    pts: list[tuple[float, float]] = []
    cur = (0.0, 0.0)
    start = cur
    last_ctrl = None
    cmd = None
    i = 0

    def num():
        nonlocal i
        v = float(tokens[i])
        i += 1
        return v

    while i < len(tokens):
        if tokens[i].isalpha():
            cmd = tokens[i]
            i += 1
            if cmd in "Zz":
                pts.append(start)
                cur = start
                last_ctrl = None
                continue
        if cmd is None:
            raise ValueError(f"path without a command: {d!r}")
        rel = cmd.islower()
        c = cmd.upper()
        ox, oy = cur if rel else (0.0, 0.0)
        if c == "M":
            cur = (ox + num(), oy + num())
            start = cur
            pts.append(cur)
            cmd = "l" if rel else "L"  # extra pairs after M are lines
            last_ctrl = None
        elif c == "L":
            cur = (ox + num(), oy + num())
            pts.append(cur)
            last_ctrl = None
        elif c == "H":
            cur = ((cur[0] if rel else 0.0) + num(), cur[1])
            pts.append(cur)
            last_ctrl = None
        elif c == "V":
            cur = (cur[0], (cur[1] if rel else 0.0) + num())
            pts.append(cur)
            last_ctrl = None
        elif c == "C":
            p1 = (ox + num(), oy + num())
            p2 = (ox + num(), oy + num())
            p3 = (ox + num(), oy + num())
            pts.extend(_cubic(cur, p1, p2, p3))
            last_ctrl, cur = p2, p3
        elif c == "S":
            p1 = (2 * cur[0] - last_ctrl[0], 2 * cur[1] - last_ctrl[1]) if last_ctrl else cur
            p2 = (ox + num(), oy + num())
            p3 = (ox + num(), oy + num())
            pts.extend(_cubic(cur, p1, p2, p3))
            last_ctrl, cur = p2, p3
        else:
            raise ValueError(f"unsupported path command {cmd!r}")
    return pts


# ---------------------------------------------------------------- KanjiVG

def parse_kanjivg(svg: str) -> dict:
    """{strokes: [d...], components: [{c, original?, phon}], phon: str | None} for one KanjiVG file.

    Components are the top-level groups of the kanji that name an element; the pieces of a split
    component (kvg:part) are merged. An atomic kanji has no components."""
    root = ET.fromstring(svg)
    paths_group = next(g for g in root.iter("{http://www.w3.org/2000/svg}g")
                       if g.get("id", "").startswith("kvg:StrokePaths"))
    kanji_group = next(iter(paths_group))
    strokes = [p.get("d") for p in kanji_group.iter("{http://www.w3.org/2000/svg}path")]
    components: list[dict] = []
    seen: set[str] = set()
    phon = None
    for g in kanji_group.iter("{http://www.w3.org/2000/svg}g"):
        if g.get(f"{KVG}phon") and phon is None:
            phon = g.get(f"{KVG}phon")
    children = [g for g in kanji_group if g.tag.endswith("g")]
    named = [g for g in children if g.get(f"{KVG}element")]
    # A kanji drawn as a single named group of everything is atomic too.
    if not (len(named) == 1 and len(children) == 1 and len(list(named[0].iter("{http://www.w3.org/2000/svg}path"))) == len(strokes)):
        for g in named:
            c = g.get(f"{KVG}element")
            if len(c) != 1 or c in seen:  # KanjiVG names a few shapes with codes (CDP-...): no character to show
                continue
            seen.add(c)
            comp = {"c": c, "phon": bool(g.get(f"{KVG}phon"))}
            if g.get(f"{KVG}original") and g.get(f"{KVG}original") != c:
                comp["original"] = g.get(f"{KVG}original")
            components.append(comp)
    return {"strokes": strokes, "components": components, "phon": phon}


def kanjivg_file(directory: Path, ch: str) -> Path:
    return directory / f"{ord(ch):05x}.svg"


def phonetic_index(directory: Path) -> dict[str, list[str]]:
    """phon key -> the kanji whose KanjiVG file marks that phonetic element (main files only)."""
    index: dict[str, list[str]] = {}
    for f in sorted(directory.glob("*.svg")):
        if "-" in f.stem:
            continue
        m = re.search(r'kvg:phon="([^"]+)"', f.read_text(encoding="utf-8"))
        if m:
            index.setdefault(m.group(1), []).append(chr(int(f.stem, 16)))
    return index


# ---------------------------------------------------------------- families

def head_of(phon: str) -> str:
    """The character shown for a phonetic key such as '戋/戔V': the first one."""
    return phon.split("/")[0][0]


def family(phon: str, members: list[str], dic: dict) -> dict | None:
    """The jōyō kanji sharing the phonetic element `phon`, and how consistently they are read.

    `dic`: char -> {on: [...], grade, meaning_fr, meaning_en}. The phonetic itself counts as a member when it is a
    jōyō kanji. The family reading is the on reading shared by the most members (ties: the phonetic's own
    reading, then kana order). None when fewer than two members are jōyō or share a reading."""
    head = head_of(phon)
    chars = [c for c in dict.fromkeys([head, *members]) if c in dic and dic[c].get("grade") in JOYO_GRADES]
    if len(chars) < 2:
        return None
    counts = Counter(r for c in chars for r in dict.fromkeys(dic[c]["on"]))
    if not counts:
        return None
    head_on = dic.get(head, {}).get("on", [])
    best = max(counts, key=lambda r: (counts[r], r in head_on, -ord(r[0])))
    if counts[best] < 2:  # nobody sings together: not a family
        return None
    return {
        "phon": phon,
        "head": head,
        "reading": best,
        "same": counts[best],
        "members": [
            {"c": c, "on": dic[c]["on"], "meaning_fr": dic[c]["meaning_fr"], "meaning_en": dic[c]["meaning_en"]}
            for c in chars
        ],
    }


# ---------------------------------------------------------------- KANJIDIC2

def kanjidic_entry(char_obj) -> dict:
    """{on, kun, grade, meaning_fr, meaning_en} from a jamdict Character."""
    on, kun, fr, en = [], [], [], []
    for g in char_obj.rm_groups:
        for r in g.readings:
            if r.r_type == "ja_on":
                on.append(r.value)
            elif r.r_type == "ja_kun":
                kun.append(r.value)
        for m in g.meanings:
            if m.m_lang == "fr":
                fr.append(m.value)
            elif m.m_lang in ("", "en"):
                en.append(m.value)
    return {
        "on": on, "kun": kun, "grade": char_obj.grade and int(char_obj.grade),
        "meaning_en": en[0] if en else None, "meaning_fr": fr[0] if fr else (en[0] if en else None),
    }


def load_kanjidic(chars) -> dict:
    from jamdict import Jamdict  # scratch virtualenv only

    jam = Jamdict()
    out = {}
    for c in chars:
        res = jam.lookup(c)
        found = [x for x in res.chars if x.literal == c]
        if found:
            out[c] = kanjidic_entry(found[0])
    return out


# ---------------------------------------------------------------- build

def build(words: list[dict], kvg_dir: Path, dic: dict) -> dict:
    chars = kanji_of_words(words)
    kanji = {}
    for c in chars:
        f = kanjivg_file(kvg_dir, c)
        if not f.exists():
            raise SystemExit(f"KanjiVG has no file for {c} ({f.name})")
        kv = parse_kanjivg(f.read_text(encoding="utf-8"))
        d = dic.get(c, {"on": [], "kun": [], "grade": None, "meaning_fr": None, "meaning_en": None})
        kanji[c] = {
            "on": d["on"],
            "kun": d["kun"],
            "meaning_fr": d["meaning_fr"],
            "meaning_en": d["meaning_en"],
            "strokes": [s for s in kv["strokes"] if path_points(s)],
            "components": kv["components"],
            "phon": kv["phon"],
        }
    return {"kanji": kanji}


def build_families(kanji: dict, index: dict[str, list[str]], dic: dict) -> dict:
    """The families that matter to Akane: those of a phonetic element used by, or equal to, one of its kanji."""
    keys = {k["phon"] for k in kanji.values() if k["phon"]}
    keys |= {p for p in index if head_of(p) in kanji}
    out = {}
    for p in sorted(keys):
        fam = family(p, index.get(p, []), dic)
        if fam:
            out[p] = fam
    return out


def component_chars(kanji: dict) -> list[str]:
    seen = []
    for k in kanji.values():
        for comp in k["components"]:
            if comp["c"] not in seen:
                seen.append(comp["c"])
    return seen


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kanjivg", type=Path, required=True, help="the kanji/ folder of a KanjiVG clone")
    ap.add_argument("--out", type=Path, default=OUT_DIR)
    ap.add_argument("--missing", action="store_true", help="list the components without a keyword, and stop")
    args = ap.parse_args(argv)

    words = [w for f in sorted(WORDS_DIR.glob("*.json")) for w in json.loads(f.read_text(encoding="utf-8"))]
    meanings_file = args.out / "meanings.json"
    meanings = json.loads(meanings_file.read_text(encoding="utf-8")) if meanings_file.exists() else {}
    index = phonetic_index(args.kanjivg)
    chars = kanji_of_words(words)
    family_chars = {c for p, members in index.items() for c in [head_of(p), *members]}
    dic = load_kanjidic(set(chars) | family_chars)
    data = build(words, args.kanjivg, dic)
    comps = component_chars(data["kanji"])
    missing = [c for c in comps if c not in meanings]
    if args.missing:
        print(f"{len(comps)} components, {len(missing)} without a keyword:")
        print(" ".join(missing))
        return 0
    if missing:
        print(f"components without a keyword in meanings.json: {' '.join(missing)}", file=sys.stderr)
        return 1
    data["families"] = build_families(data["kanji"], index, dic)
    data["source"] = {
        "kanjivg": "KanjiVG, Ulrich Apel and contributors, CC BY-SA 3.0, https://kanjivg.tagaini.net",
        "kanjidic": "KANJIDIC2, Electronic Dictionary Research and Development Group, CC BY-SA 4.0, "
                    "https://www.edrdg.org/edrdg/licence.html",
    }
    out = args.out / "kanji.json"
    out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(data['kanji'])} kanji, {len(comps)} components, {len(data['families'])} families -> {out}"
          f" ({out.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

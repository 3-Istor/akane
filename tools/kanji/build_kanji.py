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
    python3 tools/kanji/build_kanji.py --refamily   # count the families of kanji.json again
    python3 tools/kanji/build_kanji.py --groups --kanjivg /tmp/kanjivg/kanji   # the strokes of each component
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORDS_DIR = ROOT / "backend" / "content" / "words"
OUT_DIR = ROOT / "backend" / "content" / "kanji"
KVG_NAMESPACES = ("{http://kanjivg.tagaini.net}", "{https://kanjivg.tagaini.net/}")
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

def _kvg(el, name: str) -> str | None:
    """A kvg: attribute, whichever namespace the file declares (http://kanjivg.tagaini.net in older releases,
    https://kanjivg.tagaini.net/ in newer ones)."""
    for ns in KVG_NAMESPACES:
        value = el.get(f"{ns}{name}")
        if value is not None:
            return value
    return None


def parse_kanjivg(svg: str) -> dict:
    """{strokes, components: [{c, original?, phon, s}], phon, inner} for one KanjiVG file.

    Components are the top-level groups of the kanji that name an element; the pieces of a split
    component (kvg:part) are merged. `s` lists the indices (from 0) of the strokes each component draws, so a
    screen can colour it inside the kanji (l'atelier des composants). `inner`: the code points of every element named at
    any depth, and of the full forms of variants, so a quiz never offers 語 as a kanji without 口. An atomic kanji has no components."""
    svg_ns = "{http://www.w3.org/2000/svg}"
    root = ET.fromstring(svg)
    paths_group = next(g for g in root.iter(f"{svg_ns}g")
                       if g.get("id", "").startswith("kvg:StrokePaths"))
    kanji_group = next(iter(paths_group))
    paths = list(kanji_group.iter(f"{svg_ns}path"))
    strokes = [p.get("d") for p in paths]
    index = {id(p): i for i, p in enumerate(paths)}
    components: list[dict] = []
    by_char: dict[str, dict] = {}
    phon = None
    inner: list[str] = []
    for g in kanji_group.iter(f"{svg_ns}g"):
        if _kvg(g, "phon") and phon is None:
            phon = _kvg(g, "phon")
        if g is not kanji_group:
            for name in (_kvg(g, "element"), _kvg(g, "original")):
                if name and len(name) == 1 and name not in inner:
                    inner.append(name)
    children = [g for g in kanji_group if g.tag.endswith("g")]
    named = [g for g in children if _kvg(g, "element")]
    # A kanji drawn as a single named group of everything is atomic too.
    if not (len(named) == 1 and len(children) == 1 and len(list(named[0].iter(f"{svg_ns}path"))) == len(strokes)):
        for g in named:
            c = _kvg(g, "element")
            if len(c) != 1:  # KanjiVG names a few shapes with codes (CDP-...): no character to show
                continue
            own = [index[id(p)] for p in g.iter(f"{svg_ns}path")]
            if c in by_char:  # the second part of a split component
                by_char[c]["s"] = sorted(by_char[c]["s"] + own)
                continue
            comp = {"c": c, "phon": bool(_kvg(g, "phon"))}
            original = _kvg(g, "original")
            if original and original != c:
                comp["original"] = original
            comp["s"] = own
            by_char[c] = comp
            components.append(comp)
    # Code points, not characters: these are never shown, so the font subsetter must not count them as text.
    return {"strokes": strokes, "components": components, "phon": phon, "inner": [ord(c) for c in inner]}


def add_groups(data: dict, kvg_dir: Path) -> list[str]:
    """Write the stroke indices of each component (`s`) into an existing kanji.json, from KanjiVG alone (no
    KANJIDIC2). A kanji whose strokes or components differ from the KanjiVG at hand keeps no `s` (its screen falls
    back to a plain highlight): the kanji left so are returned."""
    left = []
    for c, k in data["kanji"].items():
        f = kanjivg_file(kvg_dir, c)
        kv = parse_kanjivg(f.read_text(encoding="utf-8")) if f.exists() else None
        same = (kv is not None and kv["strokes"] == k["strokes"]
                and [x["c"] for x in kv["components"]] == [x["c"] for x in k["components"]])
        for comp, new in zip(k["components"], kv["components"] if same else [None] * len(k["components"])):
            if new is None:
                comp.pop("s", None)
            else:
                comp["s"] = new["s"]
        if kv is not None:
            k["inner"] = kv["inner"]
        if not same:
            left.append(c)
    return left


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


def plain(kana: str) -> str:
    """The reading without its dakuten and handakuten: ボウ -> ホウ, ジ -> シ (as the server counts "near")."""
    return unicodedata.normalize("NFC", "".join(
        ch for ch in unicodedata.normalize("NFD", kana) if ch not in ("\u3099", "\u309a")
    ))


def family_reading(members: list[dict], head_on: list[str]) -> tuple[str, int] | None:
    """The reading a family sings, and how many members it is the main reading of.

    Each member counts by its main on reading only (the first KANJIDIC2 lists): 聞 is ブン, not モン, even though
    KANJIDIC2 also knows モン. Main readings that differ by a dakuten only (ホウ, ボウ) sing together: the family
    is the largest such group, and its reading the most common main reading in it (ties: the phonetic's own main
    reading, then kana order). None when no two members share a main reading, even nearly."""
    mains = [m["on"][0] for m in members if m["on"]]
    if not mains:
        return None
    head_main = head_on[0] if head_on else None
    groups = Counter(plain(r) for r in mains)
    exact = Counter(mains)
    group = max(groups, key=lambda g: (groups[g], head_main is not None and plain(head_main) == g,
                                       -ord(g[0])))
    if groups[group] < 2:
        return None
    best = max((r for r in exact if plain(r) == group), key=lambda r: (exact[r], r == head_main, -ord(r[0])))
    return best, exact[best]


def family(phon: str, members: list[str], dic: dict) -> dict | None:
    """The jōyō kanji sharing the phonetic element `phon`, and how consistently they are read.

    `dic`: char -> {on: [...], grade, meaning_fr, meaning_en}. The phonetic itself counts as a member when it is a
    jōyō kanji. The family reading is the main on reading of the most members (see `family_reading`).
    None when fewer than two members are jōyō or share a main reading."""
    head = head_of(phon)
    chars = [c for c in dict.fromkeys([head, *members]) if c in dic and dic[c].get("grade") in JOYO_GRADES]
    if len(chars) < 2:
        return None
    entries = [
        {"c": c, "on": dic[c]["on"], "meaning_fr": dic[c]["meaning_fr"], "meaning_en": dic[c]["meaning_en"]}
        for c in chars
    ]
    return _family_of(phon, head, entries, dic.get(head, {}).get("on", []))


def _family_of(phon: str, head: str, entries: list[dict], head_on: list[str]) -> dict | None:
    found = family_reading(entries, head_on)
    if found is None:
        return None
    reading, same = found
    return {"phon": phon, "head": head, "reading": reading, "same": same, "members": entries}


def refamily(data: dict) -> dict:
    """The families of an existing kanji.json, their readings counted again (members and their readings kept).

    Lets the reading rule change without KanjiVG or KANJIDIC2 at hand: a family's members already carry their on
    readings, and the head's own readings are those of its member entry, if it is one."""
    out = {}
    for key, fam in data["families"].items():
        head_on = next((m["on"] for m in fam["members"] if m["c"] == fam["head"]), [])
        new = _family_of(fam["phon"], fam["head"], fam["members"], head_on)
        if new:
            out[key] = new
    return out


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
            "inner": kv["inner"],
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
    ap.add_argument("--kanjivg", type=Path, help="the kanji/ folder of a KanjiVG clone")
    ap.add_argument("--out", type=Path, default=OUT_DIR)
    ap.add_argument("--missing", action="store_true", help="list the components without a keyword, and stop")
    ap.add_argument("--groups", action="store_true",
                    help="write the stroke indices of each component into the existing kanji.json (KanjiVG only)")
    ap.add_argument("--refamily", action="store_true",
                    help="count the families of the existing kanji.json again (no KanjiVG or KANJIDIC2 needed)")
    args = ap.parse_args(argv)
    out = args.out / "kanji.json"
    if args.refamily:
        data = json.loads(out.read_text(encoding="utf-8"))
        data["families"] = refamily(data)
        out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        print(f"{len(data['families'])} families -> {out}")
        return 0
    if args.kanjivg is None:
        ap.error("--kanjivg is required (or --refamily)")
    if args.groups:
        data = json.loads(out.read_text(encoding="utf-8"))
        left = add_groups(data, args.kanjivg)
        out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        print(f"stroke groups for {len(data['kanji']) - len(left)} kanji -> {out}"
              + (f"; none for {' '.join(left)} (KanjiVG differs)" if left else ""))
        return 0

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
    out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(data['kanji'])} kanji, {len(comps)} components, {len(data['families'])} families -> {out}"
          f" ({out.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

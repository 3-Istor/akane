"""Build backend/content/kanji/atelier.json: the path of l'atelier des composants, computed from kanji.json.

Offline tool, standard library only, never run by the app. Design:
docs/superpowers/specs/2026-12-06-atelier-composants-design.md.

The most profitable components first: a component counts once for each kanji of Akane's words it is a top-level part
of (KanjiVG's structure, in kanji.json). Those in at least MIN_KANJI kanji make the path, minus the ones set aside by
hand in atelier-notes.json (single strokes and shapes with no stable meaning), sorted by that count (ties: the
component of the more frequent kanji first), and cut into paliers of PALIER_SIZE. Each component keeps its kanji in
kanji.json's order (the most frequent word first) and the kanji where it is the sound element (`phon`).

The hand-written parts (origins, traps, kanji that follow their parts or not) stay in atelier-notes.json; the backend
reads both and the content sync checks that this file is the one this tool would write.

    python3 tools/kanji/build_atelier.py           # write atelier.json
    python3 tools/kanji/build_atelier.py --check   # fail when atelier.json is stale
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KANJI_DIR = ROOT / "backend" / "content" / "kanji"
MIN_KANJI = 3
PALIER_SIZE = 10


def counts(kanji: dict) -> dict[str, dict]:
    """component -> {kanji: [...], phon: [...]}, the kanji in kanji.json's order."""
    out: dict[str, dict] = {}
    for ch, k in kanji.items():
        for comp in k.get("components", []):
            entry = out.setdefault(comp["c"], {"kanji": [], "phon": []})
            if ch not in entry["kanji"]:
                entry["kanji"].append(ch)
                if comp.get("phon"):
                    entry["phon"].append(ch)
    return out


def build(kanji: dict, aside: set[str]) -> dict:
    order = {c: n for n, c in enumerate(kanji)}
    found = counts(kanji)
    kept = [c for c, e in found.items() if len(e["kanji"]) >= MIN_KANJI and c not in aside]
    kept.sort(key=lambda c: (-len(found[c]["kanji"]), order[found[c]["kanji"][0]], c))
    # {"n", "components"} per palier: the shape the writing path of PR #62 reads (writing_path._atelier_paliers).
    paliers = [{"n": i // PALIER_SIZE + 1, "components": kept[i:i + PALIER_SIZE]}
               for i in range(0, len(kept), PALIER_SIZE)]
    return {
        "min_kanji": MIN_KANJI,
        "palier_size": PALIER_SIZE,
        "paliers": paliers,
        "components": {c: found[c] for c in kept},
    }


def dumps(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, default=KANJI_DIR)
    ap.add_argument("--check", action="store_true", help="fail when atelier.json is not what this tool writes")
    args = ap.parse_args(argv)
    kanji = json.loads((args.dir / "kanji.json").read_text(encoding="utf-8"))["kanji"]
    notes = json.loads((args.dir / "atelier-notes.json").read_text(encoding="utf-8"))
    text = dumps(build(kanji, set(notes.get("aside", {}))))
    out = args.dir / "atelier.json"
    if args.check:
        if not out.exists() or out.read_text(encoding="utf-8") != text:
            print(f"{out} is stale: run python3 tools/kanji/build_atelier.py", file=sys.stderr)
            return 1
        return 0
    out.write_text(text, encoding="utf-8")
    data = json.loads(text)
    print(f"{sum(len(p['components']) for p in data['paliers'])} components in {len(data['paliers'])} paliers -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

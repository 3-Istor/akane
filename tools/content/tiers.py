"""Les cercles des quartiers (docs/superpowers/specs/2026-12-05-quartiers.md, section 7).

Each word of backend/content/words/NN-*.json gets a ring (`tier`) in its district: 1 the core, 2 the everyday,
3 the nuance. Nothing is locked by a ring; it only orders the lanterns on the map and the words "Découvrir des mots
d'ici" brings first.

    python3 tools/content/tiers.py --propose          # writes backend/content/tiers.csv
    python3 tools/content/tiers.py --check            # exit 1 if tiers.csv is not what --propose would keep

The CSV is the source the app reads (app/content/tiers.py): one row per word, easy to edit in a spreadsheet. To set a
ring by hand, change `tier` and write `main` in `reason`: a later --propose keeps every row whose reason is `main`.

Rule (deterministic): in each theme, words ordered JLPT N5 first, then by `freq_rank`; ring 1 takes the first 35 %
(at least 15, at most 25), ring 2 the next 35 %, ring 3 the rest. Families of tools/content/families.json are kept
together: they take the lowest ring of their members, or their own `tier`. Reasons: `n5-freq` (an N5 word placed by
its rank), `freq` (a word outside N5 placed in ring 1 or 2 because its theme has too few N5 words: worth a look),
`n4` / `hors-jlpt` (ring 3), `famille:<id>`, `main` (set by hand).
"""
import argparse
import csv
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORDS = ROOT / "backend" / "content" / "words"
OUT = ROOT / "backend" / "content" / "tiers.csv"
FAMILIES = Path(__file__).resolve().parent / "families.json"
COLUMNS = ["theme", "slug", "jp", "reading", "meaning_fr", "jlpt", "freq_rank", "tier", "reason"]
MAIN = "main"


def jlpt_of(word: dict) -> str:
    for tag in word.get("tags", []):
        if tag.startswith("jlpt-"):
            return tag[5:]
    return ""


def ring_sizes(n: int) -> tuple[int, int]:
    first = min(25, max(15, round(n * 0.35)))
    first = min(first, n)
    second = min(n - first, round(n * 0.35))
    return first, second


def order_key(word: dict) -> tuple:
    return (0 if jlpt_of(word) == "n5" else 1, word["freq_rank"], word["slug"])


def load_themes(words_dir: Path = WORDS) -> dict[str, list[dict]]:
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(words_dir).glob("*.json"))}


def propose(themes: dict[str, list[dict]], families: list[dict], kept: dict[str, tuple[int, str]] | None = None) -> list[dict]:
    kept = kept or {}
    rows: dict[str, dict] = {}
    for theme, words in themes.items():
        ordered = sorted(words, key=order_key)
        first, second = ring_sizes(len(ordered))
        for i, w in enumerate(ordered):
            tier = 1 if i < first else 2 if i < first + second else 3
            level = jlpt_of(w)
            if level == "n5":
                reason = "n5-freq"
            elif tier < 3:
                reason = "freq"
            else:
                reason = level or "hors-jlpt"
            rows[w["slug"]] = {
                "theme": theme, "slug": w["slug"], "jp": w["jp"], "reading": w["reading"],
                "meaning_fr": w["meaning_fr"], "jlpt": level.upper(), "freq_rank": w["freq_rank"],
                "tier": tier, "reason": reason,
            }
    for fam in families:
        members = [rows[s] for s in fam["slugs"] if s in rows]
        if not members:
            continue
        tier = fam.get("tier") or min(r["tier"] for r in members)
        for r in members:
            r["tier"], r["reason"] = tier, f"famille:{fam['id']}"
    for slug, (tier, reason) in kept.items():
        if slug in rows and reason == MAIN:
            rows[slug]["tier"], rows[slug]["reason"] = tier, MAIN
    out = list(rows.values())
    out.sort(key=lambda r: (r["theme"], r["tier"], 0 if r["jlpt"] == "N5" else 1, r["freq_rank"], r["slug"]))
    return out


def to_csv(rows: list[dict]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def read_kept(path: Path) -> dict[str, tuple[int, str]]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {r["slug"]: (int(r["tier"]), r["reason"]) for r in csv.DictReader(f)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--propose", action="store_true", help="write the proposed rings (rows marked main are kept)")
    ap.add_argument("--check", action="store_true", help="fail if the CSV differs from what --propose would write")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    families = json.loads(FAMILIES.read_text(encoding="utf-8"))["families"]
    text = to_csv(propose(load_themes(), families, read_kept(args.out)))
    if args.check:
        same = args.out.exists() and args.out.read_text(encoding="utf-8") == text
        print("tiers.csv up to date" if same else "tiers.csv differs from the proposal: run --propose")
        return 0 if same else 1
    if args.propose:
        args.out.write_text(text, encoding="utf-8")
        print(f"wrote {args.out}")
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())

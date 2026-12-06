"""Build Akane's own web fonts: Shippori Mincho and Zen Kaku Gothic New (SIL OFL 1.1), cut down to the characters
the app shows, as woff2 files served with the app instead of the Google Fonts stylesheet (about 200 kB of CSS and a
few hundred slices).

Offline tool, never run by the app nor by the image build (the frontend image has no Python): its output is
committed. Needs fontTools and brotli, in a scratch virtualenv (not dependencies of the app):

    python3 -m venv /tmp/fonts-venv && /tmp/fonts-venv/bin/pip install fonttools==4.61.1 brotli==1.2.0
    /tmp/fonts-venv/bin/python -I tools/fonts/subset_fonts.py --src /tmp/akane-fonts   # downloads, then builds

Each face (family and weight) becomes a few files: `latin` (Latin, punctuation, symbols: what French or English text
draws), `kana` (CJK punctuation, kana, fullwidth forms), `kanji1` to `kanji6` (the kanji of the content and the
interface, the interface's and the most frequent first) and `kanji7` on (the other jōyō kanji of `joyo.txt`, most
frequent first, 250 a file). Every face holds the 2,136 jōyō kanji, so a writer (a person or an agent) never has to
avoid one. Their @font-face rules carry the unicode-range of the characters each file really holds, so a screen
downloads only what it draws: the jōyō slices only on a screen that draws one of their kanji. Text beyond them (a
learner's message in the village with a rare kanji) falls back to the device's fonts.

Rerun it when content brings new characters: `tools/fonts/test_fonts.py` (in `make check`) fails until then, and
whenever a jōyō kanji is missing.
Writes frontend/src/fonts/*.woff2, frontend/src/fonts/chars.json, frontend/src/theme/fonts.css and the licences
(frontend/src/fonts/OFL-*.txt, frontend/public/fonts/OFL-*.txt).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "frontend" / "src" / "fonts"
CSS = ROOT / "frontend" / "src" / "theme" / "fonts.css"
CHARS = OUT_DIR / "chars.json"
PUBLIC = ROOT / "frontend" / "public" / "fonts"
JOYO = Path(__file__).resolve().parent / "joyo.txt"

# google/fonts at a fixed commit: the same files every run.
COMMIT = "4662aa00aa3cbe69de11428b65ead922c2ab9683"
BASE_URL = f"https://raw.githubusercontent.com/google/fonts/{COMMIT}/ofl/"
FACES = [
    # family, weight, file in google/fonts, sha256
    ("Shippori Mincho", 500, "shipporimincho/ShipporiMincho-Medium.ttf",
     "700e505afc4cded2338eba29478a041e04c1c2ea5114fbb3e0b04e76c302c5d8"),
    ("Shippori Mincho", 700, "shipporimincho/ShipporiMincho-Bold.ttf",
     "63bc4eddc74793f671c3ab827c5175e773ffbe569d0bf50ee65375ea9e3bc286"),
    ("Shippori Mincho", 800, "shipporimincho/ShipporiMincho-ExtraBold.ttf",
     "bdb787644b4b347e9a7efdd576f0d16ee4528cc9b5c86d23e06fa1a14ae0444c"),
    ("Zen Kaku Gothic New", 400, "zenkakugothicnew/ZenKakuGothicNew-Regular.ttf",
     "b840cd07a67d89cacca44249ae49aa99ee7640eb5ce623be8d8983d6aabac801"),
    ("Zen Kaku Gothic New", 500, "zenkakugothicnew/ZenKakuGothicNew-Medium.ttf",
     "651a3f7280b7f36262601ee76d8388a8dc4372dcc67aff025a608939a562b525"),
    ("Zen Kaku Gothic New", 700, "zenkakugothicnew/ZenKakuGothicNew-Bold.ttf",
     "0081cedabc4921982fcd061f845a005664ac7fb642af2dd34b4007bc63ccd235"),
    ("Zen Kaku Gothic New", 900, "zenkakugothicnew/ZenKakuGothicNew-Black.ttf",
     "795819a979184981842994d8f4eb9e14ce443d687bd5e731d6ca67ded8f92261"),
]
LICENCES = ["shipporimincho/OFL.txt", "zenkakugothicnew/OFL.txt"]

# Sizes of the kanji slices of the app (the last one takes the rest): a slice of 250 kanji of Shippori Mincho weighs
# ~45 kB. Then the jōyō kanji the app does not use yet, JOYO_SLICE at a time.
KANJI_SLICES = (250, 250, 300, 300, 250)
JOYO_SLICE = 250

# The 2010 jōyō list made four traditional forms official that Zen Kaku Gothic New does not draw (Shippori Mincho draws
# them). The forms in everyday use, which every face draws, go in the fonts too, so a writer can use them there.
JOYO_FORMS = {"剝": "剥", "塡": "填", "頰": "頬", "𠮟": "叱"}
FACE_GAPS = {"Zen Kaku Gothic New": "".join(JOYO_FORMS)}

# Always in `base`, whatever the content says today: what a learner types or the interface may grow into.
BASE_RANGES = [
    (0x20, 0x7E),  # Basic Latin
    (0xA0, 0xFF),  # Latin-1 (French)
    (0x152, 0x153),  # Œ œ
    # Hepburn macrons (Ā ā Ē ē Ī ī Ō ō Ū ū): the rōmaji crutch of the débutants writes any long vowel.
    (0x100, 0x101), (0x112, 0x113), (0x12A, 0x12B), (0x14C, 0x14D), (0x16A, 0x16B),
    (0x2010, 0x2027),  # dashes, quotes, bullets, ellipsis
    (0x2030, 0x203A),  # per mille, primes, angle quotes
    (0x20AC, 0x20AC),  # €
    (0x2190, 0x2199),  # arrows
    (0x3000, 0x303F),  # CJK punctuation
    (0x3041, 0x309F),  # hiragana
    (0x30A0, 0x30FF),  # katakana
    (0xFF01, 0xFF5E),  # fullwidth forms
]


def is_kanji(cp: int) -> bool:
    return (0x4E00 <= cp <= 0x9FFF or 0x3400 <= cp <= 0x4DBF or 0xF900 <= cp <= 0xFAFF
            or 0x2E80 <= cp <= 0x2FDF or 0x20000 <= cp <= 0x2FA1F)


def source_files(root: Path = ROOT) -> list[Path]:
    """Every file whose text the app may show: the content, the interface (i18n and screens) and the server's
    labels (cosmetics, achievements, stickers...). Tests and vendored code are left out."""
    out = sorted((root / "backend" / "content").rglob("*.json"))
    for p in sorted((root / "frontend" / "src").rglob("*")):
        if p.suffix not in (".js", ".jsx", ".css") or "vendor" in p.parts or ".test." in p.name:
            continue
        out.append(p)
    out += [p for p in sorted((root / "backend" / "app").rglob("*.py")) if not p.name.startswith("test_")]
    return out


def joyo() -> list[int]:
    """The 2,136 jōyō kanji, in the order of joyo.txt (most frequent first)."""
    text = "".join(line for line in JOYO.read_text(encoding="utf-8").splitlines() if not line.startswith("#"))
    return [ord(c) for c in text if not c.isspace()]


def joyo_and_forms() -> list[int]:
    """The jōyō kanji, then the everyday forms of the four a face lacks (JOYO_FORMS)."""
    return joyo() + [ord(c) for c in JOYO_FORMS.values()]


def used_chars(root: Path = ROOT) -> set[int]:
    used: set[int] = set()
    for p in source_files(root):
        used |= {ord(c) for c in p.read_text(encoding="utf-8")}
    return used


def collect(root: Path = ROOT) -> tuple[set[int], set[int]]:
    """(base, kanji) code points the fonts must hold: what the app ships, and every jōyō kanji."""
    used = used_chars(root)
    base = {cp for lo, hi in BASE_RANGES for cp in range(lo, hi + 1)}
    kanji = {cp for cp in used if is_kanji(cp)} | set(joyo_and_forms())
    # Other non-ASCII characters the app uses (·, ★, ▶...); emoji and control marks stay with the device's fonts.
    base |= {cp for cp in used if cp > 0x7F and not is_kanji(cp) and cp < 0x1F000 and chr(cp).isprintable()}
    return base, kanji


def kanji_slices(kanji: set[int], root: Path = ROOT) -> list[list[int]]:
    """The kanji cut in slices, as Google Fonts does, so a screen fetches only the slices it draws: first the kanji
    of the interface (hanko, labels: Home's own) with the most frequent ones of the content, then the others by
    frequency; then the jōyō kanji the app does not use, in the order of joyo.txt. Deterministic: frequency, then
    code point."""
    app = {cp for cp in used_chars(root) if is_kanji(cp)} & kanji
    # By code point, so each of these slices covers one span (see build).
    extra = sorted(cp for cp in joyo_and_forms() if cp in kanji and cp not in app)
    kanji = app
    freq: dict[int, int] = {}
    for p in sorted((root / "backend" / "content").rglob("*.json")):
        for c in p.read_text(encoding="utf-8"):
            if ord(c) in kanji:
                freq[ord(c)] = freq.get(ord(c), 0) + 1
    ui: set[int] = set()
    for p in source_files(root):
        if "frontend" in p.parts:
            ui |= {ord(c) for c in p.read_text(encoding="utf-8") if ord(c) in kanji}
    order = sorted(ui, key=lambda cp: (-freq.get(cp, 0), cp))
    order += sorted(kanji - ui, key=lambda cp: (-freq.get(cp, 0), cp))
    slices, start = [], 0
    for size in KANJI_SLICES:
        slices.append(order[start:start + size])
        start += size
    slices.append(order[start:])
    slices = [s for s in slices if s]
    slices += [extra[i:i + JOYO_SLICE] for i in range(0, len(extra), JOYO_SLICE)]
    return slices


def app_slice_count(root: Path = ROOT) -> int:
    """How many of kanji_slices are the app's own (the others are the jōyō slices)."""
    app = {cp for cp in used_chars(root) if is_kanji(cp)}
    n, total = 0, len(app)
    for size in KANJI_SLICES:
        if total <= 0:
            return n
        n, total = n + 1, total - size
    return n + (1 if total > 0 else 0)


def span_range(cps) -> str:
    """The unicode-range of a jōyō slice: one span over its kanji of the CJK Unified Ideographs block, and the others
    (𠮟, U+20B9F) one by one, so the span never reaches emoji, hangul or fullwidth forms, which would fetch the file for
    nothing."""
    block = [cp for cp in cps if 0x4E00 <= cp <= 0x9FFF]
    parts = [f"U+{min(block):X}-{max(block):X}"] if block else []
    return ", ".join(parts + [f"U+{cp:X}" for cp in sorted(set(cps) - set(block))])


def ranges(cps) -> str:
    """unicode-range of a set of code points: U+20-7E, U+A0..."""
    out, run = [], []
    for cp in sorted(cps):
        if run and cp == run[-1] + 1 and cp < 0x10000:  # a supplementary kanji stays alone (never an emoji span)
            run.append(cp)
            continue
        if run:
            out.append(run)
        run = [cp]
    if run:
        out.append(run)
    return ", ".join(f"U+{r[0]:X}" if len(r) == 1 else f"U+{r[0]:X}-{r[-1]:X}" for r in out)


def fetch(src: Path) -> None:
    src.mkdir(parents=True, exist_ok=True)
    for _, _, name, sha in FACES:
        dest = src / name
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            print("download", name, file=sys.stderr)
            with urllib.request.urlopen(BASE_URL + name) as r:
                dest.write_bytes(r.read())
        digest = hashlib.sha256(dest.read_bytes()).hexdigest()
        if digest != sha:
            raise SystemExit(f"{name}: sha256 {digest}, expected {sha}")
    for name in LICENCES:
        dest = src / name
        if not dest.exists():
            with urllib.request.urlopen(BASE_URL + name) as r:
                dest.write_bytes(r.read())


def slug(family: str) -> str:
    return family.lower().replace(" ", "-")


def build(src: Path) -> None:
    from fontTools import subset
    from fontTools.ttLib import TTFont

    base, kanji = collect()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for old in OUT_DIR.glob("*.woff2"):
        old.unlink()
    rules = []
    lacking_by_face = {}
    for family, weight, name, _ in FACES:
        cmap = set(TTFont(src / name)["cmap"].getBestCmap())
        lacking = "".join(chr(cp) for cp in joyo() if cp not in cmap)
        if lacking != FACE_GAPS.get(family, ""):
            raise SystemExit(f"{name} lacks the jōyō kanji {lacking!r}, FACE_GAPS says {FACE_GAPS.get(family, '')!r}")
        latin = {cp for cp in base if cp < 0x2E80}
        slices = kanji_slices(kanji)
        own = app_slice_count()
        parts = [("latin", latin), ("kana", base - latin)] + [(f"kanji{n}", set(sl)) for n, sl in enumerate(slices, start=1)]
        lacking_by_face[f"{family} {weight}"] = "".join(chr(cp) for cp in joyo() if cp not in cmap)
        for part, cps in parts:
            held = cps & cmap
            options = subset.Options()
            options.flavor = "woff2"
            options.layout_features = ["*"]  # kerning, proportional kana, vertical forms: as Google serves them
            options.hinting = False
            options.desubroutinize = True
            options.name_IDs = ["*"]
            options.notdef_outline = True
            font = TTFont(src / name)
            sub = subset.Subsetter(options)
            sub.populate(unicodes=sorted(held))
            sub.subset(font)
            out = OUT_DIR / f"{slug(family)}-{weight}-{part}.woff2"
            font.flavor = "woff2"
            font.save(out)
            # A jōyō slice declares the whole span of its code points: one short range instead of hundreds (the first
            # load carries this CSS). Its rule comes before the others, and the browser tries the last rule first, so a
            # kanji of the app's slices never fetches it; a kanji in the span that no file holds (a rare one in a
            # village message) fetches it for nothing, then falls back to the device's fonts.
            span = part.startswith("kanji") and int(part[5:]) > own and held
            urange = span_range(held) if span else ranges(held)
            rules.append((family, weight, out.name, urange, out.stat().st_size, bool(span)))
            print(f"{out.name}: {len(held)} glyphs, {out.stat().st_size / 1024:.0f} kB", file=sys.stderr)
    css = [
        "/* Built by tools/fonts/subset_fonts.py: never edit by hand. Shippori Mincho and Zen Kaku Gothic New, SIL Open",
        "   Font License 1.1 (frontend/src/fonts/OFL-*.txt), cut down to the characters Akane shows; each file is",
        "   fetched only when a character of its unicode-range is drawn. The jōyō slices (first) declare a span: the",
        "   browser tries the last rule first, so the app's own slices are always asked before them. */",
    ]
    for family, weight, file, urange, _, _ in sorted(rules, key=lambda r: not r[5]):
        css += [
            "@font-face {",
            f"  font-family: '{family}';",
            "  font-style: normal;",
            f"  font-weight: {weight};",
            "  font-display: swap;",
            f"  src: url('../fonts/{file}') format('woff2');",
            f"  unicode-range: {urange};",
            "}",
        ]
    CSS.write_text("\n".join(css) + "\n", encoding="utf-8")
    CHARS.write_text(json.dumps({"base": "".join(map(chr, sorted(base))), "kanji": "".join(map(chr, sorted(kanji))),
                                 "joyo_lacking": lacking_by_face},
                                ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    # The licence goes with the fonts: in the sources, and served beside them (/fonts/OFL-*.txt).
    PUBLIC.mkdir(parents=True, exist_ok=True)
    for name in LICENCES:
        text = (src / name).read_bytes()
        (OUT_DIR / f"OFL-{name.split('/')[0]}.txt").write_bytes(text)
        (PUBLIC / f"OFL-{name.split('/')[0]}.txt").write_bytes(text)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--src", type=Path, default=Path("/tmp/akane-fonts"), help="where the source fonts are kept")
    args = parser.parse_args()
    fetch(args.src)
    build(args.src)


if __name__ == "__main__":
    main()

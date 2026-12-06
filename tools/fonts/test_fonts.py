"""The committed fonts (tools/fonts/subset_fonts.py) hold every character the app ships, and theme/fonts.css only
names files that exist. Standard library only: run by `make check` with the backend's virtualenv."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import subset_fonts as fonts  # noqa: E402


def test_every_character_of_the_app_is_in_the_fonts():
    built = json.loads(fonts.CHARS.read_text(encoding="utf-8"))
    base, kanji = fonts.collect()
    missing = sorted(chr(cp) for cp in (base - {ord(c) for c in built["base"]})
                     | (kanji - {ord(c) for c in built["kanji"]}))
    assert not missing, (
        f"Characters not in the fonts yet: {''.join(missing)}. Rerun tools/fonts/subset_fonts.py "
        "(see its docstring)."
    )


def test_every_joyo_kanji_is_in_every_face():
    """The 2,136 jōyō kanji are all there, so nobody writes around a missing one (染 in kana, 丘 as おか)."""
    joyo = fonts.joyo()
    assert len(joyo) == len(set(joyo)) == 2136
    built = {ord(c) for c in json.loads(fonts.CHARS.read_text(encoding="utf-8"))["kanji"]}
    missing = "".join(chr(cp) for cp in joyo if cp not in built)
    assert not missing, f"Jōyō kanji not in the fonts: {missing}. Rerun tools/fonts/subset_fonts.py (see its docstring)."
    # Each face holds them all but the official forms its source font does not draw (FACE_GAPS), and holds the
    # everyday form of each of those instead.
    lacking = json.loads(fonts.CHARS.read_text(encoding="utf-8"))["joyo_lacking"]
    assert set(lacking) == {f"{family} {weight}" for family, weight, _, _ in fonts.FACES}
    for face, chars in lacking.items():
        family = face.rsplit(" ", 1)[0]
        assert chars == fonts.FACE_GAPS.get(family, ""), f"{face} lacks jōyō kanji: {chars}"
        assert all(ord(fonts.JOYO_FORMS[c]) in built for c in chars)
    # And the stylesheet sends each of them to a file: the union of a face's unicode-range covers them.
    css = fonts.CSS.read_text(encoding="utf-8")
    covered: dict[tuple[str, str], set[int]] = {}
    for family, weight, urange in re.findall(
        r"font-family: '([^']+)';\n  font-style: normal;\n  font-weight: (\d+);\n.*?\n  unicode-range: ([^;]+);", css, re.S
    ):
        cps = covered.setdefault((family, weight), set())
        for part in urange.split(", "):
            lo, _, hi = part[2:].partition("-")
            cps.update(range(int(lo, 16), int(hi or lo, 16) + 1))
    assert len(covered) == len(fonts.FACES)
    for (family, weight), cps in covered.items():
        gaps = lacking[f"{family} {weight}"]
        unsent = "".join(chr(cp) for cp in joyo if cp not in cps and chr(cp) not in gaps)
        assert not unsent, f"{family} {weight}: no file declared for {unsent}"


def test_fonts_css_names_existing_files_and_every_face():
    css = fonts.CSS.read_text(encoding="utf-8")
    files = re.findall(r"url\('\.\./fonts/([^']+)'\)", css)
    assert files and all((fonts.OUT_DIR / f).is_file() for f in files)
    assert {f.name for f in fonts.OUT_DIR.glob("*.woff2")} == set(files)
    faces = set(re.findall(r"font-family: '([^']+)';\n  font-style: normal;\n  font-weight: (\d+);", css))
    assert faces == {(family, str(weight)) for family, weight, _, _ in fonts.FACES}
    assert css.count("font-display: swap;") == len(files)


def test_the_licence_goes_with_the_fonts():
    for name in ("shipporimincho", "zenkakugothicnew"):
        for folder in (fonts.OUT_DIR, fonts.PUBLIC):
            assert "SIL Open Font License" in (folder / f"OFL-{name}.txt").read_text(encoding="utf-8")


def test_ranges_are_compact():
    assert fonts.ranges({0x41, 0x42, 0x43, 0x45}) == "U+41-43, U+45"


def test_no_range_reaches_beyond_the_cjk_block():
    """A jōyō slice declares a span: kept inside the CJK Unified Ideographs block (U+4E00-9FFF) with 𠮟 apart, so an
    emoji, hangul or a fullwidth form never fetches a kanji file for nothing."""
    css = fonts.CSS.read_text(encoding="utf-8")
    for urange in re.findall(r"unicode-range: ([^;]+);", css):
        for part in urange.split(", "):
            lo, _, hi = part[2:].partition("-")
            if hi:
                assert int(hi, 16) < 0x10000, f"{part} reaches the supplementary planes (emoji)"
                assert not (int(lo, 16) <= 0x9FFF < int(hi, 16)), f"{part} runs past the CJK block"
    assert fonts.span_range([0x4E32, 0x5E38, 0x20B9F]) == "U+4E32-5E38, U+20B9F"

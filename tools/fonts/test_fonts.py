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

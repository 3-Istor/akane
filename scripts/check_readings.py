"""Cross-check every word's jp/reading pair against JMdict (dev only).

Needs `pip install jamdict jamdict-data` (not in backend/requirements.txt).
Usage: python3 scripts/check_readings.py
"""
import json
import sys
from pathlib import Path

from jamdict import Jamdict

# Pairs JMdict lists only under another headword; checked by hand.
KNOWN_OK = {("月", "がつ"), ("お疲れ様です", "おつかれさまです")}

jam = Jamdict()
problems = []
for path in sorted(Path(__file__).resolve().parents[1].glob("backend/content/words/*.json")):
    for word in json.loads(path.read_text()):
        pair = (word["jp"], word["reading"])
        if pair in KNOWN_OK:
            continue
        result = jam.lookup(word["jp"])
        readings = {k.text for e in result.entries for k in e.kana_forms}
        if word["reading"] not in readings and word["jp"] != word["reading"]:
            problems.append(f"{path.name} {word['slug']}: {word['jp']} / {word['reading']}")
print("\n".join(problems) or "all readings found in JMdict")
sys.exit(1 if problems else 0)

import csv
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("tiers", HERE / "tiers.py")
tiers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tiers)


def _families():
    return json.loads((HERE / "families.json").read_text(encoding="utf-8"))["families"]


def test_proposal_is_deterministic_and_covers_every_word():
    themes = tiers.load_themes()
    a = tiers.to_csv(tiers.propose(themes, _families()))
    b = tiers.to_csv(tiers.propose(themes, _families()))
    assert a == b
    slugs = {w["slug"] for words in themes.values() for w in words}
    rows = list(csv.DictReader(a.splitlines()))
    assert {r["slug"] for r in rows} == slugs
    assert {r["tier"] for r in rows} <= {"1", "2", "3"}


def test_base_colours_stay_together_in_the_first_ring():
    rows = {r["slug"]: r for r in tiers.propose(tiers.load_themes(), _families())}
    assert [rows[s]["tier"] for s in ("akai", "aoi", "shiroi", "kuroi")] == [1, 1, 1, 1]
    assert rows["kiiroi"]["tier"] == 2
    days = {rows[s]["tier"] for s in ("getsuyoubi", "kayoubi", "suiyoubi", "mokuyoubi", "kinyoubi", "doyoubi", "nichiyoubi")}
    assert len(days) == 1


def test_ring_sizes():
    assert tiers.ring_sizes(60) == (21, 21)
    assert tiers.ring_sizes(100) == (25, 35)
    assert tiers.ring_sizes(20) == (15, 5)


def test_rows_set_by_hand_are_kept():
    themes = tiers.load_themes()
    rows = {r["slug"]: r for r in tiers.propose(themes, _families(), {"gohan": (3, "main")})}
    assert rows["gohan"]["tier"] == 3 and rows["gohan"]["reason"] == "main"


def test_committed_csv_is_up_to_date():
    assert tiers.main(["--check"]) == 0

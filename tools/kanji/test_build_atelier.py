import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_atelier as ba  # noqa: E402


def test_the_most_profitable_components_come_first_in_paliers():
    kanji = {
        "海": {"components": [{"c": "氵", "phon": False}, {"c": "毎", "phon": True}]},
        "池": {"components": [{"c": "氵", "phon": False}, {"c": "也", "phon": True}]},
        "湖": {"components": [{"c": "氵", "phon": False}, {"c": "胡", "phon": True}]},
        "休": {"components": [{"c": "亻", "phon": False}, {"c": "木", "phon": False}]},
        "林": {"components": [{"c": "木", "phon": False}]},
        "森": {"components": [{"c": "木", "phon": False}]},
        "三": {"components": [{"c": "一", "phon": False}]},
        "上": {"components": [{"c": "一", "phon": False}]},
        "下": {"components": [{"c": "一", "phon": False}]},
    }
    data = ba.build(kanji, {"一"})
    # 氵 and 木 are in three kanji each: 氵 first, its first kanji (海) comes before 休. 一 is set aside, 亻 too rare.
    assert data["paliers"] == [{"n": 1, "components": ["氵", "木"]}]
    assert data["components"]["氵"] == {"kanji": ["海", "池", "湖"], "phon": []}
    assert data["components"]["木"]["kanji"] == ["休", "林", "森"]


def test_paliers_are_cut_by_size(monkeypatch):
    monkeypatch.setattr(ba, "PALIER_SIZE", 2)
    kanji = {f"{c}{n}": {"components": [{"c": c, "phon": n == 0}]} for c in "ABCDE" for n in range(3)}
    data = ba.build(kanji, set())
    assert [p["components"] for p in data["paliers"]] == [["A", "B"], ["C", "D"], ["E"]]
    assert data["components"]["A"]["phon"] == ["A0"]


def test_the_repository_file_is_up_to_date():
    assert ba.main(["--check"]) == 0

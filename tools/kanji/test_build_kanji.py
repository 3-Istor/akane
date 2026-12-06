import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import build_kanji as bk  # noqa: E402

SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:kvg="http://kanjivg.tagaini.net" width="109" height="109" viewBox="0 0 109 109">
<g id="kvg:StrokePaths_06674" style="fill:none">
<g id="kvg:06674" kvg:element="晴">
  <g id="kvg:06674-g1" kvg:element="日" kvg:position="left" kvg:radical="general">
    <path id="kvg:06674-s1" d="M10,10L10,50"/>
  </g>
  <g id="kvg:06674-g2" kvg:element="青" kvg:position="right" kvg:phon="青">
    <g kvg:element="龶"><path id="kvg:06674-s2" d="M50,10c10,0,20,0,30,0"/></g>
    <g kvg:element="月"><path id="kvg:06674-s3" d="M50,50l30,0"/></g>
  </g>
  <g kvg:element="CDP-8CB8"><path d="M1,1L2,2"/></g>
</g>
</g>
<g id="kvg:StrokeNumbers_06674"><text>1</text></g>
</svg>"""

SPLIT = """<svg xmlns="http://www.w3.org/2000/svg" xmlns:kvg="http://kanjivg.tagaini.net">
<g id="kvg:StrokePaths_0x"><g id="kvg:0x" kvg:element="X">
  <g kvg:element="口" kvg:part="1"><path d="M0,0L1,1"/></g>
  <g kvg:element="氵" kvg:original="水"><path d="M0,0L1,1"/></g>
  <g kvg:element="口" kvg:part="2"><path d="M0,0L1,1"/></g>
</g></g></svg>"""

ATOMIC = """<svg xmlns="http://www.w3.org/2000/svg" xmlns:kvg="http://kanjivg.tagaini.net">
<g id="kvg:StrokePaths_04e00"><g id="kvg:04e00" kvg:element="一"><path d="M10,50C30,50,60,48,99,50"/></g></g></svg>"""


def test_kanji_of_words_in_order_of_the_most_frequent_word():
    words = [
        {"jp": "時間", "freq_rank": 5},
        {"jp": "私", "freq_rank": 1},
        {"jp": "あの時", "freq_rank": 2},
        {"jp": "人々", "freq_rank": 3},
    ]
    assert bk.kanji_of_words(words) == ["私", "時", "人", "間"]


def test_path_points_follows_lines_and_curves():
    pts = bk.path_points("M10,10L10,50")
    assert pts == [(10.0, 10.0), (10.0, 50.0)]
    pts = bk.path_points("M10,10c10,0,20,0,30,0")
    assert pts[0] == (10.0, 10.0) and pts[-1] == pytest.approx((40.0, 10.0))
    # S mirrors the previous control point; numbers glued with minus signs (KanjiVG style).
    pts = bk.path_points("M0,0C0,10,10,10,10,0s10-10,10,0")
    assert pts[-1] == pytest.approx((20.0, 0.0))
    assert min(y for _, y in pts) < -1  # the mirrored half dips below
    assert bk.path_points("M0,0h5v5z")[-1] == (0.0, 0.0)


def test_path_points_refuses_arcs():
    with pytest.raises(ValueError):
        bk.path_points("M0,0A5,5,0,0,1,10,10")


def test_parse_kanjivg_reads_strokes_components_and_phonetic():
    kv = bk.parse_kanjivg(SVG)
    assert kv["strokes"] == ["M10,10L10,50", "M50,10c10,0,20,0,30,0", "M50,50l30,0", "M1,1L2,2"]
    assert kv["components"] == [{"c": "日", "phon": False, "s": [0]}, {"c": "青", "phon": True, "s": [1, 2]}]
    assert kv["phon"] == "青" and "".join(map(chr, kv["inner"])) == "日青龶月"


def test_parse_kanjivg_merges_split_parts_and_keeps_the_original_form():
    kv = bk.parse_kanjivg(SPLIT)
    assert kv["components"] == [{"c": "口", "phon": False, "s": [0, 2]},
                                {"c": "氵", "phon": False, "original": "水", "s": [1]}]


def test_parse_kanjivg_reads_the_newer_namespace():
    kv = bk.parse_kanjivg(SVG.replace('xmlns:kvg="http://kanjivg.tagaini.net"', 'xmlns:kvg="https://kanjivg.tagaini.net/"'))
    assert [c["c"] for c in kv["components"]] == ["日", "青"] and kv["phon"] == "青"


def test_add_groups_writes_the_strokes_of_each_component(tmp_path):
    (tmp_path / "06674.svg").write_text(SVG, encoding="utf-8")
    kv = bk.parse_kanjivg(SVG)
    data = {"kanji": {
        "晴": {"strokes": kv["strokes"], "components": [{"c": "日", "phon": False}, {"c": "青", "phon": True}]},
        "雨": {"strokes": ["M0,0L1,1"], "components": [{"c": "一", "phon": False, "s": [9]}]},
    }}
    assert bk.add_groups(data, tmp_path) == ["雨"]  # no KanjiVG file: no stroke group, an old one dropped
    assert [c["s"] for c in data["kanji"]["晴"]["components"]] == [[0], [1, 2]]
    assert "".join(map(chr, data["kanji"]["晴"]["inner"])) == "日青龶月"
    assert "s" not in data["kanji"]["雨"]["components"][0]


def test_an_atomic_kanji_has_no_components():
    kv = bk.parse_kanjivg(ATOMIC)
    assert kv["components"] == [] and len(kv["strokes"]) == 1 and kv["phon"] is None


def entry(on, grade=2):
    return {"on": on, "grade": grade, "meaning_fr": "f", "meaning_en": "e"}


def test_family_counts_how_many_share_the_reading():
    dic = {"寺": entry(["ジ"]), "時": entry(["ジ"]), "持": entry(["ジ"]), "待": entry(["タイ"]), "特": entry(["トク"]),
           "峙": entry(["ジ"], grade=None)}
    fam = bk.family("寺", ["時", "持", "待", "特", "峙"], dic)
    assert fam["reading"] == "ジ" and fam["same"] == 3
    assert [m["c"] for m in fam["members"]] == ["寺", "時", "持", "待", "特"]  # 峙 is not jōyō


def test_family_tie_prefers_the_phonetic_reading_and_needs_two_members():
    dic = {"方": entry(["ホウ"]), "防": entry(["ボウ"]), "訪": entry(["ホウ"]), "妨": entry(["ボウ"])}
    assert bk.family("方", ["防", "訪", "妨"], dic)["reading"] == "ホウ"
    assert bk.family("方", [], dic) is None
    assert bk.family("厶", ["私", "台"], {"私": entry(["シ"]), "台": entry(["ダイ"])}) is None
    assert bk.head_of("戋/戔V") == "戋"


def test_family_counts_main_readings_only():
    # 聞 is ブン first: KANJIDIC2 also lists モン, but the family of 門 must not claim it.
    dic = {"門": entry(["モン"]), "問": entry(["モン"]), "聞": entry(["ブン", "モン"])}
    fam = bk.family("門", ["問", "聞"], dic)
    assert fam["reading"] == "モン" and fam["same"] == 2
    # 会 and 絵 are カイ first, エ second: the family is カイ, not エ (kana order used to pick エ).
    dic = {"会": entry(["カイ", "エ"]), "絵": entry(["カイ", "エ"])}
    assert bk.family("会", ["絵"], dic)["reading"] == "カイ"
    # 山 (サン, セン) and 仙 (セン): nobody shares a main reading, so no family.
    assert bk.family("山", ["仙"], {"山": entry(["サン", "セン"]), "仙": entry(["セン"])}) is None


def test_main_readings_a_dakuten_apart_make_a_family():
    dic = {"度": entry(["ド", "ト"]), "渡": entry(["ト"])}
    fam = bk.family("度", ["渡"], dic)
    assert fam["reading"] == "ド" and fam["same"] == 1  # the phonetic's own reading wins the tie
    assert bk.plain("ボウ") == "ホウ" and bk.plain("パン") == "ハン"


def test_refamily_counts_an_existing_file_again():
    data = {"families": {
        "門": {"phon": "門", "head": "門", "reading": "モン", "same": 3, "members": [
            {"c": "門", "on": ["モン"]}, {"c": "問", "on": ["モン"]}, {"c": "聞", "on": ["ブン", "モン"]}]},
        "山": {"phon": "山", "head": "山", "reading": "セン", "same": 2, "members": [
            {"c": "山", "on": ["サン", "セン"]}, {"c": "仙", "on": ["セン"]}]},
    }}
    out = bk.refamily(data)
    assert set(out) == {"門"} and out["門"]["same"] == 2 and len(out["門"]["members"]) == 3


def test_kanjidic_entry():
    r = lambda t, v: NS(r_type=t, value=v)  # noqa: E731
    m = lambda lang, v: NS(m_lang=lang, value=v)  # noqa: E731
    char = NS(grade="2", rm_groups=[NS(readings=[r("pinyin", "qing2"), r("ja_on", "セイ"), r("ja_kun", "は.れる")],
                                         meanings=[m("", "clear up"), m("fr", "éclaircir"), m("es", "x")])])
    assert bk.kanjidic_entry(char) == {"on": ["セイ"], "kun": ["は.れる"], "grade": 2,
                                       "meaning_en": "clear up", "meaning_fr": "éclaircir"}
    char.rm_groups[0].meanings = [m("", "clear up")]
    assert bk.kanjidic_entry(char)["meaning_fr"] == "clear up"


def test_build_families_keeps_used_phonetics_and_heads():
    kanji = {"晴": {"phon": "青"}, "寺": {"phon": None}}
    dic = {"青": entry(["セイ"]), "晴": entry(["セイ"]), "寺": entry(["ジ"]), "時": entry(["ジ"]), "白": entry(["ハク"])}
    out = bk.build_families(kanji, {"青": ["晴"], "寺": ["時"], "白": ["泊"]}, dic)
    assert set(out) == {"青", "寺"}

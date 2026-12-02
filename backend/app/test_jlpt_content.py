"""The JLPT item bank: schema, sanity checks, and the repository's bank itself."""
import json
from collections import Counter

import pytest

from app.content.jlpt import (
    BANK_DIR,
    LISTENING_DIR,
    SECTION_OF,
    load_bank,
    load_listening,
    seed_b,
)
from app.content.schema import ContentError, has_kanji

WORDS = {"shinbun", "taberu"}


def item(**kw):
    base = {
        "id": "n5-kr-01",
        "level": "N5",
        "type": "kanji_reading",
        "b": -2.2,
        "stem": "まいあさ 新聞を よみます。",
        "target": "新聞",
        "options": [
            {"t": "しんぶん", "ok": True},
            {"t": "しんもん"},
            {"t": "じんぶん"},
            {"t": "しぶん"},
        ],
        "explanation_fr": "新聞 se lit しんぶん : le journal.",
        "explanation_en": "新聞 is read しんぶん: newspaper.",
    }
    base.update(kw)
    return base


def write(tmp_path, items, name="a.json"):
    d = tmp_path / "items"
    d.mkdir(exist_ok=True)
    (d / name).write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    return d


def test_a_valid_item_loads_with_its_section(tmp_path):
    bank = load_bank(write(tmp_path, [item()]), WORDS)
    assert len(bank) == 1
    assert bank[0].section == "vocab"
    assert bank[0].answer == 0


@pytest.mark.parametrize(
    "change, message",
    [
        ({"options": [{"t": "しんぶん", "ok": True}, {"t": "しんもん", "ok": True}, {"t": "a"}, {"t": "b"}]}, "exactly one"),
        ({"options": [{"t": "しんぶん"}, {"t": "しんもん"}, {"t": "じんぶん"}, {"t": "しぶん"}]}, "exactly one"),
        ({"options": [{"t": "しんぶん", "ok": True}, {"t": "しんもん"}, {"t": "しんもん"}, {"t": "しぶん"}]}, "distinct"),
        ({"options": [{"t": "しんぶん", "ok": True}, {"t": "しんもん"}, {"t": "じんぶん"}]}, "4"),
        ({"target": "雑誌"}, "exactly once"),
        ({"target": "まいあさ"}, "kanji"),
        ({"options": [{"t": "しんぶん", "ok": True}, {"t": "新聞"}, {"t": "じんぶん"}, {"t": "しぶん"}]}, "kana"),
        ({"level": "N1"}, "level"),
        ({"type": "essay"}, "type"),
        ({"explanation_fr": "un tiret — non"}, "em dash"),
        ({"id": "N5 kr"}, "slug"),
        ({"b": -0.5}, "seed"),
        ({"word": "inconnu"}, "unknown word"),
    ],
)
def test_bad_items_are_refused(tmp_path, change, message):
    with pytest.raises(ContentError, match=message):
        load_bank(write(tmp_path, [item(**change)]), WORDS)


def test_duplicate_ids_are_refused_across_files(tmp_path):
    write(tmp_path, [item()], "a.json")
    d = write(tmp_path, [item()], "b.json")
    with pytest.raises(ContentError, match="duplicate id"):
        load_bank(d, WORDS)


def test_orthography_wants_a_kana_target_and_written_options(tmp_path):
    ok = item(
        id="n5-or-01", type="orthography", b=-2.0, stem="あしたは がっこうへ いきます。", target="がっこう",
        options=[{"t": "学校", "ok": True}, {"t": "学交"}, {"t": "字校"}, {"t": "学枚"}],
    )
    assert load_bank(write(tmp_path, [ok]), WORDS)[0].section == "vocab"
    bad = {**ok, "options": [{"t": "学校", "ok": True}, {"t": "がっこ"}, {"t": "字校"}, {"t": "学枚"}]}
    with pytest.raises(ContentError, match="written"):
        load_bank(write(tmp_path, [bad]), WORDS)


def test_a_gap_sentence_needs_one_gap(tmp_path):
    ok = item(
        id="n5-gf-01", type="grammar_form", b=-2.0, stem="わたしは まいあさ パン（　）たべます。", target=None,
        options=[{"t": "を", "ok": True}, {"t": "が"}, {"t": "に"}, {"t": "で"}],
    )
    assert load_bank(write(tmp_path, [ok]), WORDS)[0].section == "grammar"
    with pytest.raises(ContentError, match="（　）"):
        load_bank(write(tmp_path, [{**ok, "stem": "わたしは パンを たべます。"}]), WORDS)


def test_sentence_order_must_rebuild_the_sentence_with_the_star_piece(tmp_path):
    ok = item(
        id="n5-so-01", type="sentence_order", b=-1.7, target=None,
        stem="きのう ＿＿ ＿＿ ＿★＿ ＿＿ かいました。",
        sentence="きのう デパートで あかい かさを かいました。",
        options=[{"t": "デパート"}, {"t": "で"}, {"t": "あかい", "ok": True}, {"t": "かさを"}],
    )
    assert load_bank(write(tmp_path, [ok]), WORDS)[0].section == "grammar"
    wrong_star = {**ok, "options": [{"t": "デパート", "ok": True}, {"t": "で"}, {"t": "あかい"}, {"t": "かさを"}]}
    with pytest.raises(ContentError, match="★"):
        load_bank(write(tmp_path, [wrong_star]), WORDS)
    no_fit = {**ok, "sentence": "きのう ほんやで ほんを かいました。"}
    with pytest.raises(ContentError, match="rebuild"):
        load_bank(write(tmp_path, [no_fit]), WORDS)


def test_short_reading_needs_a_passage_and_a_question(tmp_path):
    ok = item(
        id="n5-rd-01", type="reading_short", b=-1.6, target=None, stem=None,
        passage="きょうは あめです。わたしは うちで ほんを よみます。", question="きょう わたしは なにを しますか。",
        options=[{"t": "ほんを よみます。", "ok": True}, {"t": "そとで あそびます。"}, {"t": "かいものに いきます。"}, {"t": "ねます。"}],
    )
    assert load_bank(write(tmp_path, [ok]), WORDS)[0].section == "reading"
    with pytest.raises(ContentError, match="passage"):
        load_bank(write(tmp_path, [{**ok, "passage": None}]), WORDS)


# ------------------------------------------------------------------ the repository's bank

@pytest.fixture(scope="module")
def bank():
    return load_bank(BANK_DIR)


def test_the_bank_holds_at_least_150_items_on_three_levels(bank):
    assert len(bank) >= 150
    levels = Counter(i.level for i in bank)
    assert set(levels) == {"N5", "N4", "N3"}
    assert levels["N5"] >= 50 and levels["N4"] >= 50 and levels["N3"] >= 25


def test_every_level_and_section_has_enough_items_for_the_test(bank):
    per = Counter((i.level, i.section) for i in bank)
    for level in ("N5", "N4"):
        for section in ("vocab", "grammar", "reading"):
            assert per[(level, section)] >= 6, (level, section)
    for section in ("vocab", "grammar", "reading"):
        assert per[("N3", section)] >= 4, section


def test_every_mondai_type_is_there(bank):
    assert {i.type for i in bank} == set(SECTION_OF)


def test_difficulties_follow_the_seed_and_order_the_levels(bank):
    for i in bank:
        assert abs(i.b - seed_b(i.level, i.type)) <= 0.5, i.id
    mean = {lv: sum(i.b for i in bank if i.level == lv) / sum(1 for i in bank if i.level == lv) for lv in ("N5", "N4", "N3")}
    assert mean["N5"] < mean["N4"] < mean["N3"]


def test_kanji_reading_targets_have_kanji_and_options_are_kana(bank):
    for i in bank:
        if i.type == "kanji_reading":
            assert has_kanji(i.target)
            assert not any(has_kanji(o.t) for o in i.options)


def test_the_correct_answer_is_not_always_in_the_same_place(bank):
    places = Counter(i.answer for i in bank)
    assert len(places) == 4
    assert max(places.values()) < 0.4 * len(bank)


def test_listening_scripts_are_valid_and_wait_for_audio():
    scripts = load_listening(LISTENING_DIR)
    assert len(scripts) >= 10
    assert {s.level for s in scripts} == {"N5", "N4"}
    assert len({s.id for s in scripts}) == len(scripts)


def test_content_sync_checks_the_bank_and_counts_it(db, tmp_path):
    from app.content.sync import DEFAULT_CONTENT_DIR, sync

    report = sync(db, DEFAULT_CONTENT_DIR)
    assert report.jlpt_items == len(load_bank(BANK_DIR))
    db.rollback()

    from app.test_content import make_dir

    d = make_dir(tmp_path)
    (d / "jlpt" / "items").mkdir(parents=True)
    (d / "jlpt" / "items" / "x.json").write_text(json.dumps([item(b=3.0)]), encoding="utf-8")
    with pytest.raises(ContentError, match="seed"):
        sync(db, d)

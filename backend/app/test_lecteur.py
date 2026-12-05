"""Le lecteur: words known by ear at the end of a story (a reading card only), and each sentence's translation."""

import pytest
from datetime import timedelta

from app.models import Card, EarWord, Item, Story, StoryRead
from app.services import bilan, session, srs  # noqa: F401  (session first: placement imports it in a cycle)
from app.services.placement import story_word_due
from app.services.story_lines import split_story, translated_sentences
from app.test_more_api import NOW, fixed_now, me  # noqa: F401


def learned(r):
    body = r.json() if hasattr(r, "json") else r
    return {k: v for k, v in body.items() if k != "unlocked"}


def setup_story(db):
    items = [
        Item(slug="ueno", jp="上野公園", reading="うえのこうえん", meaning_fr="parc d'Ueno", meaning_en="Ueno Park",
             pos="nom", freq_rank=1),
        Item(slug="ame", jp="雨", reading="あめ", meaning_fr="pluie", meaning_en="rain", pos="nom", freq_rank=2),
        Item(slug="sushi", jp="すし", reading="すし", meaning_fr="sushi", meaning_en="sushi", pos="nom", freq_rank=3),
        Item(slug="kasa", jp="傘", reading="かさ", meaning_fr="parapluie", meaning_en="umbrella", pos="nom",
             freq_rank=4),
    ]
    db.add_all(items)
    story = Story(
        slug="s1", title_jp="話", title_fr="Histoire", title_en="Story", theme="t", level=1, sort_order=1,
        segments=[{"t": "上野公園", "r": "うえのこうえん", "s": "ueno"}, {"t": "は"}, {"t": "雨", "r": "あめ", "s": "ame"},
                  {"t": "です。"}, {"t": "\n"}, {"t": "「すし", "s": "sushi"}, {"t": "！」"}, {"t": "おいしい。"}],
        translation_fr="Il pleut au parc d'Ueno.\n« Des sushis ! » Délicieux.",
        translation_en="It rains in Ueno Park.\n“Sushi!” Delicious.",
        word_slugs=["ueno", "ame", "sushi"],
    )
    db.add(story)
    db.commit()
    return {i.slug: i for i in items}


def cards_of(db):
    return {(db.get(Item, c.item_id).slug, c.kind): c for c in db.query(Card)}


def test_known_by_ear_adds_only_the_reading_card(client, as_user, db):
    as_user()
    setup_story(db)
    r = client.post("/api/stories/s1/finish",
                    json={"add_words": True, "word_slugs": ["ame"], "kanji_slugs": ["ueno"]})
    assert r.status_code == 200
    assert learned(r) == {"added": 2, "added_kanji": 1}
    cards = cards_of(db)
    assert set(cards) == {("ame", srs.MEANING), ("ueno", srs.READING)}
    # Spread from tomorrow like any story word, in the order chosen.
    assert srs.as_utc(cards[("ueno", srs.READING)].due) == story_word_due(NOW, 1)
    ear = db.query(EarWord).one()
    assert (ear.user_id, ear.item_id, ear.story_id) == (
        me(db).id, cards[("ueno", srs.READING)].item_id, db.query(Story).one().id)
    assert db.query(StoryRead).count() == 1


def test_known_by_ear_twice_or_with_its_reading_card_adds_nothing(client, as_user, db):
    as_user()
    setup_story(db)
    client.post("/api/stories/s1/finish", json={"add_words": True, "word_slugs": [], "kanji_slugs": ["ueno"]})
    again = client.post("/api/stories/s1/finish", json={"add_words": True, "word_slugs": [], "kanji_slugs": ["ueno"]})
    assert learned(again) == {"added": 0, "added_kanji": 0}
    assert db.query(EarWord).count() == 1
    assert db.query(Card).count() == 1


def test_a_word_without_kanji_known_by_ear_becomes_a_new_word(client, as_user, db):
    as_user()
    setup_story(db)
    r = client.post("/api/stories/s1/finish", json={"add_words": True, "word_slugs": [], "kanji_slugs": ["sushi"]})
    assert learned(r) == {"added": 1, "added_kanji": 0}
    assert set(cards_of(db)) == {("sushi", srs.MEANING)}
    assert db.query(EarWord).count() == 0


def test_a_slug_in_both_lists_is_a_new_word(client, as_user, db):
    as_user()
    setup_story(db)
    r = client.post("/api/stories/s1/finish",
                    json={"add_words": True, "word_slugs": ["ueno"], "kanji_slugs": ["ueno", "ghost"]})
    assert learned(r) == {"added": 1, "added_kanji": 0}
    assert set(cards_of(db)) == {("ueno", srs.MEANING)}


def test_kanji_slugs_are_capped(client, as_user, db):
    as_user()
    setup_story(db)
    body = {"add_words": True, "word_slugs": [], "kanji_slugs": [f"x{i}" for i in range(51)]}
    assert client.post("/api/stories/s1/finish", json=body).status_code == 422


def test_without_add_words_nothing_is_added(client, as_user, db):
    as_user()
    setup_story(db)
    r = client.post("/api/stories/s1/finish", json={"add_words": False, "kanji_slugs": ["ueno"]})
    assert learned(r) == {"added": 0, "added_kanji": 0}
    assert db.query(EarWord).count() == 0


def test_a_word_known_by_ear_never_comes_as_a_daily_new_word(client, as_user, db):
    as_user()
    setup_story(db)
    client.post("/api/stories/s1/finish", json={"add_words": True, "word_slugs": [], "kanji_slugs": ["ueno"]})
    new = client.post("/api/session/start").json()["new"]
    slugs = {c["item"]["slug"] for c in new}
    assert "ueno" not in slugs
    assert {"ame", "kasa"} <= slugs


def test_bilan_tags_a_word_known_by_ear_until_its_reading_is_solid(client, as_user, db):
    as_user()
    setup_story(db)
    client.post("/api/stories/s1/finish", json={"add_words": True, "word_slugs": [], "kanji_slugs": ["ueno"]})
    rows = {r["slug"]: r for r in bilan.word_rows(bilan.load(db, me(db), NOW + timedelta(days=2)))}
    assert "sound_not_kanji" in rows["ueno"]["tags"]
    assert {"code": "by_ear"} in rows["ueno"]["reasons"]
    card = db.query(Card).one()
    card.state, card.stability, card.verified = 2, 30.0, True
    db.commit()
    rows = {r["slug"]: r for r in bilan.word_rows(bilan.load(db, me(db), NOW + timedelta(days=2)))}
    assert "sound_not_kanji" not in rows["ueno"]["tags"]


def test_kanji_page_marks_a_word_known_by_ear(client, as_user, db):
    as_user()
    setup_story(db)
    client.post("/api/stories/s1/finish", json={"add_words": True, "word_slugs": ["kasa"], "kanji_slugs": ["ueno"]})
    words = {w["slug"]: w["status"] for w in client.get("/api/kanji/上").json()["words"]}
    assert words["ueno"] == "ear"
    kasa = {w["slug"]: w["status"] for w in client.get("/api/kanji/傘").json()["words"]}
    assert kasa["kasa"] == "learning"


# ---------------------------------------------------------------- sentences


def test_story_carries_each_sentence_with_its_translation(client, as_user, db):
    as_user()
    setup_story(db)
    fr = client.get("/api/stories/s1").json()["sentences"]
    assert fr == [
        {"start": 0, "end": 3, "tr": "Il pleut au parc d'Ueno.", "whole": False},
        {"start": 5, "end": 6, "tr": "« Des sushis ! »", "whole": False},
        {"start": 7, "end": 7, "tr": "Délicieux.", "whole": False},
    ]
    en = client.get("/api/stories/s1", headers={"Accept-Language": "en"}).json()["sentences"]
    assert [s["tr"] for s in en] == ["It rains in Ueno Park.", "“Sushi!”", "Delicious."]


def test_unmatched_lines_give_no_translation_and_unmatched_sentences_the_whole_line():
    segments = [{"t": "雨です。晴れです。"}, {"t": "\n"}, {"t": "風。"}]
    assert [s["tr"] for s in translated_sentences(segments, "Une seule ligne.")] == [None, None, None]
    whole = translated_sentences(segments, "Il pleut, puis il fait beau.\nDu vent.")
    assert [s["tr"] for s in whole] == ["Il pleut, puis il fait beau.", "Il pleut, puis il fait beau.", "Du vent."]
    assert [s["whole"] for s in whole] == [True, True, False]


def test_translation_sentences_keep_closing_quotes_and_titles():
    from app.services.story_lines import split_translation

    assert split_translation("« Qu'il fait froid. J'ai faim. »") == ["« Qu'il fait froid.", "J'ai faim. »"]
    assert split_translation("M. Gen ne dit rien. Mais il a souri.") == ["M. Gen ne dit rien.", "Mais il a souri."]
    assert split_translation("He said, “Go!” Then he left.") == ["He said, “Go!”", "Then he left."]


def test_sentences_are_cut_as_the_audio_files():
    import json
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    if not (root / "tools" / "voice" / "akane_voice.py").exists():
        pytest.skip("tools/voice absent (the CI backend job only gets backend/); make check runs it")
    sys.path.insert(0, str(root / "tools" / "voice"))
    try:
        import akane_voice
    finally:
        sys.path.pop(0)
    for path in sorted((root / "backend" / "content" / "stories").glob("*.json")):
        segments = json.loads(path.read_text(encoding="utf-8"))["segments"]
        ours = [(s["seg_start"], s["seg_end"]) for s in split_story(segments)]
        theirs = [(s["seg_start"], s["seg_end"]) for s in akane_voice.split_story(segments)]
        assert ours == theirs, path.name

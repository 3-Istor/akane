import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from app.content.schema import ContentError, load_stories, load_words
from app.content.sync import sync
from app.models import Card, Item, Story, User
from app.services.srs import new_card

REPO_CONTENT = Path(__file__).resolve().parents[1] / "content"


def word(slug="a-b", **kw):
    d = {"slug": slug, "jp": "水", "reading": "みず", "meaning_fr": "eau", "pos": "nom",
         "freq_rank": 1, "tags": []}
    d.update(kw)
    return d


def story(slug="s-one", **kw):
    d = {"slug": slug, "title_jp": "朝", "title_fr": "Matin", "theme": "vie", "level": 1,
         "sort_order": 1, "segments": [{"t": "水", "r": "みず"}, {"t": "です"}],
         "translation_fr": "De l'eau.", "word_slugs": ["a-b"]}
    d.update(kw)
    return d


def make_dir(tmp_path, words=None, stories=None):
    (tmp_path / "words").mkdir(exist_ok=True)
    (tmp_path / "stories").mkdir(exist_ok=True)
    (tmp_path / "words" / "w.json").write_text(
        json.dumps(words if words is not None else [word()], ensure_ascii=False), encoding="utf-8")
    if stories is not None:
        for i, s in enumerate(stories):
            (tmp_path / "stories" / f"s{i}.json").write_text(
                json.dumps(s, ensure_ascii=False), encoding="utf-8")
    return tmp_path


def test_sync_adds_then_is_idempotent(db, tmp_path):
    d = make_dir(tmp_path, stories=[story()])
    r1 = sync(db, d)
    db.commit()
    assert (r1.words_added, r1.words_updated, r1.stories_added, r1.stories_updated) == (1, 0, 1, 0)
    r2 = sync(db, d)
    db.commit()
    assert (r2.words_added, r2.words_updated, r2.stories_added, r2.stories_updated) == (0, 0, 0, 0)
    assert db.query(Item).count() == 1
    assert db.query(Story).count() == 1


def test_sync_updates_changed_meaning_keeps_cards(db, tmp_path):
    d = make_dir(tmp_path)
    sync(db, d)
    db.commit()
    item = db.query(Item).one()
    user = User(sub="u", display_name="U")
    db.add(user)
    db.flush()
    db.add(new_card(user.id, item.id, datetime.now(timezone.utc)))
    db.commit()
    item_id = item.id
    make_dir(tmp_path, words=[word(meaning_fr="liquide")])
    r = sync(db, tmp_path)
    db.commit()
    assert r.words_updated == 1
    item = db.query(Item).one()
    assert item.id == item_id and item.meaning_fr == "liquide"
    assert db.query(Card).filter_by(item_id=item_id).count() == 1


def test_reading_with_kanji_is_rejected(tmp_path):
    make_dir(tmp_path, words=[word(reading="水")])
    with pytest.raises(ContentError) as e:
        load_words(tmp_path / "words")
    assert "a-b" in str(e.value) and "w.json" in str(e.value)


def test_story_segment_with_kanji_needs_reading(tmp_path):
    make_dir(tmp_path, stories=[story(segments=[{"t": "水"}])])
    with pytest.raises(ContentError) as e:
        load_stories(tmp_path / "stories", {"a-b"})
    assert "s-one" in str(e.value)


def test_segment_s_valid_is_synced(db, tmp_path):
    make_dir(tmp_path, stories=[story(segments=[{"t": "水", "r": "みず", "s": "a-b"}, {"t": "です"}])])
    assert load_stories(tmp_path / "stories", {"a-b"})[0].segments[0].s == "a-b"
    sync(db, tmp_path)
    db.commit()
    assert db.query(Story).one().segments[0]["s"] == "a-b"


def test_segment_s_unknown_is_rejected(tmp_path):
    make_dir(tmp_path, stories=[story(segments=[{"t": "水", "r": "みず", "s": "ghost"}])])
    with pytest.raises(ContentError) as e:
        load_stories(tmp_path / "stories", {"a-b"})
    assert "ghost" in str(e.value) and "s-one" in str(e.value)


def test_segment_s_bad_format_is_rejected(tmp_path):
    make_dir(tmp_path, stories=[story(segments=[{"t": "水", "r": "みず", "s": "Bad Slug"}])])
    with pytest.raises(ContentError):
        load_stories(tmp_path / "stories", {"a-b"})


def test_unknown_word_slug_in_story_is_rejected(tmp_path):
    make_dir(tmp_path, stories=[story(word_slugs=["nope"])])
    with pytest.raises(ContentError) as e:
        load_stories(tmp_path / "stories", {"a-b"})
    assert "nope" in str(e.value)


def test_em_dash_is_rejected(tmp_path):
    make_dir(tmp_path, words=[word(meaning_fr="eau — boisson")])
    with pytest.raises(ContentError):
        load_words(tmp_path / "words")


def test_repository_content_is_valid():
    words = load_words(REPO_CONTENT / "words")
    stories = load_stories(REPO_CONTENT / "stories", {w.slug for w in words})
    assert words and stories


def test_repository_word_slugs_are_carried_by_segments():
    words = load_words(REPO_CONTENT / "words")
    stories = load_stories(REPO_CONTENT / "stories", {w.slug for w in words})
    problems = []
    for st in stories:
        carried = {seg.s for seg in st.segments if seg.s}
        missing = [slug for slug in st.word_slugs if slug not in carried]
        if missing:
            problems.append(f"{st.slug}: {missing}")
    assert not problems, "word_slugs without a segment carrying them: " + "; ".join(problems)


# English (docs/superpowers/specs/2026-12-02-english.md)


def test_english_fields_are_accepted_and_synced(db, tmp_path):
    make_dir(
        tmp_path,
        words=[word(meaning_en="water", example_jp="水です。", example_fr="C'est de l'eau.", example_en="It's water.")],
        stories=[story(title_en="Morning", translation_en="Some water.",
                       segments=[{"t": "水", "r": "みず", "g": "eau", "ge": "water", "s": "a-b"}, {"t": "です"}])],
    )
    sync(db, tmp_path)
    db.commit()
    item, st = db.query(Item).one(), db.query(Story).one()
    assert (item.meaning_en, item.example_en) == ("water", "It's water.")
    assert (st.title_en, st.translation_en) == ("Morning", "Some water.")
    assert st.segments[0]["ge"] == "water"
    assert "ge" not in st.segments[1]


def test_english_fields_are_optional_and_emptied_when_removed(db, tmp_path):
    make_dir(tmp_path, words=[word(meaning_en="water")], stories=[story(title_en="Morning")])
    sync(db, tmp_path)
    db.commit()
    make_dir(tmp_path, words=[word()], stories=[story()])
    r = sync(db, tmp_path)
    db.commit()
    assert (r.words_updated, r.stories_updated) == (1, 1)
    assert db.query(Item).one().meaning_en is None
    assert db.query(Story).one().title_en is None


def test_english_example_needs_a_japanese_one(tmp_path):
    make_dir(tmp_path, words=[word(example_en="It's water.")])
    with pytest.raises(ContentError):
        load_words(tmp_path / "words")


def test_english_gloss_needs_a_french_one(tmp_path):
    make_dir(tmp_path, stories=[story(segments=[{"t": "水", "r": "みず", "ge": "water"}])])
    with pytest.raises(ContentError):
        load_stories(tmp_path / "stories", {"a-b"})


def test_english_em_dash_is_rejected(tmp_path):
    make_dir(tmp_path, words=[word(meaning_en="water — drink")])
    with pytest.raises(ContentError):
        load_words(tmp_path / "words")


# The English content is being written in parallel: flip to a plain test (drop
# the mark) once every file carries it. The server falls back to French until then.
@pytest.mark.xfail(strict=False, reason="English content not filled in yet")
def test_repository_content_is_all_in_english():
    words = load_words(REPO_CONTENT / "words")
    stories = load_stories(REPO_CONTENT / "stories", {w.slug for w in words})
    missing = []
    for w in words:
        if not w.meaning_en:
            missing.append(f"{w.slug}: meaning_en")
        if w.example_jp is not None and not w.example_en:
            missing.append(f"{w.slug}: example_en")
    for st in stories:
        if not st.title_en:
            missing.append(f"{st.slug}: title_en")
        if not st.translation_en:
            missing.append(f"{st.slug}: translation_en")
        for n, seg in enumerate(st.segments):
            if seg.g is not None and not seg.ge:
                missing.append(f"{st.slug}: segment {n} ge")
    assert not missing, f"{len(missing)} English fields missing, first: " + "; ".join(missing[:10])

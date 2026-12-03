"""Écrire pour de vrai: sentences of read stories, words to dictate, misses per character
(docs/superpowers/specs/2026-12-03-ecrire-design.md)."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.models import Card, Item, Story, StoryRead, User, WritingCard, WritingChar
from app.services import srs
from app.services import writing as service

NOW = datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc)
CLOCK = {"now": NOW}


@pytest.fixture(autouse=True)
def fixed_now():
    from app.main import app
    from app.services.clock import get_now

    CLOCK["now"] = NOW
    app.dependency_overrides[get_now] = lambda: CLOCK["now"]
    yield

SEGMENTS = [
    {"t": "金曜日", "r": "きんようび", "g": "vendredi"}, {"t": "の"}, {"t": "夜", "r": "よる", "g": "soir"},
    {"t": "です"}, {"t": "。"}, {"t": "外", "r": "そと"}, {"t": "は"}, {"t": "雨", "r": "あめ"}, {"t": "です"},
    {"t": "。"}, {"t": "\n"},
    {"t": "「"}, {"t": "寒い", "r": "さむい"}, {"t": "。"}, {"t": "」"}, {"t": "\n"},
    {"t": "ケン"}, {"t": "は"}, {"t": "大学", "r": "だいがく"}, {"t": "から"}, {"t": "とても"}, {"t": "ゆっくり"},
    {"t": "帰ります", "r": "かえります"}, {"t": "。"},
]
TRANSLATION_FR = "C'est vendredi soir. Dehors, il pleut.\n« Qu'il fait froid. »\nKen rentre très lentement de l'université."
TRANSLATION_EN = "It is Friday evening. Outside, it is raining.\n“It's cold.”\nKen goes home very slowly from university."
WORDS = [
    ("yoru", "夜", "よる", "soir", "evening", 10),
    ("ame", "雨", "あめ", "pluie", "rain", 11),
    ("kinyoubi", "金曜日", "きんようび", "vendredi", "Friday", 12),
    ("soto", "外", "そと", "dehors", "outside", 13),
    ("mainichi", "毎日", "まいにち", "chaque jour", "every day", 14),
    ("neko", "ねこ", "ねこ", "chat", "cat", 15),
    ("ashita", "明日", "あした", "demain", "tomorrow", 16),
]


@pytest.fixture
def setup(client, as_user, db):
    as_user()
    client.get("/api/me")
    items = {}
    for slug, jp, reading, fr, en, rank in WORDS:
        items[slug] = Item(slug=slug, jp=jp, reading=reading, meaning_fr=fr, meaning_en=en, pos="nom", freq_rank=rank)
    db.add_all(items.values())
    story = Story(slug="pluie", title_jp="雨", title_fr="La pluie", title_en="Rain", theme="t", level=1,
                  segments=SEGMENTS, translation_fr=TRANSLATION_FR, translation_en=TRANSLATION_EN,
                  word_slugs=[], sort_order=1)
    other = Story(slug="autre", title_jp="他", title_fr="Autre", theme="t", level=1,
                  segments=[{"t": "ねこ"}, {"t": "です"}, {"t": "。"}], translation_fr="C'est un chat.",
                  word_slugs=[], sort_order=2)
    db.add_all([story, other])
    db.commit()
    return {"items": items, "story": story, "other": other, "user": db.scalar(select(User).where(User.sub == "u1"))}


def add_card(db, user, item, days_ago=1):
    c = srs.new_card(user.id, item.id, NOW - timedelta(days=days_ago))
    db.add(c)
    db.commit()
    return c


def read_story(db, user, story):
    db.add(StoryRead(user_id=user.id, story_id=story.id))
    db.commit()


# ---------------------------------------------------------------- sentences

def test_split_sentences_pairs_lines_with_the_translation():
    out = service.split_sentences(SEGMENTS, TRANSLATION_FR)
    texts = [s["text"] for s in out]
    assert texts == ["金曜日の夜です。", "外は雨です。", "寒い。", "ケンは大学からとてもゆっくり帰ります。"]
    assert [s["fr"] for s in out] == ["C'est vendredi soir.", "Dehors, il pleut.", "Qu'il fait froid.",
                                      "Ken rentre très lentement de l'université."]
    # The quotes are dropped from the sentence to write.
    assert [t["t"] for t in out[2]["tokens"]] == ["寒い", "。"]


def test_a_line_whose_sentence_counts_differ_has_no_translation():
    out = service.split_sentences(SEGMENTS[:11], "C'est vendredi soir, dehors il pleut.")
    assert [s["fr"] for s in out] == [None, None]


def test_sentences_come_only_from_read_stories_and_stay_short(client, setup, db):
    r = client.get("/api/writing/sentences")
    assert r.status_code == 200
    assert r.json() == {"sentences": []}
    read_story(db, setup["user"], setup["story"])
    body = client.get("/api/writing/sentences", headers={"Accept-Language": "fr"}).json()
    texts = [s["text"] for s in body["sentences"]]
    # 18 characters to write in the last one: too long.
    assert texts == ["金曜日の夜です。", "外は雨です。", "寒い。"]
    first = body["sentences"][0]
    assert first["story_slug"] == "pluie" and first["story_title"] == "La pluie"
    assert first["fr"] == "C'est vendredi soir."
    assert first["id"] == "pluie:0"


def test_sentences_speak_english(client, setup, db):
    read_story(db, setup["user"], setup["story"])
    body = client.get("/api/writing/sentences", headers={"Accept-Language": "en"}).json()
    assert body["sentences"][0]["fr"] == "It is Friday evening."
    assert body["sentences"][0]["story_title"] == "Rain"


def test_tokens_accept_kana_only_for_kanji_not_met_yet(client, setup, db):
    add_card(db, setup["user"], setup["items"]["yoru"])
    read_story(db, setup["user"], setup["story"])
    first = client.get("/api/writing/sentences?story=pluie").json()["sentences"][0]
    tokens = {t["t"]: t for t in first["tokens"]}
    assert tokens["金曜日"] == {"t": "金曜日", "r": "きんようび", "accept_kana": True}
    assert tokens["夜"]["accept_kana"] is False
    assert tokens["の"] == {"t": "の", "r": None, "accept_kana": False}


def test_sentences_of_one_story_need_it_read(client, setup, db):
    assert client.get("/api/writing/sentences?story=nope").status_code == 404
    assert client.get("/api/writing/sentences?story=pluie").status_code == 409
    read_story(db, setup["user"], setup["story"])
    read_story(db, setup["user"], setup["other"])
    body = client.get("/api/writing/sentences?story=autre").json()
    assert [s["text"] for s in body["sentences"]] == ["ねこです。"]


# ---------------------------------------------------------------- words

def test_words_to_dictate_are_the_learners_words(client, setup, db):
    assert client.get("/api/writing/words").json() == {"words": []}
    for slug in ("yoru", "ame", "neko"):
        add_card(db, setup["user"], setup["items"][slug])
    words = client.get("/api/writing/words").json()["words"]
    assert {w["slug"] for w in words} == {"yoru", "ame", "neko"}
    yoru = next(w for w in words if w["slug"] == "yoru")
    intervals = yoru.pop("intervals")
    assert yoru == {"slug": "yoru", "jp": "夜", "reading": "よる", "meaning": "soir", "accept_kana": False,
                    "key": "w:yoru", "stage": "new"}
    assert set(intervals) == {"1", "2", "3", "4"}
    assert intervals["1"] <= intervals["3"] <= intervals["4"]


def test_words_with_given_kanji_put_the_learners_words_first(client, setup, db):
    add_card(db, setup["user"], setup["items"]["mainichi"])
    words = client.get("/api/writing/words?kanji=日").json()["words"]
    assert [w["slug"] for w in words] == ["mainichi", "kinyoubi", "ashita"]
    assert words[1]["accept_kana"] is True  # 金 and 曜 not met yet
    assert client.get("/api/writing/words?kanji=abc").status_code == 422


# ---------------------------------------------------------------- attempts and misses

def post(client, chars, exercise="dictation"):
    return client.post("/api/writing/attempts", json={"exercise": exercise, "chars": chars})


def test_attempts_count_misses_per_character(client, setup, db):
    for _ in range(2):
        r = post(client, [{"char": "夜", "ok": False}, {"char": "の", "ok": True}, {"char": "雨", "ok": False}])
        assert r.status_code == 200, r.text
    post(client, [{"char": "雨", "ok": True}])
    rows = {w.char: w for w in db.scalars(select(WritingChar))}
    assert (rows["夜"].attempts, rows["夜"].misses, rows["夜"].streak) == (2, 2, 0)
    assert (rows["雨"].attempts, rows["雨"].misses, rows["雨"].streak) == (3, 2, 1)
    assert (rows["の"].misses, rows["の"].streak) == (0, 2)
    misses = client.get("/api/writing/misses", headers={"Accept-Language": "fr"}).json()
    assert [k["char"] for k in misses["kanji"]] == ["夜", "雨"]
    assert misses["kanji"][0]["misses"] == 2 and misses["kanji"][0]["attempts"] == 2
    assert misses["kana"] == []


def test_a_kanji_leaves_the_list_after_three_right_in_a_row(client, setup, db):
    post(client, [{"char": "夜", "ok": False}])
    post(client, [{"char": "夜", "ok": False}])
    for _ in range(2):
        post(client, [{"char": "夜", "ok": True}])
    assert [k["char"] for k in client.get("/api/writing/misses").json()["kanji"]] == ["夜"]
    post(client, [{"char": "夜", "ok": True}])
    assert client.get("/api/writing/misses").json()["kanji"] == []


def test_kana_misses_are_listed_apart(client, setup, db):
    for _ in range(2):
        post(client, [{"char": "ぬ", "ok": False}])
    assert [k["char"] for k in client.get("/api/writing/misses").json()["kana"]] == ["ぬ"]


@pytest.mark.parametrize("body", [
    {"exercise": "dictation", "chars": []},
    {"exercise": "dictation", "chars": [{"char": "a", "ok": True}]},
    {"exercise": "dictation", "chars": [{"char": "夜夜", "ok": True}]},
    {"exercise": "dictation", "chars": [{"char": "。", "ok": True}]},
    {"exercise": "poem", "chars": [{"char": "夜", "ok": True}]},
    {"exercise": "copy", "chars": [{"char": "夜", "ok": True}] * 41},
])
def test_bad_attempts_are_refused_and_nothing_is_written(client, setup, db, body):
    assert client.post("/api/writing/attempts", json=body).status_code == 422
    assert db.scalars(select(WritingChar)).all() == []


def test_misses_are_private(client, as_user, setup, db):
    for _ in range(2):
        post(client, [{"char": "夜", "ok": False}])
    as_user(sub="u2", name="Yuki")
    client.get("/api/me")
    assert client.get("/api/writing/misses").json() == {"kanji": [], "kana": []}
    # The village card of the first learner says nothing about writing.
    first = setup["user"]
    card = client.get(f"/api/village/{first.id}")
    assert card.status_code == 200
    assert "夜" not in card.text and "writing" not in card.text


def test_everything_is_off_with_the_switch(client, setup, db):
    r = client.patch("/api/me/settings", json={"flags": {"writing": False}})
    assert r.status_code == 200, r.text
    for path in ("/api/writing/sentences", "/api/writing/words", "/api/writing/misses"):
        assert client.get(path).status_code == 403, path
    assert post(client, [{"char": "夜", "ok": False}]).status_code == 403
    assert db.scalars(select(WritingChar)).all() == []


def test_the_switch_and_its_events(client, setup, db):
    assert client.get("/api/me").json()["flags"]["writing"] is True
    r = client.post("/api/events", json={"events": [
        {"name": "writing_open", "feature": "writing", "props": {"exercise": "dictation"}},
        {"name": "writing_done", "feature": "writing", "props": {"exercise": "copy", "boxes": 6, "ok": 5, "via": "pen"}},
    ]})
    assert r.status_code in (200, 202, 204), r.text


# ---------------------------------------------------------------- écrire, pas à pas: handwriting cards

def rate(client, key, rating, shadow=False):
    return client.post("/api/writing/reviews", json={"key": key, "rating": rating, "shadow": shadow})


def test_a_new_word_learns_then_goes_into_review_and_away(client, setup, db):
    add_card(db, setup["user"], setup["items"]["yoru"])
    word = client.get("/api/writing/words").json()["words"][0]
    assert (word["key"], word["stage"]) == ("w:yoru", "new")
    r = rate(client, "w:yoru", 3)
    assert r.status_code == 200, r.text
    assert r.json()["stage"] == "learning" and r.json()["rating"] == 3
    card = db.scalar(select(WritingCard).where(WritingCard.key == "w:yoru"))
    assert card.reviews == 1 and card.shadows == 0
    # Not due yet: it does not come back in the dictation, and nothing new is left.
    assert client.get("/api/writing/words").json()["words"] == []
    CLOCK["now"] = NOW + timedelta(hours=1)
    word = client.get("/api/writing/words").json()["words"][0]
    assert (word["key"], word["stage"]) == ("w:yoru", "learning")
    assert rate(client, "w:yoru", 4).json()["stage"] == "review"
    CLOCK["now"] = NOW + timedelta(hours=2)
    assert client.get("/api/writing/words").json()["words"] == []
    # Free practice on a kanji brings it anyway, with its stage.
    words = client.get("/api/writing/words?kanji=夜").json()["words"]
    assert [(w["slug"], w["stage"]) for w in words] == [("yoru", "review")]


def test_due_words_come_first_then_at_most_three_new(client, setup, db):
    for slug in ("yoru", "ame", "kinyoubi", "soto", "mainichi", "neko"):
        add_card(db, setup["user"], setup["items"][slug])
    assert len(client.get("/api/writing/words").json()["words"]) == 3
    rate(client, "w:soto", 1)
    CLOCK["now"] = NOW + timedelta(hours=1)
    words = client.get("/api/writing/words").json()["words"]
    assert words[0]["slug"] == "soto" and words[0]["stage"] == "learning"
    assert [w["stage"] for w in words[1:]] == ["new", "new", "new"]


def test_the_shadow_caps_the_rating(client, setup, db):
    add_card(db, setup["user"], setup["items"]["yoru"])
    # New or learning: at most Hard.
    r = rate(client, "w:yoru", 4, shadow=True).json()
    assert r["rating"] == 2 and r["stage"] == "learning"
    for _ in range(3):
        CLOCK["now"] += timedelta(days=1)
        rate(client, "w:yoru", 3)
    assert rate(client, "w:yoru", 3).json()["stage"] == "review"
    # In review: Again only, and it comes back soon.
    CLOCK["now"] += timedelta(days=30)
    r = rate(client, "w:yoru", 3, shadow=True).json()
    assert r["rating"] == 1 and r["stage"] == "learning"
    due = datetime.fromisoformat(r["due"].replace("Z", "+00:00"))
    assert due - CLOCK["now"] < timedelta(days=1)
    card = db.scalar(select(WritingCard).where(WritingCard.key == "w:yoru"))
    assert card.shadows == 2


def test_sentence_cards_need_the_story_read(client, setup, db):
    assert rate(client, "s:pluie:0", 3).status_code == 409
    assert rate(client, "s:nope:0", 3).status_code == 404
    read_story(db, setup["user"], setup["story"])
    assert rate(client, "s:pluie:99", 3).status_code == 404
    assert rate(client, "s:pluie:1", 3).status_code == 200
    sentences = client.get("/api/writing/sentences").json()["sentences"]
    stages = {s["key"]: s["stage"] for s in sentences}
    assert stages == {"s:pluie:0": "new", "s:pluie:1": "learning", "s:pluie:2": "new"}
    # Not due: after the new ones.
    assert sentences[-1]["key"] == "s:pluie:1"
    CLOCK["now"] = NOW + timedelta(hours=2)
    assert client.get("/api/writing/sentences").json()["sentences"][0]["key"] == "s:pluie:1"


@pytest.mark.parametrize("body", [
    {"key": "w:yoru", "rating": 0},
    {"key": "w:yoru", "rating": 5},
    {"key": "x:yoru", "rating": 3},
    {"key": "s:pluie", "rating": 3},
    {"key": "w:", "rating": 3},
])
def test_bad_reviews_are_refused(client, setup, db, body):
    assert client.post("/api/writing/reviews", json=body).status_code == 422
    assert db.scalars(select(WritingCard)).all() == []


def test_unknown_word_and_the_switch(client, setup, db):
    assert rate(client, "w:nope", 3).status_code == 404
    client.patch("/api/me/settings", json={"flags": {"writing": False}})
    assert rate(client, "w:yoru", 3).status_code == 403
    assert db.scalars(select(WritingCard)).all() == []


def test_handwriting_cards_are_private_and_leave_reading_cards_alone(client, as_user, setup, db):
    card = add_card(db, setup["user"], setup["items"]["yoru"])
    before = (card.state, card.due, card.stability)
    rate(client, "w:yoru", 4)
    db.refresh(card)
    assert (card.state, card.due, card.stability) == before
    as_user(sub="u2", name="Yuki")
    client.get("/api/me")
    add_card(db, db.scalar(select(User).where(User.sub == "u2")), setup["items"]["yoru"])
    assert client.get("/api/writing/words").json()["words"][0]["stage"] == "new"

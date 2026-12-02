"""Lire mieux: furigana that fade, the pre-test and quiz around a story, the mystery of the day
(docs/superpowers/specs/2026-12-02-lire-mieux-design.md)."""
import copy
from datetime import timedelta

import pytest
from sqlalchemy import select

from app.content.schema import ContentError, load_stories
from app.content.sync import sync
from app.models import Card, Event, Item, Story, StoryAnswer
from app.services import srs
from app.test_content import REPO_CONTENT, make_dir, story, word
from app.test_more_api import NOW, fixed_now, make_items, me  # noqa: F401

QUIZ = [
    {"kind": "story", "q_fr": "Qui ?", "q_en": "Who?", "choices_fr": ["Ken", "Yuki", "Gen"],
     "choices_en": ["Ken", "Yuki", "Gen"], "answer": 0, "seg": 0},
    {"kind": "story", "q_fr": "Où ?", "q_en": "Where?", "choices_fr": ["Ici", "Là", "Loin"],
     "choices_en": ["Here", "There", "Far"], "answer": 2, "seg": 2},
    {"kind": "word", "q_fr": "語3 veut dire ?", "q_en": "語3 means?", "choices_fr": ["m1", "m3", "m9"],
     "choices_en": ["e1", "e3", "e9"], "answer": 1, "seg": 4},
]
MYSTERY = {"q_fr": "Que cache-t-il ?", "q_en": "What is he hiding?", "a_fr": "Un renard.",
           "a_en": "A fox.", "seg": 2}
SEGMENTS = [
    {"t": "語1", "r": "ごいち", "g": "m1", "s": "w1"}, {"t": "。"},
    {"t": "語2", "r": "ごに", "g": "m2", "s": "w2"}, {"t": "。"},
    {"t": "語3", "r": "ごさん", "g": "m3", "s": "w3"}, {"t": "。"},
]


def make_story(db, **kw):
    data = dict(slug="s1", title_jp="話", title_fr="Histoire", theme="t", level=1, segments=SEGMENTS,
                translation_fr="tr", word_slugs=["w1", "w2", "w3"], sort_order=1,
                quiz=copy.deepcopy(QUIZ), mystery=dict(MYSTERY))
    data.update(kw)
    s = Story(**data)
    db.add(s)
    db.commit()
    return s


def card(db, user, slug, kind, state=2, stability=30.0, verified=True):
    item = db.scalar(select(Item).where(Item.slug == slug))
    c = srs.new_card(user.id, item.id, NOW, kind=kind)
    c.state, c.stability, c.verified = state, stability, verified
    db.add(c)
    db.commit()
    return c


def flags_off(client, *names):
    r = client.patch("/api/me/settings", json={"flags": {n: False for n in names}})
    assert r.status_code == 200, r.text


# ------------------------------------------------------------------ flags


def test_me_lists_the_three_new_flags_on_by_default(client, as_user):
    as_user()
    client.get("/api/me")  # creates the user
    flags = client.get("/api/me").json()["flags"]
    assert flags == {"golden": True, "hint": True, "jlpt": True, "furigana_fade": True, "story_quiz": True, "mystery": True,
                     "ear_dojo": True, "kanji": True}


def test_new_flags_can_be_switched_off(client, as_user):
    as_user()
    client.get("/api/me")  # creates the user
    flags_off(client, "furigana_fade", "story_quiz", "mystery")
    flags = client.get("/api/me").json()["flags"]
    assert flags["furigana_fade"] is False and flags["story_quiz"] is False and flags["mystery"] is False
    assert flags["golden"] is True


def test_new_event_names_are_accepted(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    names = ["furigana_peek", "mystery_seen", "mystery_found"]
    r = client.post("/api/events", json={"events": [{"name": n} for n in names]})
    assert r.status_code == 204
    assert sorted(e.name for e in db.scalars(select(Event))) == sorted(names)


# ------------------------------------------------------------------ content schema


def _words():
    return [word(slug="a-b"), word(slug="c-d", freq_rank=2)]


def _story(**kw):
    segs = [{"t": "水", "r": "みず", "s": "a-b"}, {"t": "。"}, {"t": "火", "r": "ひ", "s": "c-d"}, {"t": "。"}]
    quiz = copy.deepcopy(QUIZ)
    for q in quiz:
        q["seg"] = 0
    return story(segments=segs, word_slugs=["a-b", "c-d"], quiz=quiz,
                 mystery={**MYSTERY, "seg": 2}, **kw)


def test_quiz_and_mystery_are_validated_and_synced(db, tmp_path):
    d = make_dir(tmp_path, words=_words(), stories=[_story()])
    sync(db, d)
    s = db.scalar(select(Story))
    assert len(s.quiz) == 3 and s.quiz[2]["kind"] == "word"
    assert s.mystery["a_en"] == "A fox."


def test_quiz_and_mystery_are_optional(tmp_path):
    raw = _story()
    del raw["quiz"], raw["mystery"]
    d = make_dir(tmp_path, words=_words(), stories=[raw])
    assert load_stories(d / "stories", {"a-b", "c-d"})[0].quiz is None


@pytest.mark.parametrize(
    "change, message",
    [
        (lambda s: s["quiz"].pop(), "three questions"),
        (lambda s: s["quiz"][0].update(kind="word"), "one word question"),
        (lambda s: s["quiz"][0].update(answer=3), "answer"),
        (lambda s: s["quiz"][0].update(choices_fr=["a", "b"]), "three choices"),
        (lambda s: s["quiz"][0].update(choices_en=["a", "a", "b"]), "distinct"),
        (lambda s: s["quiz"][0].update(seg=99), "seg"),
        (lambda s: s["mystery"].update(seg=99), "seg"),
        (lambda s: s["mystery"].update(seg=1), "first sentence"),
        (lambda s: s["quiz"][1].update(q_fr="Où — ici ?"), "em dash"),
        (lambda s: s["mystery"].update(a_en=""), "a_en"),
    ],
)
def test_bad_quiz_or_mystery_is_rejected(tmp_path, change, message):
    raw = _story()
    change(raw)
    d = make_dir(tmp_path, words=_words(), stories=[raw])
    with pytest.raises(ContentError) as e:
        load_stories(d / "stories", {"a-b", "c-d"})
    assert message in str(e.value)


def test_every_repository_story_has_a_quiz_and_a_mystery():
    stories = load_stories(REPO_CONTENT / "stories")
    assert len(stories) >= 24
    missing = [s.slug for s in stories if s.quiz is None or s.mystery is None]
    assert not missing, f"stories without quiz or mystery: {missing}"
    for s in stories:
        word_q = next(q for q in s.quiz if q.kind == "word")
        jp = s.segments[word_q.seg].t
        assert jp in word_q.q_fr and jp in word_q.q_en, f"{s.slug}: the word question names its word"


# ------------------------------------------------------------------ furigana fade


def test_fade_follows_the_reading_card_only(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    make_items(db, 12)
    make_story(db)
    u = me(db)
    card(db, u, "w1", srs.READING, stability=30.0)  # solid: gone
    card(db, u, "w2", srs.READING, stability=10.0, verified=False)  # review, 10 days: pale
    card(db, u, "w3", srs.MEANING, stability=60.0)  # meaning only: furigana stay
    assert client.get("/api/stories/s1").json()["fade"] == {"w1": "gone", "w2": "pale"}


def test_fade_ignores_young_or_learning_reading_cards(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    make_items(db, 12)
    make_story(db)
    u = me(db)
    card(db, u, "w1", srs.READING, stability=6.9)
    card(db, u, "w2", srs.READING, state=1, stability=40.0, verified=False)
    assert client.get("/api/stories/s1").json()["fade"] == {}


def test_fade_is_empty_when_switched_off(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    make_items(db, 12)
    make_story(db)
    card(db, me(db), "w1", srs.READING, stability=30.0)
    flags_off(client, "furigana_fade")
    assert client.get("/api/stories/s1").json()["fade"] == {}


# ------------------------------------------------------------------ pre-test


def test_pretest_asks_two_unmet_words_with_three_distinct_choices(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    make_items(db, 12)
    make_story(db)
    card(db, me(db), "w1", srs.MEANING, state=1, stability=None, verified=False)  # met: skipped
    body = client.get("/api/stories/s1").json()
    pre = body["pretest"]
    assert [q["word"] for q in pre] == ["w2", "w3"]
    for q in pre:
        assert len(q["choices"]) == 3 and len(set(q["choices"])) == 3
        assert q["choices"][q["answer"]] == db.scalar(select(Item).where(Item.slug == q["word"])).meaning_fr
        # Distractors never come from the story itself.
        assert not {"m1", "m2", "m3"} & (set(q["choices"]) - {q["choices"][q["answer"]]})
        assert q["jp"] and q["reading"]
    assert client.get("/api/stories/s1").json()["pretest"] == pre  # stable


def test_pretest_speaks_english(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    items = make_items(db, 12)
    for i in items:
        i.meaning_en = f"e{i.freq_rank}"
    db.commit()
    make_story(db)
    pre = client.get("/api/stories/s1", headers={"Accept-Language": "en"}).json()["pretest"]
    assert pre[0]["choices"][pre[0]["answer"]] == "e1"
    assert all(c.startswith("e") for c in pre[0]["choices"])


def test_pretest_is_empty_when_every_word_is_met_or_switched_off(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    make_items(db, 12)
    make_story(db)
    flags_off(client, "story_quiz")
    body = client.get("/api/stories/s1").json()
    assert body["pretest"] == [] and body["quiz"] is None
    client.patch("/api/me/settings", json={"flags": {"story_quiz": True}})
    for slug in ("w1", "w2", "w3"):
        card(db, me(db), slug, srs.MEANING)
    assert client.get("/api/stories/s1").json()["pretest"] == []


# ------------------------------------------------------------------ quiz and mystery


def test_quiz_and_mystery_come_in_the_language_of_the_request(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    make_items(db, 12)
    make_story(db)
    fr = client.get("/api/stories/s1").json()
    assert fr["quiz"][0] == {"kind": "story", "q": "Qui ?", "choices": ["Ken", "Yuki", "Gen"], "answer": 0, "seg": 0}
    assert fr["mystery"] == {"q": "Que cache-t-il ?", "a": "Un renard.", "seg": 2}
    en = client.get("/api/stories/s1", headers={"Accept-Language": "en"}).json()
    assert en["quiz"][1]["choices"] == ["Here", "There", "Far"]
    assert en["mystery"]["q"] == "What is he hiding?"


def test_story_without_quiz_or_mystery_sends_none(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    make_items(db, 12)
    make_story(db, quiz=None, mystery=None)
    body = client.get("/api/stories/s1").json()
    assert body["quiz"] is None and body["mystery"] is None


def test_mystery_is_off_with_its_switch(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    make_items(db, 12)
    make_story(db)
    flags_off(client, "mystery")
    assert client.get("/api/stories/s1").json()["mystery"] is None


def test_session_story_carries_the_mystery_question(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    make_items(db, 12)
    make_story(db)
    client.patch("/api/me/settings", json={"new_per_day": 0})
    story_brief = client.post("/api/session/start").json()["story"]
    assert story_brief["mystery"] == "Que cache-t-il ?"
    flags_off(client, "mystery")
    assert client.post("/api/session/start").json()["story"]["mystery"] is None


# ------------------------------------------------------------------ answers


def test_quiz_answers_are_judged_stored_and_counted(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    make_items(db, 12)
    make_story(db)
    r = client.post("/api/stories/s1/answers", json={"phase": "post", "answers": [
        {"ref": "0", "choice": 0}, {"ref": "1", "choice": 0}, {"ref": "2", "choice": 1}]})
    assert r.status_code == 200, r.text
    assert r.json() == {"results": [True, False, True], "right": 2, "total": 3}
    rows = db.scalars(select(StoryAnswer).order_by(StoryAnswer.id)).all()
    assert [(a.phase, a.ref, a.choice, a.correct) for a in rows] == [
        ("post", "0", 0, True), ("post", "1", 0, False), ("post", "2", 1, True)]
    ev = db.scalar(select(Event).where(Event.name == "quiz_done"))
    assert ev.feature == "story_quiz" and ev.props == {"right": 2, "total": 3}


def test_pretest_answers_are_judged_by_the_server(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    make_items(db, 12)
    make_story(db)
    pre = client.get("/api/stories/s1").json()["pretest"]
    wrong = (pre[1]["answer"] + 1) % 3
    r = client.post("/api/stories/s1/answers", json={"phase": "pre", "answers": [
        {"ref": pre[0]["word"], "choice": pre[0]["answer"]}, {"ref": pre[1]["word"], "choice": wrong}]})
    assert r.json() == {"results": [True, False], "right": 1, "total": 2}
    assert db.scalar(select(Event).where(Event.name == "pretest_done")).props == {"right": 1, "total": 2}


@pytest.mark.parametrize(
    "body, status",
    [
        ({"phase": "post", "answers": [{"ref": "3", "choice": 0}]}, 422),
        ({"phase": "post", "answers": [{"ref": "0", "choice": 3}]}, 422),
        ({"phase": "pre", "answers": [{"ref": "w9", "choice": 0}]}, 422),
        ({"phase": "pre", "answers": [{"ref": "W1!", "choice": 0}]}, 422),
        ({"phase": "late", "answers": [{"ref": "0", "choice": 0}]}, 422),
        ({"phase": "post", "answers": []}, 422),
    ],
)
def test_bad_answers_are_refused_and_nothing_is_written(client, as_user, db, body, status):
    as_user()
    client.get("/api/me")  # creates the user
    make_items(db, 12)
    make_story(db)
    assert client.post("/api/stories/s1/answers", json=body).status_code == status
    assert db.scalars(select(StoryAnswer)).all() == []


def test_answers_to_an_unknown_story_or_a_story_without_quiz(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    make_items(db, 12)
    make_story(db, quiz=None)
    assert client.post("/api/stories/nope/answers",
                       json={"phase": "post", "answers": [{"ref": "0", "choice": 0}]}).status_code == 404
    assert client.post("/api/stories/s1/answers",
                       json={"phase": "post", "answers": [{"ref": "0", "choice": 0}]}).status_code == 422


# ------------------------------------------------------------------ the pre-test is asked once per story


def test_pretest_answered_is_never_asked_again_for_that_story(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    make_items(db, 12)
    make_story(db)
    pre = client.get("/api/stories/s1").json()["pretest"]
    r = client.post("/api/stories/s1/answers", json={"phase": "pre", "answers": [
        {"ref": pre[0]["word"], "choice": 0}]})  # answered one word, then left
    assert r.status_code == 200
    assert client.get("/api/stories/s1").json()["pretest"] == []
    # A second pre-test or skip is refused and writes nothing.
    again = {"phase": "pre", "answers": [{"ref": pre[1]["word"], "choice": 0}]}
    assert client.post("/api/stories/s1/answers", json=again).status_code == 409
    assert client.post("/api/stories/s1/answers", json={"phase": "skip"}).status_code == 409
    assert len(db.scalars(select(StoryAnswer)).all()) == 1
    assert len(db.scalars(select(Event).where(Event.name == "pretest_done")).all()) == 1


def test_pretest_skipped_is_stored_and_never_asked_again(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    make_items(db, 12)
    make_story(db)
    assert client.get("/api/stories/s1").json()["pretest"]
    r = client.post("/api/stories/s1/answers", json={"phase": "skip", "answers": []})
    assert r.status_code == 200 and r.json() == {"results": [], "right": 0, "total": 0}
    rows = db.scalars(select(StoryAnswer)).all()
    assert [(a.phase, a.ref, a.choice, a.correct) for a in rows] == [("skip", "-", -1, False)]
    assert client.get("/api/stories/s1").json()["pretest"] == []
    # The quiz after the story is not affected.
    assert client.get("/api/stories/s1").json()["quiz"] is not None


def test_skip_with_answers_is_refused(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    make_items(db, 12)
    make_story(db)
    r = client.post("/api/stories/s1/answers", json={"phase": "skip", "answers": [{"ref": "w1", "choice": 0}]})
    assert r.status_code == 422
    assert db.scalars(select(StoryAnswer)).all() == []


def test_one_learners_pretest_does_not_hide_anothers(client, as_user, db):
    as_user("u1")
    client.get("/api/me")  # creates u1
    make_items(db, 12)
    make_story(db)
    assert client.post("/api/stories/s1/answers", json={"phase": "skip"}).status_code == 200
    assert client.get("/api/stories/s1").json()["pretest"] == []
    as_user("u2", "Aya")
    client.get("/api/me")  # creates u2
    assert len(client.get("/api/stories/s1").json()["pretest"]) == 2
    # u2's own answers are judged and stored for u2 only.
    r = client.post("/api/stories/s1/answers", json={"phase": "skip"})
    assert r.status_code == 200
    owners = sorted(a.user_id for a in db.scalars(select(StoryAnswer)))
    assert len(set(owners)) == 2


def test_quiz_can_be_answered_again_after_a_reread(client, as_user, db):
    as_user()
    client.get("/api/me")  # creates the user
    make_items(db, 12)
    make_story(db)
    body = {"phase": "post", "answers": [{"ref": "0", "choice": 0}]}
    assert client.post("/api/stories/s1/answers", json=body).status_code == 200
    assert client.post("/api/stories/s1/answers", json=body).status_code == 200
    assert client.get("/api/stories/s1").json()["quiz"] is not None

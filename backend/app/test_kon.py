"""Kon apprend aussi (flag kon_learns): Kon makes one of the learner's own recent mistakes."""
from datetime import datetime, timedelta, timezone

import pytest

from app.models import AnswerLog, Card, Event, Item, ReviewLog, User
from app.services import srs

NOW = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def fixed_now():
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: NOW
    yield


def set_now(value):
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: value


def me(client, db, sub="u1", name="Brian"):
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {"sub": sub, "given_name": name}
    client.get("/api/me")
    return db.query(User).filter_by(sub=sub).one()


def word(db, slug, jp, reading, rank, meaning="m"):
    item = Item(slug=slug, jp=jp, reading=reading, meaning_fr=meaning, meaning_en=f"{meaning} (en)", pos="nom",
                freq_rank=rank)
    db.add(item)
    db.commit()
    return item


def mistake(db, user, item, normalized, ago, verdict="wrong", confident=None, confused=None):
    card = db.query(Card).filter_by(user_id=user.id, item_id=item.id, kind="reading").one_or_none()
    if card is None:
        card = srs.new_card(user.id, item.id, NOW - timedelta(days=40), kind=srs.READING)
        db.add(card)
        db.flush()
    log = AnswerLog(user_id=user.id, card_id=card.id, item_id=item.id, kind="reading", typed=normalized,
                    normalized=normalized, verdict=verdict, confident=confident,
                    confused_with_item_id=confused.id if confused else None, created_at=NOW - ago)
    db.add(log)
    db.commit()
    return log


def test_no_mistake_without_errors(client, db):
    me(client, db)
    r = client.get("/api/kon/mistake")
    assert r.status_code == 200
    assert r.json() == {"mistake": None}


def test_kon_makes_a_past_mistake_with_three_choices(client, db):
    u = me(client, db)
    gakkou = word(db, "gakkou", "学校", "がっこう", 1, "école")
    log = mistake(db, u, gakkou, "がこう", timedelta(days=2))

    body = client.get("/api/kon/mistake").json()["mistake"]

    assert body["answer_id"] == log.id
    assert body["kind"] == "typo"
    assert body["word"] == {"slug": "gakkou", "jp": "学校", "meaning_fr": "école"}
    assert body["kon_reading"] == "がこう"
    assert "がっこう" in body["choices"] and "がこう" in body["choices"]
    assert len(body["choices"]) == 3 and len(set(body["choices"])) == 3
    assert "reading" not in body  # the right reading comes with the correction


def test_never_a_mistake_of_today(client, db):
    u = me(client, db)
    gakkou = word(db, "gakkou", "学校", "がっこう", 1)
    mistake(db, u, gakkou, "がこう", timedelta(hours=1))
    assert client.get("/api/kon/mistake").json()["mistake"] is None


def test_never_older_than_thirty_days(client, db):
    u = me(client, db)
    gakkou = word(db, "gakkou", "学校", "がっこう", 1)
    mistake(db, u, gakkou, "がこう", timedelta(days=31))
    assert client.get("/api/kon/mistake").json()["mistake"] is None


def test_golden_first_then_confusion_then_typo(client, db):
    u = me(client, db)
    a = word(db, "a", "学校", "がっこう", 1)
    b = word(db, "b", "今日", "きょう", 2)
    other = word(db, "c", "今日は", "こんにちは", 3)
    c = word(db, "d", "先生", "せんせい", 4)
    mistake(db, u, a, "がこう", timedelta(days=1))
    mistake(db, u, b, "こんにち", timedelta(days=3), confused=other)
    gold = mistake(db, u, c, "せんせ", timedelta(days=5), confident=True)

    body = client.get("/api/kon/mistake").json()["mistake"]
    assert body["answer_id"] == gold.id and body["kind"] == "golden"


def test_confusion_names_the_other_word(client, db):
    u = me(client, db)
    b = word(db, "kyou", "今日", "きょう", 2)
    other = word(db, "konnichi", "今日中", "こんにち", 3, "aujourd'hui (soutenu)")
    mistake(db, u, b, "こんにち", timedelta(days=3), confused=other)

    body = client.get("/api/kon/mistake").json()["mistake"]
    assert body["kind"] == "confusion"
    assert body["confused_with"] == {"jp": "今日中", "meaning_fr": "aujourd'hui (soutenu)"}


def test_english_meaning(client, db):
    u = me(client, db)
    gakkou = word(db, "gakkou", "学校", "がっこう", 1, "école")
    mistake(db, u, gakkou, "がこう", timedelta(days=2))
    body = client.get("/api/kon/mistake", headers={"Accept-Language": "en"}).json()["mistake"]
    assert body["word"]["meaning_fr"] == "école (en)"


def test_romaji_answers_are_skipped(client, db):
    u = me(client, db)
    gakkou = word(db, "gakkou", "学校", "がっこう", 1)
    mistake(db, u, gakkou, "gakou", timedelta(days=2))
    assert client.get("/api/kon/mistake").json()["mistake"] is None


def test_correction_judged_by_the_server_and_recorded_once_a_day(client, db):
    u = me(client, db)
    gakkou = word(db, "gakkou", "学校", "がっこう", 1)
    log = mistake(db, u, gakkou, "がこう", timedelta(days=2))

    r = client.post("/api/kon/lessons", json={"answer_id": log.id, "typed": "がっこう", "via": "choice"})

    assert r.status_code == 200
    assert r.json() == {"verdict": "correct", "reading": "がっこう", "kon_reading": "がこう"}
    ev = db.query(Event).filter_by(user_id=u.id, name="kon_lesson").one()
    assert ev.feature == "kon_learns"
    assert ev.props == {"kind": "typo", "verdict": "correct", "via": "choice", "item": "gakkou"}
    # Once a day: no second lesson today, and no second event.
    assert client.get("/api/kon/mistake").json()["mistake"] is None
    client.post("/api/kon/lessons", json={"answer_id": log.id, "typed": "がこう", "via": "typed"})
    assert db.query(Event).filter_by(user_id=u.id, name="kon_lesson").count() == 1


def test_a_wrong_correction_is_said_kindly_and_changes_no_card(client, db):
    u = me(client, db)
    gakkou = word(db, "gakkou", "学校", "がっこう", 1)
    log = mistake(db, u, gakkou, "がこう", timedelta(days=2))
    card = db.query(Card).filter_by(user_id=u.id).one()
    due_before, state_before = card.due, card.state

    r = client.post("/api/kon/lessons", json={"answer_id": log.id, "typed": "gakou", "via": "typed"})

    assert r.json()["verdict"] == "wrong" and r.json()["reading"] == "がっこう"
    db.refresh(card)
    assert (card.due, card.state) == (due_before, state_before)
    assert db.query(ReviewLog).count() == 0


def test_same_word_not_brought_back_within_a_week(client, db):
    u = me(client, db)
    gakkou = word(db, "gakkou", "学校", "がっこう", 1)
    log = mistake(db, u, gakkou, "がこう", timedelta(days=2))
    client.post("/api/kon/lessons", json={"answer_id": log.id, "typed": "がっこう", "via": "choice"})

    set_now(NOW + timedelta(days=3))
    assert client.get("/api/kon/mistake").json()["mistake"] is None
    set_now(NOW + timedelta(days=8))
    assert client.get("/api/kon/mistake").json()["mistake"]["answer_id"] == log.id


def test_switched_off_kon_makes_no_mistake(client, db):
    u = me(client, db)
    gakkou = word(db, "gakkou", "学校", "がっこう", 1)
    mistake(db, u, gakkou, "がこう", timedelta(days=2))
    client.patch("/api/me/settings", json={"flags": {"kon_learns": False}})
    assert client.get("/api/kon/mistake").json()["mistake"] is None


def test_privacy_never_another_learners_mistakes(client, db):
    other = me(client, db, "u2", "Ami")
    gakkou = word(db, "gakkou", "学校", "がっこう", 1)
    log = mistake(db, other, gakkou, "がこう", timedelta(days=2))

    me(client, db, "u1", "Brian")
    assert client.get("/api/kon/mistake").json()["mistake"] is None
    r = client.post("/api/kon/lessons", json={"answer_id": log.id, "typed": "がっこう", "via": "choice"})
    assert r.status_code == 404
    assert db.query(Event).filter_by(name="kon_lesson").count() == 0


def test_lesson_input_bounds(client, db):
    me(client, db)
    assert client.post("/api/kon/lessons", json={"answer_id": 1, "typed": "", "via": "choice"}).status_code == 422
    assert client.post("/api/kon/lessons", json={"answer_id": 1, "typed": "あ" * 41, "via": "choice"}).status_code == 422
    assert client.post("/api/kon/lessons", json={"answer_id": 1, "typed": "あ", "via": "magic"}).status_code == 422


def test_kon_needs_login(client):
    assert client.get("/api/kon/mistake").status_code == 401

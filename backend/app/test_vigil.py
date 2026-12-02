"""La veillée de Kon (flag vigil): an optional evening recap of the day's new and missed words,
and the same words first the next morning."""
from datetime import date, datetime, timedelta, timezone

import pytest

from app.models import Card, DayLog, Event, Item, ReviewLog, User, Vigil
from app.services import srs

EVENING = datetime(2026, 12, 2, 19, 0, tzinfo=timezone.utc)  # 20:00 in Paris, Wednesday
DAY = date(2026, 12, 2)


@pytest.fixture(autouse=True)
def fixed_now():
    set_now(EVENING)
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


def items(db, n=5):
    out = [Item(slug=f"w{i}", jp=f"語{i}", reading=f"ご{i}", meaning_fr=f"m{i}", meaning_en=f"e{i}", pos="nom",
                freq_rank=i) for i in range(1, n + 1)]
    db.add_all(out)
    db.commit()
    return out


def reviewed(db, user, item, at, rating=3, first=None):
    """A card for `item` reviewed at `at` (and once before at `first`, if given)."""
    card = srs.new_card(user.id, item.id, (first or at) - timedelta(minutes=1))
    db.add(card)
    db.flush()
    for when, r in ([(first, 3)] if first else []) + [(at, rating)]:
        log = srs.apply_review(card, r, when)
        log.state_before = 1
        db.add(log)
    db.commit()
    return card


def done_today(db, user, day=DAY):
    db.add(DayLog(user_id=user.id, day=day, completed_at=EVENING - timedelta(hours=8)))
    db.commit()


def setup_day(client, db):
    u = me(client, db)
    ws = items(db)
    morning = EVENING - timedelta(hours=9)
    reviewed(db, u, ws[0], morning)  # new today
    reviewed(db, u, ws[1], morning, rating=1, first=morning - timedelta(days=5))  # missed today
    reviewed(db, u, ws[2], morning, first=morning - timedelta(days=5))  # old and right: not in the vigil
    reviewed(db, u, ws[3], morning - timedelta(days=1))  # yesterday only
    done_today(db, u)
    return u, ws


def test_vigil_lists_new_and_missed_words_of_the_day(client, db):
    setup_day(client, db)

    body = client.get("/api/vigil").json()

    assert body["available"] is True and body["reason"] is None
    assert [(w["slug"], w["why"]) for w in body["words"]] == [("w2", "missed"), ("w1", "new")]
    assert set(body["words"][0]) == {"slug", "jp", "reading", "meaning_fr", "example_jp", "example_fr", "why"}
    assert body["morning"] == []


def test_vigil_meanings_in_english(client, db):
    setup_day(client, db)
    body = client.get("/api/vigil", headers={"Accept-Language": "en"}).json()
    assert body["words"][1]["meaning_fr"] == "e1"


def test_not_before_six_pm_in_paris(client, db):
    setup_day(client, db)
    set_now(datetime(2026, 12, 2, 16, 59, tzinfo=timezone.utc))  # 17:59 in Paris
    body = client.get("/api/vigil").json()
    assert body == {"available": False, "reason": "too_early", "words": [], "morning": []}
    assert client.post("/api/vigil").status_code == 409


def test_not_before_the_days_session_is_done(client, db):
    u = me(client, db)
    ws = items(db)
    reviewed(db, u, ws[0], EVENING - timedelta(hours=2))
    body = client.get("/api/vigil").json()
    assert body["available"] is False and body["reason"] == "not_done"


def test_nothing_to_go_over(client, db):
    u = me(client, db)
    done_today(db, u)
    assert client.get("/api/vigil").json()["reason"] == "nothing"


def test_switched_off(client, db):
    setup_day(client, db)
    client.patch("/api/me/settings", json={"flags": {"vigil": False}})
    assert client.get("/api/vigil").json() == {"available": False, "reason": "off", "words": [], "morning": []}
    assert client.post("/api/vigil").status_code == 409


def test_done_once_a_night_with_an_event(client, db):
    u, _ = setup_day(client, db)

    r = client.post("/api/vigil")

    assert r.status_code == 200
    assert r.json()["available"] is False and r.json()["reason"] == "done"
    v = db.query(Vigil).filter_by(user_id=u.id).one()
    assert v.day == DAY and sorted(v.item_ids) == sorted([db.query(Item).filter_by(slug=s).one().id for s in ("w1", "w2")])
    assert db.query(Event).filter_by(user_id=u.id, name="vigil_done").one().props == {"n": 2}
    assert client.post("/api/vigil").status_code == 409
    # It never counts as a session day.
    assert db.query(DayLog).filter_by(user_id=u.id).count() == 1


def test_next_morning_wake_up_then_the_words_first(client, db):
    u, ws = setup_day(client, db)
    client.post("/api/vigil")
    tomorrow = datetime(2026, 12, 3, 7, 30, tzinfo=timezone.utc)
    set_now(tomorrow)
    # Make every card due, w2 and w1 last by date: the vigil words still come first.
    for card in db.query(Card).filter_by(user_id=u.id):
        card.due = tomorrow - timedelta(hours=2 if card.item_id in (ws[2].id, ws[3].id) else 1)
    db.commit()

    body = client.get("/api/vigil").json()
    assert body["available"] is False and body["reason"] == "too_early"
    assert [w["slug"] for w in body["morning"]] == ["w2", "w1"]

    due = client.post("/api/session/start").json()["due"]
    assert [c["item"]["slug"] for c in due][:2] == ["w2", "w1"]

    assert client.post("/api/vigil/morning").status_code == 204
    assert db.query(Vigil).one().morning_at is not None
    assert db.query(Event).filter_by(user_id=u.id, name="vigil_wake").count() == 1
    assert client.get("/api/vigil").json()["morning"] == []
    assert client.post("/api/vigil/morning").status_code == 404


def test_vigil_words_first_even_when_a_concurrent_start_won_the_new_cards(client, db, monkeypatch):
    """Two session starts at once (React StrictMode in development, a second tab): the one that loses the
    race on the new cards falls back to the due cards only, and must keep last night's words first."""
    from app.services import session as session_service

    u, ws = setup_day(client, db)
    client.post("/api/vigil")
    tomorrow = datetime(2026, 12, 3, 7, 30, tzinfo=timezone.utc)
    set_now(tomorrow)
    for card in db.query(Card).filter_by(user_id=u.id):
        card.due = tomorrow - timedelta(hours=2 if card.item_id in (ws[2].id, ws[3].id) else 1)
    # The other request already introduced w5: inserting it again raises IntegrityError.
    db.add(srs.new_card(u.id, ws[4].id, tomorrow, kind=srs.MEANING))
    db.commit()
    monkeypatch.setattr(
        session_service,
        "_new_meaning_cards",
        lambda db_, user, now: [(srs.new_card(user.id, ws[4].id, now, kind=srs.MEANING), ws[4])],
    )

    body = client.post("/api/session/start").json()

    assert body["new"] == []
    assert [c["item"]["slug"] for c in body["due"]][:2] == ["w2", "w1"]


def test_no_morning_once_the_days_session_is_done(client, db):
    u, _ = setup_day(client, db)
    client.post("/api/vigil")
    set_now(datetime(2026, 12, 3, 9, 0, tzinfo=timezone.utc))
    done_today(db, u, date(2026, 12, 3))
    assert client.get("/api/vigil").json()["morning"] == []


def test_no_morning_two_days_later(client, db):
    setup_day(client, db)
    client.post("/api/vigil")
    set_now(datetime(2026, 12, 4, 8, 0, tzinfo=timezone.utc))
    assert client.get("/api/vigil").json()["morning"] == []


def test_privacy_one_learners_vigil_is_not_anothers(client, db):
    setup_day(client, db)
    client.post("/api/vigil")
    me(client, db, "u2", "Ami")
    body = client.get("/api/vigil").json()
    assert body["words"] == [] and body["reason"] == "not_done"
    set_now(datetime(2026, 12, 3, 7, 30, tzinfo=timezone.utc))
    assert client.get("/api/vigil").json()["morning"] == []
    assert client.post("/api/vigil/morning").status_code == 404


def test_vigil_needs_login(client):
    assert client.get("/api/vigil").status_code == 401


def test_a_word_known_from_the_placement_is_not_new(client, db):
    u = me(client, db)
    ws = items(db)
    card = srs.new_card(u.id, ws[0].id, EVENING - timedelta(days=3))
    srs.apply_review(card, 4, EVENING - timedelta(days=3))  # placement: no log kept
    db.add(card)
    db.flush()
    log = srs.apply_review(card, 3, EVENING - timedelta(hours=3))
    log.state_before = 2
    db.add(log)
    db.commit()
    done_today(db, u)
    assert client.get("/api/vigil").json()["reason"] == "nothing"

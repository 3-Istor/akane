"""Fluidité: the daily cap on due cards, one definition of "mots retenus", Mon bilan's pages and cache."""
from datetime import datetime, timedelta, timezone

import pytest

from app.models import Card, Item, ReviewLog, User
from app.services import bilan, retained, srs

NOW = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)  # Wednesday, 11:00 in Paris


@pytest.fixture(autouse=True)
def fixed_now():
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: NOW
    yield


def me(db, sub="u1"):
    return db.query(User).filter_by(sub=sub).one()


def setup_user(client, as_user, db, n_items=0, **settings):
    as_user()
    if n_items:
        db.add_all([Item(slug=f"w{i}", jp=f"語{i}", reading=f"r{i}", meaning_fr=f"m{i}", pos="n", freq_rank=i)
                    for i in range(1, n_items + 1)])
        db.commit()
    client.get("/api/me")
    u = me(db)
    u.placement_done = True
    u.new_per_day = 0
    u.reading_per_day = 0
    for k, v in settings.items():
        setattr(u, k, v)
    db.commit()
    return u


def due_card(db, user, item, *, stability, last_days, overdue_days=1, kind=srs.MEANING, verified=False):
    last = NOW - timedelta(days=last_days)
    card = srs.new_card(user.id, item.id, last - timedelta(days=30), kind=kind, introduced_at=last - timedelta(days=30))
    card.state, card.step, card.difficulty, card.last_review = 2, None, 5.0, last
    card.stability, card.verified = stability, verified
    card.due = NOW - timedelta(days=overdue_days)
    db.add(card)
    db.flush()
    return card


# ---------------------------------------------------------------- the session cap


def test_session_serves_at_most_the_cap_of_due_cards_lowest_recall_first(client, as_user, db):
    u = setup_user(client, as_user, db, n_items=80)
    items = db.query(Item).order_by(Item.freq_rank).all()
    # w1..w80: the higher the number, the lower the stability, so the lower the recall today.
    for n, item in enumerate(items, start=1):
        due_card(db, u, item, stability=100.0 / n, last_days=10)
    db.commit()

    body = client.post("/api/session/start").json()

    assert len(body["due"]) == 60
    assert body["due"][0]["item"]["slug"] == "w80"  # lowest recall first
    assert {c["item"]["slug"] for c in body["due"]} == {f"w{n}" for n in range(21, 81)}
    # FSRS untouched: the others are still due, only not served today.
    assert db.query(Card).filter(Card.user_id == u.id, Card.due <= NOW).count() == 80


def test_session_cap_counts_the_cards_already_reviewed_today(client, as_user, db):
    u = setup_user(client, as_user, db, n_items=40, session_due_cap=30)
    items = db.query(Item).order_by(Item.freq_rank).all()
    cards = [due_card(db, u, item, stability=5.0, last_days=6) for item in items]
    db.commit()
    for card in cards[:10]:
        assert client.post("/api/reviews", json={"card_id": card.id, "rating": 3}).status_code == 200

    body = client.post("/api/session/start").json()

    # 30 a day: 10 already done today, 20 left; the 10 reviewed are no longer due.
    assert len(body["due"]) == 20
    assert not {c["card_id"] for c in body["due"]} & {c.id for c in cards[:10]}


def test_a_card_begun_today_comes_back_even_past_the_cap(client, as_user, db):
    u = setup_user(client, as_user, db, n_items=3, session_due_cap=2)  # 2: below the choices, to spend it quickly
    cards = [due_card(db, u, item, stability=5.0, last_days=6) for item in db.query(Item).order_by(Item.freq_rank)]
    db.commit()
    client.post("/api/reviews", json={"card_id": cards[0].id, "rating": 1})  # "Again": back in a few minutes
    client.post("/api/reviews", json={"card_id": cards[1].id, "rating": 3})
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: NOW + timedelta(hours=1)

    body = client.post("/api/session/start").json()

    # The day's two are spent: the card begun today comes back, the third waits for tomorrow.
    assert [c["card_id"] for c in body["due"]] == [cards[0].id]


def test_todays_new_words_are_not_part_of_the_cap(client, as_user, db):
    u = setup_user(client, as_user, db, n_items=40, session_due_cap=30, new_per_day=5)
    items = db.query(Item).order_by(Item.freq_rank).all()
    for item in items[:35]:
        due_card(db, u, item, stability=5.0, last_days=6)
    db.commit()

    # Home creates today's 5 new words first; the Session screen then gets them back among the due cards.
    assert client.get("/api/home").json()["session"]["fresh"] == 5
    body = client.post("/api/session/start").json()

    assert body["new"] == []
    assert sum(1 for c in body["due"] if c["is_new"]) == 5
    assert sum(1 for c in body["due"] if not c["is_new"]) == 30


def test_no_limit_serves_every_due_card(client, as_user, db):
    u = setup_user(client, as_user, db, n_items=70, session_due_cap=0)
    for item in db.query(Item).all():
        due_card(db, u, item, stability=5.0, last_days=6)
    db.commit()

    assert len(client.post("/api/session/start").json()["due"]) == 70


def test_session_due_cap_setting_in_me(client, as_user, db):
    as_user()
    assert client.get("/api/me").json()["session_due_cap"] == 60

    r = client.patch("/api/me/settings", json={"session_due_cap": 100})
    assert r.status_code == 200
    assert r.json()["session_due_cap"] == 100
    assert client.patch("/api/me/settings", json={"session_due_cap": 0}).json()["session_due_cap"] == 0
    assert client.patch("/api/me/settings", json={"session_due_cap": 45}).status_code == 422
    assert me(db).session_due_cap == 0


# ---------------------------------------------------------------- one definition of "mots retenus"


def test_retained_counts_words_by_their_meaning_card_and_readings_apart(client, as_user, db):
    u = setup_user(client, as_user, db, n_items=4)
    w1, w2, w3, w4 = db.query(Item).order_by(Item.freq_rank).all()
    solid_m = due_card(db, u, w1, stability=30.0, last_days=1, verified=True)
    due_card(db, u, w1, stability=30.0, last_days=1, verified=True, kind=srs.READING)
    on_way = due_card(db, u, w2, stability=4.0, last_days=1)
    due_card(db, u, w3, stability=40.0, last_days=1, verified=False)  # never verified: not retained, not reviewed
    for card in (solid_m, on_way):
        db.add(ReviewLog(user_id=u.id, card_id=card.id, rating=3, reviewed_at=NOW - timedelta(days=1),
                         stability_after=card.stability, due_after=NOW))
    db.commit()

    kept = retained.counts(db, u)
    assert (kept.words, kept.readings, kept.words_on_way, kept.readings_on_way) == (1, 1, 1, 0)

    stats = client.get("/api/stats").json()
    assert (stats["solid_meaning"], stats["solid_reading"], stats["meaning_learning"]) == (1, 1, 1)
    ov = client.get("/api/bilan").json()["overview"]
    assert (ov["solid"], ov["words_retained"], ov["readings_retained"], ov["words_on_way"]) == (1, 1, 1, 1)
    assert client.get(f"/api/village/{u.id}").json()["words_retained"] == 1


def test_admin_usage_counts_words_and_readings_apart(client, as_user, db, monkeypatch):
    u = setup_user(client, as_user, db, n_items=1)
    (w1,) = db.query(Item).all()
    due_card(db, u, w1, stability=30.0, last_days=1, verified=True)
    due_card(db, u, w1, stability=30.0, last_days=1, verified=True, kind=srs.READING)
    db.commit()
    monkeypatch.setenv("ADMIN_USER_IDS", str(u.id))
    from app.config import get_settings

    get_settings.cache_clear()
    try:
        body = client.get("/api/admin/usage").json()
    finally:
        get_settings.cache_clear()
    row = next(x for x in body["users"] if x["id"] == u.id)
    assert (row["retained_words"], row["retained_readings"]) == (1, 1)


# ---------------------------------------------------------------- Mon bilan: pages and cache


def test_word_list_comes_by_pages_with_counts(client, as_user, db):
    u = setup_user(client, as_user, db, n_items=45)
    for item in db.query(Item).all():
        due_card(db, u, item, stability=5.0, last_days=3)
    db.commit()

    first = client.get("/api/bilan/wordlist").json()
    assert len(first["rows"]) == 30
    assert first["total"] == 45 and first["counts"]["all"] == 45
    assert first["next_offset"] == 30
    second = client.get("/api/bilan/wordlist?offset=30&limit=30").json()
    assert len(second["rows"]) == 15 and second["next_offset"] is None
    assert not {r["slug"] for r in first["rows"]} & {r["slug"] for r in second["rows"]}
    leech = client.get("/api/bilan/wordlist?filter=leech").json()
    assert leech["total"] == leech["counts"]["leech"] == 0 and leech["rows"] == []
    assert client.get("/api/bilan/wordlist?filter=nope").status_code == 422
    assert client.get("/api/bilan/wordlist?limit=500").status_code == 422
    # The whole list stays for an older app.
    assert len(client.get("/api/bilan/words").json()) == 45


def test_bilan_cache_follows_new_reviews(client, as_user, db):
    u = setup_user(client, as_user, db, n_items=2)
    w1, w2 = db.query(Item).order_by(Item.freq_rank).all()
    card = due_card(db, u, w1, stability=5.0, last_days=3)
    db.commit()
    before = client.get("/api/bilan").json()["overview"]["reviews_total"]
    assert client.get("/api/bilan").json()["overview"]["reviews_total"] == before  # served from the cache

    client.post("/api/reviews", json={"card_id": card.id, "rating": 3})

    assert client.get("/api/bilan").json()["overview"]["reviews_total"] == before + 1
    # A new card changes it too.
    due_card(db, u, w2, stability=5.0, last_days=3)
    db.commit()
    assert client.get("/api/bilan").json()["overview"]["cards"] == 2
    assert bilan._cache  # something was kept


# ---------------------------------------------------------------- GET /api/home


def test_home_gathers_what_home_shows_in_one_answer(client, as_user, db):
    u = setup_user(client, as_user, db, n_items=5, new_per_day=2)
    w1 = db.query(Item).order_by(Item.freq_rank).first()
    due_card(db, u, w1, stability=30.0, last_days=40, verified=True)
    db.commit()

    r = client.get("/api/home")

    assert r.status_code == 200
    assert r.headers["cache-control"] == "no-store"
    body = r.json()
    assert body["v"] == 2 and body["day"] == "2026-12-02" and body["user"] == u.id
    # Le calendrier d'Akane: 小雪, the kō 橘始黄 (2 to 6 December 2026), the last days of momiji.
    assert body["calendar"] == client.get("/api/calendar").json()
    assert body["calendar"]["ko"]["jp"] == "橘始黄" and body["calendar"]["event"]["id"] == "momiji"
    assert body["me"] == client.get("/api/me").json()
    assert body["profile"]["character"] and body["profile"]["bandana_hex"].startswith("#")
    stats = client.get("/api/stats").json()
    assert body["retained"] == {"words": stats["solid_meaning"], "readings": stats["solid_reading"],
                                "words_on_way": stats["meaning_learning"]}
    assert body["week"]["days"] == stats["week"]["days"]
    # The session as the Session screen gets it: same cards, created once.
    assert body["session"] == {"reviews": 1, "readings": 0, "fresh": 2, "story": None, "completed_today": False}
    start = client.post("/api/session/start").json()
    assert len(start["due"]) == 3 and start["new"] == []  # the two new words were introduced by Home, now due
    # A reload, a second tab: the same counts, the new words still counted as new words, nothing created twice.
    assert client.get("/api/home").json()["session"] == body["session"]
    assert db.query(Card).filter_by(user_id=u.id).count() == 3
    # Before the session is done: no vigil, no "Et maintenant ?"; nobody chose a night plan.
    assert body["vigil"] is None and body["next"] is None and body["night"] is None


def test_home_waits_for_the_placement_test_unless_put_off(client, as_user, db):
    u = setup_user(client, as_user, db, n_items=3, new_per_day=2)
    u.placement_done = False
    db.commit()

    assert client.get("/api/home").json()["session"] is None
    assert db.query(Card).filter_by(user_id=u.id).count() == 0

    body = client.get("/api/home?placement_later=true").json()
    assert body["session"]["fresh"] == 2


def test_home_after_the_session_carries_the_vigil_and_next_steps(client, as_user, db):
    from app.main import app
    from app.services.clock import get_now

    setup_user(client, as_user, db, n_items=3)
    evening = NOW.replace(hour=19)  # 20:00 in Paris
    app.dependency_overrides[get_now] = lambda: evening
    client.post("/api/session/complete")

    body = client.get("/api/home?dojo_audio=true").json()

    assert body["session"]["completed_today"] is True
    assert body["vigil"] == client.get("/api/vigil").json()
    assert body["next"] == client.get("/api/suggestions?dojo_audio=true").json()["items"]


def test_home_night_plan_and_scene_follow_their_switches(client, as_user, db):
    u = setup_user(client, as_user, db)
    u.ai_plan = True
    db.commit()
    body = client.get("/api/home").json()
    assert body["night"] == client.get("/api/night-plan").json()

    client.patch("/api/me/settings", json={"flags": {"speaking": False}})
    assert client.get("/api/home").json()["scene"] is None


def test_home_needs_a_user(client):
    assert client.get("/api/home").status_code == 401

"""Mes fonctions (GET /api/me/features), the admins' view of it (GET /api/admin/features) and the field measures
(GET /api/admin/perf): which features a learner really uses, and how fast the app is on their device."""
from datetime import date, datetime, timedelta, timezone

import pytest

from app.models import EpisodeView, Event, TimeSpent, User
from app.services import feature_usage

NOW = datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc)  # 11:00 in Paris, Monday


@pytest.fixture(autouse=True)
def fixed_now():
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: NOW
    yield


def me(client, db, sub="u1", name="Brian"):
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {"sub": sub, "given_name": name}
    client.get("/api/me")
    return db.query(User).filter_by(sub=sub).one()


def event(db, user, name, at=NOW, feature=None, props=None):
    db.add(Event(user_id=user.id, name=name, feature=feature, props=props, created_at=at))
    db.commit()


def by_id(body):
    return {f["id"]: f for f in body["features"]}


def test_every_feature_is_listed_never_used_last(client, db):
    me(client, db)
    body = client.get("/api/me/features").json()
    assert body["window"] == 30
    assert {f["id"] for f in body["features"]} == set(feature_usage.SIGNALS)
    assert all(f["days"] == 0 and f["last"] is None and f["ever"] is False for f in body["features"])


def test_days_come_from_events_screens_time_and_rows(client, db):
    user = me(client, db)
    event(db, user, "twins_round")
    event(db, user, "twins_open", at=NOW - timedelta(days=1))
    event(db, user, "screen_view", props={"screen": "atelier"}, at=NOW - timedelta(days=2))
    db.add(TimeSpent(user_id=user.id, day=date(2026, 12, 4), activity="dojo", seconds=90, updated_at=NOW))
    db.add(TimeSpent(user_id=user.id, day=date(2026, 12, 5), activity="story", seconds=0, updated_at=NOW))
    db.commit()
    features = by_id(client.get("/api/me/features").json())
    assert features["twins"]["days"] == 2 and features["twins"]["last"] == "2026-12-07"
    assert features["atelier"]["days"] == 1
    assert features["ear_dojo"]["days"] == 1
    assert features["stories"]["days"] == 0  # no second counted, no use
    order = [f["id"] for f in client.get("/api/me/features").json()["features"]]
    assert order[0] == "twins"
    assert order.index("atelier") < order.index("ear_dojo")  # same count: the most recent first


def test_opening_or_voting_in_the_labo_is_not_using(client, db):
    user = me(client, db)
    event(db, user, "lab_open", feature="twins")
    event(db, user, "lab_vote", feature="twins", props={"vote": "like"})
    event(db, user, "suggestion_click", feature="twins")
    assert by_id(client.get("/api/me/features").json())["twins"]["days"] == 0


def test_the_window_and_the_last_use_beyond_it(client, db):
    user = me(client, db)
    db.add(EpisodeView(user_id=user.id, episode_id="hiver-1", started_at=NOW - timedelta(days=40),
                       played_at=NOW - timedelta(days=40), plays=1))
    db.commit()
    episodes = by_id(client.get("/api/me/features?days=30").json())["episodes"]
    assert episodes == {"id": "episodes", "days": 0, "last": "2026-10-28", "ever": True}
    assert by_id(client.get("/api/me/features?days=60").json())["episodes"]["days"] == 1
    assert client.get("/api/me/features?days=0").status_code == 422


def test_only_the_callers_own_data(client, db):
    other = me(client, db, sub="u2", name="Aiko")
    event(db, other, "twins_round")
    me(client, db)
    assert by_id(client.get("/api/me/features").json())["twins"]["days"] == 0


def test_admin_views_are_admins_only(client, db, monkeypatch):
    user = me(client, db)
    assert client.get("/api/admin/features").status_code == 403
    assert client.get("/api/admin/perf").status_code == 403
    monkeypatch.setattr("app.services.events.is_admin", lambda u: u.id == user.id)
    event(db, user, "twins_round")
    body = client.get("/api/admin/features").json()
    assert body["users"][0]["name"] == "Brian"
    assert {f["id"]: f for f in body["users"][0]["features"]}["twins"]["days"] == 1


def test_perf_percentiles_by_metric_and_path(client, db, monkeypatch):
    user = me(client, db)
    monkeypatch.setattr("app.services.events.is_admin", lambda u: True)
    for v in (100, 200, 300, 400):
        event(db, user, "perf", props={"m": "first_card", "v": v})
    event(db, user, "perf", props={"m": "api", "p": "/session/start", "v": 80})
    event(db, user, "perf", props={"m": "unknown", "v": 5})
    event(db, user, "perf", props={"m": "inp", "v": -3})
    event(db, user, "perf", props={"m": "inp", "v": 900_000})
    event(db, user, "perf", props={"m": "lcp", "v": 1200}, at=NOW - timedelta(days=10))
    body = client.get("/api/admin/perf").json()
    metrics = {(m["metric"], m["path"]): m for m in body["metrics"]}
    assert set(metrics) == {("first_card", None), ("api", "/session/start")}
    assert metrics[("first_card", None)] == {"metric": "first_card", "path": None, "n": 4, "p50": 200, "p75": 300, "p95": 400}
    assert body["days"] == [{"day": "2026-12-07", "metric": "first_card", "p75": 300}]


def test_perf_and_session_step_events_are_accepted(client, db):
    me(client, db)
    events = [
        {"name": "perf", "props": {"m": "first_card", "v": 240}},
        {"name": "session_step", "feature": "twins", "props": {"action": "skip"}},
    ]
    assert client.post("/api/events", json={"events": events}).status_code == 204

"""Temps passé: POST /api/time (clamped, Paris day), GET /api/time/today, and its place in Mon bilan and the export."""
import json
from datetime import date, datetime, timedelta, timezone

import pytest

from app.models import TimeSpent, User
from app.services import time_spent

NOW = datetime(2026, 12, 5, 9, 0, tzinfo=timezone.utc)  # Saturday, 10:00 in Paris
clock = {"now": NOW}


@pytest.fixture(autouse=True)
def fixed_now():
    from app.main import app
    from app.services.clock import get_now

    clock["now"] = NOW
    app.dependency_overrides[get_now] = lambda: clock["now"]
    yield


def sign_in(client, db, sub="u1", name="Brian") -> User:
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {"sub": sub, "given_name": name}
    client.get("/api/me")
    return db.query(User).filter_by(sub=sub).one()


def post(client, *entries):
    return client.post("/api/time", json={"entries": [
        {"day": d, "activity": a, "seconds": s} for d, a, s in entries]})


def stored(db, user):
    db.expire_all()
    return {(r.day.isoformat(), r.activity): r.seconds for r in db.query(TimeSpent).filter_by(user_id=user.id)}


def test_post_adds_up_per_day_and_activity(client, db):
    brian = sign_in(client, db)
    r = post(client, ("2026-12-05", "session", 30), ("2026-12-05", "story", 20))
    assert r.status_code == 200
    assert r.json()["kept"] == 50
    assert r.json()["today"] == {"day": "2026-12-05", "total": 50, "activities": {"session": 30, "story": 20}}
    clock["now"] = NOW + timedelta(seconds=30)
    post(client, ("2026-12-05", "session", 25))
    assert stored(db, brian) == {("2026-12-05", "session"): 55, ("2026-12-05", "story"): 20}
    today = client.get("/api/time/today").json()
    assert today["total"] == 75 and list(today["activities"]) == ["session", "story"]


def test_unknown_activity_counts_as_other_and_bad_input_is_refused(client, db):
    brian = sign_in(client, db)
    post(client, ("2026-12-05", "karaoke", 10))
    assert stored(db, brian) == {("2026-12-05", "other"): 10}
    assert post(client, ("2026-12-05", "Session!", 10)).status_code == 422
    assert post(client, ("2026-12-05", "session", -1)).status_code == 422
    assert client.post("/api/time", json={"entries": []}).status_code == 422
    too_many = [("2026-12-05", "session", 1)] * 41
    assert post(client, *too_many).status_code == 422


def test_clamped_per_entry_per_batch_and_by_the_clock(client, db):
    brian = sign_in(client, db)
    # One entry: at most 900 s; the first batch: at most 900 s in all.
    assert post(client, ("2026-12-05", "session", 5000)).json()["kept"] == time_spent.MAX_ENTRY
    # 10 s later, the clock allows 10 s plus the slack, not more.
    clock["now"] = NOW + timedelta(seconds=10)
    assert post(client, ("2026-12-05", "story", 600)).json()["kept"] == 10 + time_spent.SLACK
    # Several entries share the allowance, and the slack spent above is not granted again.
    clock["now"] = NOW + timedelta(seconds=40)
    kept = post(client, ("2026-12-05", "writing", 60), ("2026-12-05", "dojo", 60)).json()["kept"]
    assert kept == 30
    assert sum(stored(db, brian).values()) == 900 + 70 + 30


def test_many_batches_two_tabs_or_a_replay_never_beat_the_clock(client, db):
    brian = sign_in(client, db)
    post(client, ("2026-12-05", "session", 900))  # the first batch takes what an idle bucket holds
    # Every 5 s for 10 minutes, two tabs (or a replayed batch) each claim 30 s.
    for step in range(1, 121):
        clock["now"] = NOW + timedelta(seconds=5 * step)
        post(client, ("2026-12-05", "session", 30))
        post(client, ("2026-12-05", "story", 30))
    assert sum(stored(db, brian).values()) <= 900 + 600 + time_spent.SLACK


def test_a_day_never_holds_more_than_it_has_had(client, db):
    brian = sign_in(client, db)
    clock["now"] = datetime(2026, 12, 4, 23, 5, tzinfo=timezone.utc)  # 00:05 in Paris on the 5th
    assert post(client, ("2026-12-05", "session", 600)).json()["kept"] == 300
    assert stored(db, brian) == {("2026-12-05", "session"): 300}


def test_only_today_and_yesterday_in_paris(client, db):
    brian = sign_in(client, db)
    clock["now"] = datetime(2026, 12, 4, 23, 30, tzinfo=timezone.utc)  # 00:30 on the 5th in Paris, still the 4th in UTC
    r = post(client, ("2026-12-04", "story", 40), ("2026-12-03", "story", 40), ("2026-12-06", "story", 40),
             ("2026-12-05", "session", 20))
    assert r.json()["kept"] == 60
    assert r.json()["today"]["day"] == "2026-12-05"
    assert stored(db, brian) == {("2026-12-04", "story"): 40, ("2026-12-05", "session"): 20}


def test_day_capacity_follows_daylight_saving():
    assert time_spent.day_capacity(date(2026, 3, 29), datetime(2026, 4, 1, tzinfo=timezone.utc)) == 23 * 3600
    assert time_spent.day_capacity(date(2026, 10, 25), datetime(2026, 11, 1, tzinfo=timezone.utc)) == 25 * 3600
    assert time_spent.day_capacity(date(2026, 12, 5), NOW) == 10 * 3600


def test_each_learner_sees_only_their_own(client, db):
    sign_in(client, db, "u2", "Aiko")
    post(client, ("2026-12-05", "session", 100))
    sign_in(client, db, "u1")
    assert client.get("/api/time/today").json() == {"day": "2026-12-05", "total": 0, "activities": {}}


def test_bilan_and_export_carry_the_time(client, db):
    brian = sign_in(client, db)
    db.add_all([
        TimeSpent(user_id=brian.id, day=date(2026, 12, 5), activity="session", seconds=600),
        TimeSpent(user_id=brian.id, day=date(2026, 12, 1), activity="story", seconds=300),  # this week (Monday 30th)
        TimeSpent(user_id=brian.id, day=date(2026, 11, 25), activity="writing", seconds=120),  # last week
        TimeSpent(user_id=brian.id, day=date(2026, 10, 1), activity="dojo", seconds=50),  # long ago
    ])
    db.commit()
    t = client.get("/api/bilan").json()["time"]
    assert t["since"] == "2026-10-01"
    assert t["week"] == "2026-11-30"
    assert len(t["days"]) == 30 and t["days"][-1] == {"day": "2026-12-05", "total": 600, "by": {"session": 600}}
    assert t["this_week"]["session"] == 600 and t["this_week"]["story"] == 300 and t["this_week"]["writing"] == 0
    assert t["last_week"]["writing"] == 120 and t["last_week"]["dojo"] == 0
    assert t["activities"][0] == "session" and t["activities"][-1] == "other"
    export = json.loads(client.get("/api/bilan/export").content)
    assert export["time"]["days"][-1]["total"] == 600
    assert "time" in export["legend"]


def test_needs_a_signed_in_user(client):
    r = client.post("/api/time", json={"entries": [{"day": "2026-12-05", "activity": "session", "seconds": 5}]})
    assert r.status_code == 401

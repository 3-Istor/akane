"""Traces de la boucle de nuit: the digest served and the plan saved kept with the instructions version and model,
the 90-day purge, each plan's outcome, and the admin evaluation and export."""
import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from app.models import AnswerLog, Card, DayLog, NightPlan, NightTrace, Profile, ReviewLog, Story, StoryRead
from app.services import night, night_traces
from app.test_night import (  # noqa: F401 (fixtures)
    DAY, MORNING, NIGHT, a_plan, choose, mcp, mcp_on, set_now, setup, sign_in, signer, world,
)

VERSION = "2026-12-03.1"
VALUES = Path(__file__).resolve().parents[2] / "deploy" / "values-akane-nuit.yaml"


@pytest.fixture(autouse=True)
def fresh_purge(monkeypatch):
    monkeypatch.setattr(night_traces, "_last_purge", None)


def save(db, world, now=NIGHT, version=VERSION, model="claude-sonnet-5-5", **changes):
    return night_traces.saved_plan(db, world["aiko"].id, a_plan(world, **changes), now, version, model)


# ------------------------------------------------------------------ capture through the MCP tools

def test_the_digest_served_and_the_plan_saved_are_traced(mcp, db, world):
    _, tool = mcp
    aiko = world["aiko"]
    choose(db, aiko)
    is_error, served = tool("akane__get_learner_digest", {"user_id": aiko.id})
    assert not is_error
    trace = db.query(NightTrace).one()
    assert trace.digest == json.loads(served) and trace.plan is None and trace.day == DAY

    plan = a_plan(world).model_dump()
    is_error, text = tool("akane__save_plan", {"user_id": aiko.id, "plan": plan, "prompt_version": VERSION,
                                        "model": "claude-sonnet-5-5"})
    assert not is_error, text
    db.expire_all()
    trace = db.query(NightTrace).one()
    stored = db.query(NightPlan).one()
    assert trace.plan_id == stored.id and trace.plan == plan
    assert (trace.prompt_version, trace.model) == (VERSION, "claude-sonnet-5-5")
    assert trace.est_tokens == stored.est_tokens == json.loads(text)["est_tokens"]


def test_save_plan_without_a_version_still_works(mcp, db, world):
    """The previous instructions never pass prompt_version: the plan is saved, its version is unknown."""
    _, tool = mcp
    choose(db, world["aiko"])
    is_error, _ = tool("akane__save_plan", {"user_id": world["aiko"].id, "plan": a_plan(world).model_dump()})
    assert not is_error
    trace = db.query(NightTrace).one()
    assert trace.prompt_version is None and trace.digest is None and trace.plan_id is not None


def test_save_plan_refuses_a_malformed_version(mcp, db, world):
    _, tool = mcp
    choose(db, world["aiko"])
    for bad in ("v" * 41, "<b>1</b>", "", "2026 12 03"):
        is_error, _ = tool("akane__save_plan", {"user_id": world["aiko"].id, "plan": a_plan(world).model_dump(),
                                         "prompt_version": bad})
        assert is_error
    assert db.query(NightPlan).count() == 0 and db.query(NightTrace).count() == 0


def test_save_plan_schema_names_the_version(mcp):
    call, _ = mcp
    tools = {t["name"]: t for t in call("tools/list").json()["result"]["tools"]}
    props = tools["akane__save_plan"]["inputSchema"]["properties"]
    assert "prompt_version" in props and "model" in props
    assert "prompt_version" not in tools["akane__save_plan"]["inputSchema"].get("required", [])


def test_a_second_plan_without_a_new_digest_gets_its_own_trace(db, world):
    choose(db, world["aiko"])
    night_traces.served_digest(db, world["aiko"].id, NIGHT)
    save(db, world)
    save(db, world, now=NIGHT + timedelta(minutes=2), message_fr="Autre.")
    first, second = db.query(NightTrace).order_by(NightTrace.id).all()
    assert first.digest == second.digest and first.plan_id == second.plan_id
    assert first.plan["message_fr"] != second.plan["message_fr"] == "Autre."
    traces = night_traces.export(db, NIGHT)["traces"]
    assert [t["superseded"] for t in traces] == [True, False]
    assert traces[0]["outcome"] is None and traces[1]["outcome"] is not None


def test_traces_older_than_ninety_days_are_purged(db, world):
    choose(db, world["aiko"])
    old = NightTrace(user_id=world["aiko"].id, day=date(2026, 8, 1), digest={}, created_at=NIGHT - timedelta(days=91))
    kept = NightTrace(user_id=world["aiko"].id, day=date(2026, 9, 5), digest={}, created_at=NIGHT - timedelta(days=89))
    db.add_all([old, kept])
    db.commit()
    night_traces.served_digest(db, world["aiko"].id, NIGHT)
    assert [t.day for t in db.query(NightTrace).order_by(NightTrace.id)] == [date(2026, 9, 5), DAY]


def test_a_trace_holds_no_name_and_no_text_users_wrote(db, world):
    from app.models import ExpeditionLog, Idea, Message

    aiko = world["aiko"]
    db.add_all([Profile(user_id=aiko.id, nickname="Aikochan"), Message(user_id=aiko.id, body="secret place"),
                Idea(user_id=aiko.id, body="secret idea"), ExpeditionLog(user_id=aiko.id, words=[], note="secret log")])
    db.commit()
    choose(db, aiko)
    night_traces.served_digest(db, aiko.id, NIGHT)
    save(db, world)
    text = json.dumps(night_traces.export(db, NIGHT), default=str)
    for secret in ("Aiko", "secret"):
        assert secret not in text


# ------------------------------------------------------------------ outcomes

def review(db, user, item, rating, at):
    card = db.query(Card).filter_by(user_id=user.id, item_id=item.id).one()
    db.add(ReviewLog(user_id=user.id, card_id=card.id, rating=rating, reviewed_at=at, stability_after=3.0,
                     due_after=at + timedelta(days=2), state_before=2))


def wrong(db, user, item, at):
    card = db.query(Card).filter_by(user_id=user.id, item_id=item.id).one()
    db.add(AnswerLog(user_id=user.id, card_id=card.id, item_id=item.id, kind="reading", typed="x", normalized="x",
                     verdict="wrong", created_at=at))


@pytest.fixture
def followed_plan(db, world):
    """Aiko's plan for 3 December on w1 and w2, the session done; w1 passed, w2 failed, w3 (not in focus) passed
    then failed (only its first review counts), w4 failed; two wrong readings of w1 before, one after; the story read."""
    w, aiko = world["words"], world["aiko"]
    choose(db, aiko)
    save(db, world, focus_item_ids=[w[0].id, w[1].id])
    for item, rating, hour in ((w[0], 3, 8), (w[1], 1, 8), (w[2], 3, 8), (w[2], 1, 9), (w[3], 1, 8)):
        review(db, aiko, item, rating, MORNING + timedelta(hours=hour - 8))
    wrong(db, aiko, w[0], NIGHT - timedelta(days=2))
    wrong(db, aiko, w[0], NIGHT - timedelta(days=1))
    wrong(db, aiko, w[0], MORNING + timedelta(days=1))
    wrong(db, aiko, w[0], NIGHT - timedelta(days=9))  # before the window: not counted
    db.add(DayLog(user_id=aiko.id, day=DAY))
    story = db.query(Story).filter_by(slug="ramen").one()
    db.add(StoryRead(user_id=aiko.id, story_id=story.id, finished_at=MORNING + timedelta(hours=1)))
    db.commit()
    return db.query(NightPlan).one()


def test_outcome_of_a_followed_plan(db, followed_plan):
    out = night_traces.outcome(db, followed_plan, MORNING + timedelta(days=4))
    assert out == {
        "complete": True, "followed": True, "seen": False, "session_done": True,
        "focus": {"n": 2, "ok": 1, "rate": 0.5}, "others": {"n": 2, "ok": 1, "rate": 0.5},
        "wrong_before": 2, "wrong_after": 1, "story": {"slug": "ramen", "read": True},
    }


def test_outcome_is_incomplete_during_its_window(db, followed_plan):
    out = night_traces.outcome(db, followed_plan, MORNING + timedelta(days=1))
    assert out["complete"] is False and out["followed"] is True
    assert night_traces.outcome(db, followed_plan, MORNING)["followed"] is None  # its day is not over


def test_outcome_of_an_ignored_plan_without_a_story(db, world):
    choose(db, world["aiko"])
    save(db, world, story_slug=None, blocks=["focus_reviews"])
    out = night_traces.outcome(db, db.query(NightPlan).one(), MORNING + timedelta(days=5))
    assert out["followed"] is False and out["story"] is None
    assert out["focus"] == {"n": 0, "ok": 0, "rate": None}


# ------------------------------------------------------------------ the admin endpoints

def test_eval_groups_outcomes_by_version(client, db, world, followed_plan):
    # An older plan saved before traces existed: its version is unknown.
    db.add(NightPlan(user_id=world["aiko"].id, day=DAY - timedelta(days=1), focus_item_ids=[],
                     blocks=["focus_reviews"], message_fr="m", message_en="m", rationale="", est_tokens=3000,
                     created_at=NIGHT, updated_at=NIGHT))
    db.commit()
    set_now(MORNING + timedelta(days=4))
    sign_in(client, db, "u1")
    r = client.get("/api/admin/night/eval")
    assert r.status_code == 200
    body = r.json()
    assert body["outcome_days"] == night_traces.OUTCOME_DAYS
    versions = {v["prompt_version"]: v for v in body["versions"]}
    assert set(versions) == {VERSION, "?"}
    v = versions[VERSION]
    assert (v["plans"], v["complete"], v["followed"], v["followed_rate"]) == (1, 1, 1, 1.0)
    assert (v["focus_n"], v["focus_ok"], v["others_n"], v["others_ok"]) == (2, 1, 2, 1)
    assert (v["story_planned"], v["story_read"], v["wrong_before"], v["wrong_after"]) == (1, 1, 2, 1)
    assert versions["?"]["followed"] == 0
    rows = body["plans"]
    assert [r["day"] for r in rows] == ["2026-12-03", "2026-12-02"]
    assert rows[0]["model"] == "claude-sonnet-5-5" and rows[0]["name"] == "Aiko" and rows[0]["focus_count"] == 2


def test_eval_leaves_out_todays_plan_and_respects_since(client, db, world, followed_plan):
    set_now(MORNING)
    sign_in(client, db, "u1")
    assert client.get("/api/admin/night/eval").json()["plans"] == []
    set_now(MORNING + timedelta(days=2))
    body = client.get("/api/admin/night/eval", params={"since": "2026-12-04"}).json()
    assert body["plans"] == [] and body["since"] == "2026-12-04"
    rows = client.get("/api/admin/night/eval").json()["plans"]
    assert len(rows) == 1 and rows[0]["complete"] is False


def test_traces_export(client, db, world, followed_plan):
    night_traces.served_digest(db, world["aiko"].id, NIGHT + timedelta(days=1))  # a digest with no plan after it
    set_now(MORNING + timedelta(days=4))
    sign_in(client, db, "u1")
    r = client.get("/api/admin/night/traces", params={"since": "2026-12-01"})
    assert r.status_code == 200
    body = r.json()
    assert body["retention_days"] == 90 and body["truncated"] is False
    first, second = body["traces"]
    assert first["prompt_version"] == VERSION and first["plan"]["story_slug"] == "ramen"
    assert first["outcome"]["focus"] == {"n": 2, "ok": 1, "rate": 0.5}
    assert first["digest"] is None  # saved without a digest served first
    assert second["plan"] is None and second["outcome"] is None and second["digest"]["day"] == "2026-12-04"
    assert "Aiko" not in r.text


def test_traces_default_to_seven_days(client, db, world, followed_plan):
    set_now(MORNING + timedelta(days=8))
    sign_in(client, db, "u1")
    assert client.get("/api/admin/night/traces").json()["traces"] == []
    set_now(MORNING + timedelta(days=6))
    assert len(client.get("/api/admin/night/traces").json()["traces"]) == 1


def test_eval_and_traces_need_a_signed_in_user(client):
    assert client.get("/api/admin/night/eval").status_code == 401
    assert client.get("/api/admin/night/traces").status_code == 401


def test_eval_and_traces_are_admin_only_and_check_since(client, db, world):
    sign_in(client, db, "u2")
    assert client.get("/api/admin/night/eval").status_code == 403
    assert client.get("/api/admin/night/traces").status_code == 403
    sign_in(client, db, "u1")
    assert client.get("/api/admin/night/eval", params={"since": "2026-01-01"}).status_code == 422
    assert client.get("/api/admin/night/traces", params={"since": "pas une date"}).status_code == 422
    assert client.get("/api/admin/night/traces", params={"since": "2026-09-10"}).status_code == 200


# ------------------------------------------------------------------ the agent's instructions

@pytest.mark.skipif(not VALUES.exists(), reason="deploy/ is not in the backend image")
def test_the_agent_instructions_carry_a_version_and_pass_it():
    from app import mcp_server

    instructions = VALUES.read_text().split("  instructions: |", 1)[1].split("\n  output:", 1)[0]
    found = re.findall(r"Version des consignes : (\S+)", instructions)
    assert len(found) == 1 and re.match(mcp_server.PROMPT_VERSION, found[0])
    assert "prompt_version" in instructions and "model" in instructions

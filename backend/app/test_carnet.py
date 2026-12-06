"""Le carnet de Kon and Le petit plus de Kon: findings checked and counted by the server (refused when an item lacks
its flag), backward compatibility, the carnet's view, "Ça ne me parle pas", the weekly review export, and the petit
plus that never writes a review nor moves a card."""
import json
from datetime import date, timedelta

import pytest

from app.models import AnswerLog, Card, DayLog, Event, NightPlan, ReviewLog, Story, StoryRead
from app.schemas.night import ITEM_CODES, FindingIn, PlanIn
from app.services import bilan, carnet, kon_extra, night, night_traces
from app.test_night import (  # noqa: F401 (fixtures)
    DAY, MORNING, NIGHT, a_plan, choose, mcp, mcp_on, set_now, setup, sign_in, signer, world,
)


@pytest.fixture(autouse=True)
def fresh_purge(monkeypatch):
    monkeypatch.setattr(night_traces, "_last_purge", None)


def card_of(db, user, item, kind="meaning"):
    return db.query(Card).filter_by(user_id=user.id, item_id=item.id, kind=kind).one()


def make_leech(db, user, item):
    """Five reviews, four of them "again" in review state: three lapses or more, a leech in Mon bilan."""
    card = card_of(db, user, item)
    for k in range(5):
        at = NIGHT - timedelta(days=10 - k)
        db.add(ReviewLog(user_id=user.id, card_id=card.id, rating=3 if k == 0 else 1, reviewed_at=at,
                         stability_after=1.0, due_after=at + timedelta(days=1), state_before=2))
    db.commit()


def make_confused(db, user, item, other, n=2, confident=None):
    card = card_of(db, user, item)
    for k in range(n):
        db.add(AnswerLog(user_id=user.id, card_id=card.id, item_id=item.id, kind="reading", typed=other.reading,
                         normalized=other.reading, verdict="wrong", confused_with_item_id=other.id,
                         confident=confident, created_at=NIGHT - timedelta(days=2, hours=k)))
    db.commit()


@pytest.fixture
def flagged(db, world):
    """Aiko chosen; 語1 a leech, 語2 confused with 語3 twice (once while sure: golden). 語2 and 語3 are written
    語二 and 語三 here: a claim carries no digit, and may cite its own words."""
    w, aiko = world["words"], world["aiko"]
    w[1].jp, w[2].jp = "語二", "語三"
    choose(db, aiko)
    make_leech(db, aiko, w[0])
    make_confused(db, aiko, w[1], w[2], n=1)
    make_confused(db, aiko, w[1], w[2], n=1, confident=True)
    return world


def finding(code, ids, fr="Ce mot t'échappe encore, je l'ai mis en tête.", en="This word still slips, it comes first.",
            **more):
    return {"code": code, "item_ids": ids, "claim_fr": fr, "claim_en": en, **more}


def plan_with(world, findings, **changes):
    return a_plan(world, findings=[FindingIn(**f) for f in findings], **changes)


def save(db, world, findings, now=NIGHT, **changes):
    return night_traces.saved_plan(db, world["aiko"].id, plan_with(world, findings, **changes), now, "2026-12-05.1",
                                   "claude-sonnet-5-5")


# ------------------------------------------------------------------ findings: checked and counted by the server

def test_the_codes_are_mon_bilans_tags():
    assert ITEM_CODES == bilan.TAGS


def test_findings_are_stored_with_the_servers_numbers(db, flagged):
    w = flagged["words"]
    result = save(db, flagged, [finding("leech", [w[0].id]), finding("confused", [w[1].id]),
                                finding("golden", [w[1].id], fr="Tu étais sûr de toi sur 語二.")])
    assert result["findings"] == 3
    stored = db.query(NightPlan).one().findings
    leech, confused, golden = stored
    assert leech["items"][0] == {"id": w[0].id, "slug": "w1", "jp": "語1", "reading": "ご1", "lapses": 4, "again": 4}
    assert confused["items"][0]["wrong"] == 2
    assert [o["jp"] for o in confused["items"][0]["with"]] == ["語三"]
    assert golden["items"][0]["n"] == 1 and golden["claim_fr"] == "Tu étais sûr de toi sur 語二."


def test_a_finding_on_an_item_without_its_flag_refuses_the_plan(db, flagged):
    w = flagged["words"]
    with pytest.raises(night.PlanRejected) as error:
        save(db, flagged, [finding("leech", [w[3].id])])
    message = str(error.value)
    assert "do not carry the flag leech" in message and f"items that do now: [{w[0].id}]" in message
    assert db.query(NightPlan).count() == 0
    with pytest.raises(night.PlanRejected, match="unknown item ids"):
        save(db, flagged, [finding("slow", [99999])])


@pytest.mark.parametrize("changes, message", [
    ({"code": "lazy"}, "unknown finding code"),
    ({"claim_fr": "Tu as fait 4 erreurs."}, "no number"),
    ({"claim_en": "Four out of ９."}, "no number"),
    ({"item_ids": []}, "names 1 to 4 item ids"),
    ({"family": "days"}, "only a weak_family"),
    ({"code": "weak_family"}, "names its family"),
    ({"item_ids": [1, 2, 3, 4, 5]}, "at most 4"),
])
def test_finding_shapes_are_strict(changes, message):
    with pytest.raises(ValueError, match=message):
        FindingIn(**{**finding("leech", [1]), **changes})


def test_at_most_three_distinct_findings(world):
    f = finding("leech", [1])
    with pytest.raises(ValueError, match="at most 3"):
        plan_with(world, [f, finding("leech", [2]), finding("leech", [3]), finding("leech", [4])])
    with pytest.raises(ValueError, match="must not repeat"):
        plan_with(world, [f, f])


def test_a_claim_cites_only_its_own_words(db, flagged):
    w = flagged["words"]
    ok = finding("confused", [w[1].id], fr="語二 et 語三 se ressemblent, je les mets côte à côte.")
    save(db, flagged, [ok])  # the look-alike is one of the finding's words
    with pytest.raises(night.PlanRejected, match="cites Japanese that is not one of its words: 漢字"):
        save(db, flagged, [finding("leech", [w[0].id], fr="Le 漢字 de ce mot t'échappe.")])


def test_weak_family_must_be_weak_in_mon_bilan(db, flagged):
    with pytest.raises(night.PlanRejected, match="is not a weak family in Mon bilan"):
        save(db, flagged, [finding("weak_family", [], family="days")])


def test_a_plan_without_findings_still_works(db, flagged, client):
    """Instructions before 2026-12-05.1 send no findings: the plan is saved as before."""
    result = night_traces.saved_plan(db, flagged["aiko"].id, a_plan(flagged), NIGHT, "2026-12-03.1", None)
    assert result["saved"] is True and result["findings"] == 0
    assert db.query(NightPlan).one().findings is None
    set_now(MORNING)
    sign_in(client, db, "u2")
    body = client.get("/api/carnet").json()
    assert body["today"]["findings"] == [] and "no_findings" in body["unknowns"]


def test_mcp_save_plan_with_findings_and_a_refusal(mcp, db, flagged):
    _, tool = mcp
    w = flagged["words"]
    plan = {**a_plan(flagged).model_dump(), "findings": [finding("leech", [w[0].id])]}
    is_error, text = tool("akane__save_plan", {"user_id": flagged["aiko"].id, "plan": plan, "prompt_version": "2026-12-05.1"})
    assert not is_error and json.loads(text)["findings"] == 1
    plan["findings"] = [finding("leech", [w[4].id])]
    is_error, text = tool("akane__save_plan", {"user_id": flagged["aiko"].id, "plan": plan})
    assert is_error and "Plan rejected" in text and "do not carry the flag leech" in text


def test_digest_names_slow_and_golden_items(db, flagged):
    d = night.digest(db, flagged["aiko"].id, NIGHT)
    assert d["bilan"]["golden"] == [flagged["words"][1].id]
    assert d["bilan"]["slow"] == [] and d["extra"] is None


# ------------------------------------------------------------------ the carnet

@pytest.fixture
def carnet_day(db, flagged, client):
    """Yesterday's plan (2 December) followed, today's (3 December) with two findings; Aiko signed in, the morning."""
    w, aiko = flagged["words"], flagged["aiko"]
    save(db, flagged, [finding("leech", [w[0].id])], now=NIGHT - timedelta(days=1),
         focus_item_ids=[w[0].id, w[1].id])
    db.add(DayLog(user_id=aiko.id, day=DAY - timedelta(days=1)))
    db.commit()
    save(db, flagged, [finding("leech", [w[0].id]), finding("confused", [w[1].id])],
         focus_item_ids=[w[0].id, w[4].id, w[8].id])
    set_now(MORNING)
    sign_in(client, db, "u2")
    return flagged


def test_the_carnet_shows_findings_focus_yesterday_and_history(client, carnet_day):
    w = carnet_day["words"]
    body = client.get("/api/carnet", headers={"Accept-Language": "en"}).json()
    today = body["today"]
    assert today["day"] == "2026-12-03"
    leech, confused = today["findings"]
    assert leech["claim"] == "This word still slips, it comes first."
    assert leech["items"][0]["lapses"] == 4 and leech["items"][0]["meaning"] == "e1"
    assert confused["items"][0]["with"][0]["jp"] == "語三" and confused["disagreed"] is False
    assert [(f["jp"], f["state"]) for f in today["focus"]] == [("語1", "due"), ("語5", "later"), ("語9", "new")]
    assert body["yesterday"]["day"] == "2026-12-02" and body["yesterday"]["focus_count"] == 2
    assert body["history"][0]["day"] == "2026-12-02" and body["history"][0]["findings"][0]["words"] == ["語1"]
    assert body["recurring"] == [{"code": "leech", "label": "語1", "slug": "w1", "n": 2, "last": "2026-12-03",
                                  "today": True}]
    assert body["unknowns"] == ["outside", "few_reviews", "once_a_night"]
    assert body["extra"] == {"answered_today": 0}


def test_the_carnet_without_a_plan_or_not_chosen(client, db, world):
    sign_in(client, db, "u2")
    assert client.get("/api/carnet").json()["selected"] is False
    choose(db, world["aiko"])
    body = client.get("/api/carnet").json()
    assert body["today"] is None and "no_plan" in body["unknowns"]


def test_the_carnet_is_behind_its_switch(client, db, world):
    sign_in(client, db, "u2")
    client.patch("/api/me/settings", json={"flags": {"kon_notebook": False}})
    assert client.get("/api/carnet").status_code == 403
    assert client.post("/api/carnet/disagree", json={"day": "2026-12-03", "index": 0}).status_code == 403


def test_disagree_is_kept_once_and_reaches_the_weekly_review(client, db, carnet_day):
    r = client.post("/api/carnet/disagree", json={"day": "2026-12-03", "index": 1})
    assert r.status_code == 200 and r.json()["disagreed"] is True
    client.post("/api/carnet/disagree", json={"day": "2026-12-03", "index": 1})
    events = db.query(Event).filter_by(name="night_finding_disagree").all()
    assert len(events) == 1 and events[0].props["code"] == "confused"
    assert client.get("/api/carnet").json()["today"]["findings"][1]["disagreed"] is True
    assert client.post("/api/carnet/disagree", json={"day": "2026-12-03", "index": 5}).status_code == 404
    assert client.post("/api/carnet/disagree", json={"day": "2026-11-01", "index": 0}).status_code == 404
    # The client may not write it itself.
    assert client.post("/api/events", json={"events": [{"name": "night_finding_disagree"}]}).status_code == 422
    export = night_traces.export(db, MORNING, date(2026, 12, 1))
    today = [t for t in export["traces"] if t["day"] == DAY and not t["superseded"]][-1]
    assert today["feedback"] == {"findings": 2, "disagree": [{"index": 1, "code": "confused"}],
                                 "extra": {"n": 0, "ok": 0}}
    later = MORNING + timedelta(days=5)
    version = night_traces.evaluation(db, later, date(2026, 12, 1))["versions"][0]
    assert version["findings"] == 3 and version["disagree"] == 1


# ------------------------------------------------------------------ le petit plus

def test_petit_plus_waits_for_the_session(client, carnet_day):
    body = client.get("/api/kon-extra").json()
    assert body["available"] is False and body["reason"] == "session"


@pytest.fixture
def extra_day(db, carnet_day):
    db.add(DayLog(user_id=carnet_day["aiko"].id, day=DAY))
    db.commit()
    return carnet_day


def test_petit_plus_never_writes_a_review_nor_moves_a_card(client, db, extra_day):
    aiko = extra_day["aiko"]
    before_cards = [(c.id, c.due, c.stability, c.state, c.last_review) for c in
                    db.query(Card).filter_by(user_id=aiko.id).order_by(Card.id)]
    before_logs = db.query(ReviewLog).count()
    body = client.get("/api/kon-extra").json()
    assert body["available"] is True and 8 <= len(body["items"]) <= 12
    assert {i["form"] for i in body["items"]} == {"reading", "meaning", "listen"}
    assert [w["jp"] for w in body["words"]] == ["語1", "語二", "語三", "語5"]
    assert body["words"][0]["due"] is not None
    ok = wrong = 0
    for item in body["items"]:
        if item["form"] == "reading":
            r = client.post("/api/kon-extra/answers", json={"key": item["key"], "answer": "ご1"
                                                            if item["item_id"] == extra_day["words"][0].id else "ちがう"})
        else:
            # Choices naming a word carry an opaque value: the item's id does not give the answer away.
            assert str(item["item_id"]) not in {c["value"] for c in item["choices"]}
            given = kon_extra._token(f"{aiko.id}:{MORNING.date().isoformat()}", item["key"], item["item_id"])
            assert given in {c["value"] for c in item["choices"]}
            r = client.post("/api/kon-extra/answers", json={"key": item["key"], "answer": given})
        assert r.status_code == 200
        ok += r.json()["ok"]
        wrong += not r.json()["ok"]
    assert ok and wrong
    assert db.query(ReviewLog).count() == before_logs
    db.expire_all()
    after_cards = [(c.id, c.due, c.stability, c.state, c.last_review) for c in
                   db.query(Card).filter_by(user_id=aiko.id).order_by(Card.id)]
    assert after_cards == before_cards
    answers = db.query(Event).filter_by(name="kon_extra_answer").all()
    assert len(answers) == len(body["items"]) and all(e.props["item"] for e in answers)
    # The next night knows the practice happened.
    extra = night.digest(db, aiko.id, MORNING + timedelta(hours=16))["extra"]
    assert extra["n"] == len(body["items"]) and extra["ok"] == ok
    assert client.get("/api/night-plan").json()["extra_answers_today"] == len(body["items"])


def test_petit_plus_refuses_unknown_items_and_too_many(client, db, extra_day, monkeypatch):
    from app.services import kon_extra

    assert client.post("/api/kon-extra/answers", json={"key": "reading:99999", "answer": "x"}).status_code == 404
    assert client.post("/api/kon-extra/answers", json={"key": "bad", "answer": "x"}).status_code == 422
    monkeypatch.setattr(kon_extra, "MAX_ANSWERS_A_DAY", 1)
    key = client.get("/api/kon-extra").json()["items"][0]["key"]
    assert client.post("/api/kon-extra/answers", json={"key": key, "answer": "x"}).status_code == 200
    assert client.post("/api/kon-extra/answers", json={"key": key, "answer": "x"}).status_code == 429


def test_petit_plus_respects_its_switch_and_the_night_opt_out(client, db, extra_day):
    client.patch("/api/me/settings", json={"flags": {"night_plan": False}})
    assert client.get("/api/kon-extra").status_code == 403
    client.patch("/api/me/settings", json={"flags": {"night_plan": True, "kon_extra": False}})
    assert client.get("/api/kon-extra").status_code == 403
    assert client.get("/api/night-plan").json()["extra_answers_today"] is None


def test_petit_plus_asks_a_sentence_of_a_story_already_read(client, db, extra_day):
    aiko = extra_day["aiko"]
    story = db.query(Story).filter_by(slug="ramen").one()
    story.segments = [{"t": "朝"}, {"t": "語1", "s": "w1"}, {"t": "を"}, {"t": "食べる", "s": "w2"}, {"t": "。"},
                      {"t": "夜"}, {"t": "。"}]
    db.add(StoryRead(user_id=aiko.id, story_id=story.id, finished_at=NIGHT))
    db.commit()
    items = client.get("/api/kon-extra").json()["items"]
    sentence = next(i for i in items if i["form"] == "sentence")
    assert sentence["item_id"] == extra_day["words"][0].id
    assert [s["t"] for s in sentence["prompt"]["segments"] if s["hit"]] == ["語1"]
    assert "夜" not in "".join(s["t"] for s in sentence["prompt"]["segments"])


def test_findings_count_on_the_home_card(client, carnet_day):
    assert client.get("/api/night-plan").json()["plan"]["findings"] == 2

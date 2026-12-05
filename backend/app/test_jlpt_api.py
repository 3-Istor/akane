"""JLPT endpoints: the adaptive test, the overview, drills, and who sees what."""
from datetime import datetime, timedelta, timezone

import pytest

from app.content.jlpt import bank_by_id, listening_by_id
from app.models import Card, Event, Item, JlptAttempt, JlptResponse
from app.services import jlpt_cat as cat

NOW = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)
clock = {"now": NOW}


@pytest.fixture(autouse=True)
def fixed_now():
    from app.main import app
    from app.services.clock import get_now

    clock["now"] = NOW
    app.dependency_overrides[get_now] = lambda: clock["now"]
    yield


def sign_in(client, sub):
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {"sub": sub, "given_name": sub}
    client.get("/api/me")


def right(item):
    return bank_by_id()[item["id"]].answer


def wrong(item):
    return (right(item) + 1) % 4


def run_test(client, decide=lambda item: True):
    """Answers until the end; decide(item) -> True for a right answer, False wrong, None 'I don't know'."""
    r = client.post("/api/jlpt/tests")
    assert r.status_code == 200
    data = r.json()
    attempt = data["id"]
    item = data["item"]
    asked = []
    while item is not None:
        asked.append(item)
        verdict = decide(item)
        choice = None if verdict is None else right(item) if verdict else wrong(item)
        r = client.post(f"/api/jlpt/tests/{attempt}/answer", json={"item_id": item["id"], "choice": choice})
        assert r.status_code == 200, r.text
        data = r.json()
        item = data["item"]
    return attempt, asked, data


def test_overview_is_empty_before_any_test(client):
    sign_in(client, "u1")
    r = client.get("/api/jlpt")
    assert r.status_code == 200
    data = r.json()
    assert data["last"] is None
    assert data["history"] == []
    assert data["in_progress"] is None
    assert data["next_test_at"] is None
    assert data["weakest"] is None
    assert data["bank"]["N5"] > 0 and data["bank"]["N3"] > 0


def test_a_test_starts_with_an_easy_item_and_never_sends_the_answer(client):
    sign_in(client, "u1")
    data = client.post("/api/jlpt/tests").json()
    item = data["item"]
    assert item["level"] == "N5"
    assert len(item["options"]) == 4
    assert all(isinstance(o, str) for o in item["options"])
    assert "ok" not in str(item) and "explanation" not in str(item) and "answer" not in item
    assert data["answered"] == 0
    assert data["min_items"] == cat.MIN_ITEMS and data["max_items"] == cat.MAX_ITEMS


def test_starting_again_resumes_the_test_in_progress(client):
    sign_in(client, "u1")
    first = client.post("/api/jlpt/tests").json()
    again = client.post("/api/jlpt/tests").json()
    assert again["id"] == first["id"]
    assert again["item"]["id"] == first["item"]["id"]
    assert client.get("/api/jlpt").json()["in_progress"] == {"id": first["id"], "answered": 0}


def test_an_answer_to_another_item_or_out_of_range_is_refused(client, db):
    sign_in(client, "u1")
    data = client.post("/api/jlpt/tests").json()
    other = next(i for i in bank_by_id() if i != data["item"]["id"])
    r = client.post(f"/api/jlpt/tests/{data['id']}/answer", json={"item_id": other, "choice": 0})
    assert r.status_code == 409
    r = client.post(f"/api/jlpt/tests/{data['id']}/answer", json={"item_id": data["item"]["id"], "choice": 4})
    assert r.status_code == 422
    assert db.query(JlptResponse).count() == 0


def test_a_whole_test_gives_an_estimate_per_section_with_its_uncertainty(client, db):
    sign_in(client, "u1")
    attempt, asked, last = run_test(client, lambda item: item["level"] == "N5")
    assert cat.MIN_ITEMS <= len(asked) <= cat.MAX_ITEMS
    assert len({i["id"] for i in asked}) == len(asked)
    result = last["result"]
    assert result["overall"]["n"] == len(asked)
    assert result["overall"]["se"] > 0
    assert result["overall"]["levels"]["N5"]["status"] in ("solid", "in_progress")
    assert result["overall"]["levels"]["N3"]["status"] == "not_yet"
    for section in ("vocab", "grammar", "reading"):
        assert result["sections"][section] is not None
    assert result["sections"]["listening"] is None

    row = db.get(JlptAttempt, attempt)
    assert row.finished_at is not None and row.pending_item is None

    overview = client.get("/api/jlpt").json()
    assert overview["last"]["id"] == attempt
    assert len(overview["history"]) == 1
    assert overview["in_progress"] is None
    assert overview["next_test_at"].startswith((NOW + timedelta(days=14)).date().isoformat())


def test_right_answers_estimate_higher_than_wrong_ones(client):
    sign_in(client, "strong")
    _, _, strong = run_test(client, lambda item: True)
    sign_in(client, "weak")
    _, _, weak = run_test(client, lambda item: None)
    assert strong["result"]["overall"]["theta"] > weak["result"]["overall"]["theta"]
    assert weak["result"]["overall"]["reached"] == "pre_n5"
    assert strong["result"]["overall"]["levels"]["N5"]["status"] == "solid"


def test_a_finished_test_refuses_answers_and_shows_the_corrections(client):
    sign_in(client, "u1")
    attempt, asked, _ = run_test(client, lambda item: item["section"] != "grammar")
    unasked = next(i for i in bank_by_id() if i not in {a["id"] for a in asked})
    r = client.post(f"/api/jlpt/tests/{attempt}/answer", json={"item_id": unasked, "choice": 0})
    assert r.status_code == 409
    data = client.get(f"/api/jlpt/tests/{attempt}").json()
    assert data["item"] is None
    assert len(data["answers"]) == len(asked)
    first = data["answers"][0]
    assert first["answer"] == bank_by_id()[first["item"]["id"]].answer
    assert first["explanation_fr"]
    assert client.get("/api/jlpt").json()["weakest"] == "grammar"


def test_a_double_tap_records_one_answer_and_gets_the_same_next_question(client, db):
    sign_in(client, "u1")
    data = client.post("/api/jlpt/tests").json()
    first = data["item"]
    url = f"/api/jlpt/tests/{data['id']}/answer"
    one = client.post(url, json={"item_id": first["id"], "choice": right(first)})
    two = client.post(url, json={"item_id": first["id"], "choice": wrong(first)})
    assert one.status_code == two.status_code == 200
    assert one.json()["item"]["id"] == two.json()["item"]["id"]
    assert two.json()["answered"] == 1
    rows = db.query(JlptResponse).filter_by(attempt_id=data["id"]).all()
    assert [(r.item_id, r.correct) for r in rows] == [(first["id"], True)]  # the first answer stands


def test_the_last_answer_sent_twice_finishes_the_test_once(client, db):
    sign_in(client, "u1")
    attempt, asked, last = run_test(client)
    again = client.post(f"/api/jlpt/tests/{attempt}/answer", json={"item_id": asked[-1]["id"], "choice": 0})
    assert again.status_code == 200
    assert again.json()["result"] == last["result"]
    assert db.query(JlptResponse).filter_by(attempt_id=attempt).count() == len(asked)
    assert db.query(Event).filter_by(name="jlpt_test").count() == 2  # start and done, once each


def test_two_taps_racing_past_the_checks_still_record_one_answer(client, db, monkeypatch):
    """Without the row lock (SQLite), both taps can pass the checks: the unique index stops the second one."""
    from app.services import jlpt as service

    sign_in(client, "u1")
    data = client.post("/api/jlpt/tests").json()
    first = data["item"]["id"]
    url = f"/api/jlpt/tests/{data['id']}/answer"
    after_one = client.post(url, json={"item_id": first, "choice": 0}).json()
    # The second tap as it would have seen the test: question still pending, not yet answered.
    monkeypatch.setattr(service, "_answered", lambda *args: False)
    attempt = db.get(JlptAttempt, data["id"])
    attempt.pending_item = first
    db.commit()
    r = client.post(url, json={"item_id": first, "choice": 1})
    assert r.status_code == 200
    assert r.json()["answered"] == 1
    assert db.query(JlptResponse).filter_by(attempt_id=data["id"]).count() == 1
    assert after_one["answered"] == 1


def test_the_database_refuses_a_second_answer_to_the_same_item(client, db):
    from sqlalchemy.exc import IntegrityError

    sign_in(client, "u1")
    data = client.post("/api/jlpt/tests").json()
    client.post(f"/api/jlpt/tests/{data['id']}/answer", json={"item_id": data["item"]["id"], "choice": 0})
    row = db.query(JlptResponse).filter_by(attempt_id=data["id"]).one()
    db.add(JlptResponse(user_id=row.user_id, attempt_id=row.attempt_id, mode="test", item_id=row.item_id,
                        level=row.level, section=row.section, b=row.b, choice=1, correct=False, created_at=NOW))
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()


def test_explanations_follow_the_language(client):
    sign_in(client, "u1")
    attempt, _, _ = run_test(client)
    data = client.get(f"/api/jlpt/tests/{attempt}", headers={"Accept-Language": "en"}).json()
    item = bank_by_id()[data["answers"][0]["item"]["id"]]
    assert data["answers"][0]["explanation_fr"] == item.explanation_en


def test_one_learner_never_sees_another_learners_tests(client):
    sign_in(client, "alice")
    attempt, _, _ = run_test(client)
    sign_in(client, "bob")
    assert client.get(f"/api/jlpt/tests/{attempt}").status_code == 404
    any_item = next(iter(bank_by_id()))
    assert client.post(f"/api/jlpt/tests/{attempt}/answer", json={"item_id": any_item, "choice": 0}).status_code == 404
    overview = client.get("/api/jlpt").json()
    assert overview["last"] is None and overview["history"] == []
    assert client.get("/api/jlpt/tests/99999").status_code == 404


def test_endpoints_need_a_signed_in_learner(client):
    assert client.get("/api/jlpt").status_code == 401
    assert client.post("/api/jlpt/tests").status_code == 401
    assert client.get("/api/jlpt/drill").status_code == 401


def test_the_next_test_prefers_items_not_seen_last_time(client):
    sign_in(client, "u1")
    _, first, _ = run_test(client)
    clock["now"] = NOW + timedelta(days=15)
    _, second, _ = run_test(client)
    overlap = {i["id"] for i in first} & {i["id"] for i in second}
    assert len(overlap) < len(second) / 2
    assert len(client.get("/api/jlpt").json()["history"]) == 2


def test_a_stale_unfinished_test_is_left_and_a_new_one_starts(client):
    sign_in(client, "u1")
    first = client.post("/api/jlpt/tests").json()
    clock["now"] = NOW + timedelta(days=2)
    second = client.post("/api/jlpt/tests").json()
    assert second["id"] != first["id"]


def test_tests_are_counted_as_usage_events(client, db):
    sign_in(client, "u1")
    run_test(client)
    steps = [e.props["step"] for e in db.query(Event).filter(Event.name == "jlpt_test").order_by(Event.id)]
    assert steps == ["start", "done"]


# ------------------------------------------------------------------ drills

def test_a_drill_gives_items_of_the_section_without_answers(client):
    sign_in(client, "u1")
    r = client.get("/api/jlpt/drill?section=grammar")
    assert r.status_code == 200
    data = r.json()
    assert data["section"] == "grammar"
    assert len(data["items"]) == 8
    assert all(i["section"] == "grammar" for i in data["items"])
    assert "ok" not in str(data) and "explanation" not in str(data)
    assert client.get("/api/jlpt/drill?section=music").status_code == 422


def test_without_a_section_the_drill_takes_the_weakest_one(client):
    sign_in(client, "u1")
    run_test(client, lambda item: item["section"] != "reading")
    data = client.get("/api/jlpt/drill").json()
    assert data["section"] == "reading"


def test_drill_items_sit_near_the_learner_s_level(client):
    sign_in(client, "u1")
    run_test(client, lambda item: True)
    hard = client.get("/api/jlpt/drill?section=vocab").json()["items"]
    sign_in(client, "u2")
    run_test(client, lambda item: None)
    easy = client.get("/api/jlpt/drill?section=vocab").json()["items"]
    level = {"N5": 0, "N4": 1, "N3": 2}
    assert sum(level[i["level"]] for i in hard) > sum(level[i["level"]] for i in easy)


def test_a_drill_answer_is_corrected_and_explained(client, db):
    sign_in(client, "u1")
    item = client.get("/api/jlpt/drill?section=reading").json()["items"][0]
    r = client.post("/api/jlpt/drill/answer", json={"item_id": item["id"], "choice": right(item)},
                    headers={"Accept-Language": "en"})
    assert r.status_code == 200
    data = r.json()
    assert data["correct"] is True
    assert data["answer"] == right(item)
    assert data["explanation_fr"] == bank_by_id()[item["id"]].explanation_en
    row = db.query(JlptResponse).one()
    assert row.mode == "drill" and row.attempt_id is None and row.correct
    assert client.post("/api/jlpt/drill/answer", json={"item_id": "nope", "choice": 0}).status_code == 404


def test_a_drill_never_reveals_the_answer_to_the_test_question_waiting(client, db):
    sign_in(client, "u1")
    data = client.post("/api/jlpt/tests").json()
    pending = data["item"]["id"]
    r = client.post("/api/jlpt/drill/answer", json={"item_id": pending, "choice": 0})
    assert r.status_code == 409
    assert "answer" not in r.json()
    assert db.query(JlptResponse).count() == 0
    # Nor is it offered in a drill while it waits.
    section = bank_by_id()[pending].section
    for _ in range(5):
        assert pending not in [i["id"] for i in client.get(f"/api/jlpt/drill?section={section}").json()["items"]]
    # Another learner's waiting question is not this learner's: their drill works.
    sign_in(client, "u2")
    assert client.post("/api/jlpt/drill/answer", json={"item_id": pending, "choice": 0}).status_code == 200
    # Once answered in the test, the item can be drilled.
    sign_in(client, "u1")
    client.post(f"/api/jlpt/tests/{data['id']}/answer", json={"item_id": pending, "choice": None})
    assert client.post("/api/jlpt/drill/answer", json={"item_id": pending, "choice": 0}).status_code == 200


def test_drills_do_not_change_the_estimate(client):
    sign_in(client, "u1")
    run_test(client)
    before = client.get("/api/jlpt").json()["last"]
    item = client.get("/api/jlpt/drill?section=vocab").json()["items"][0]
    client.post("/api/jlpt/drill/answer", json={"item_id": item["id"], "choice": wrong(item)})
    assert client.get("/api/jlpt").json()["last"] == before


def test_items_right_in_a_recent_drill_are_not_drilled_again(client):
    sign_in(client, "u1")
    items = client.get("/api/jlpt/drill?section=reading").json()["items"]
    for item in items:
        client.post("/api/jlpt/drill/answer", json={"item_id": item["id"], "choice": right(item)})
    again = {i["id"] for i in client.get("/api/jlpt/drill?section=reading").json()["items"]}
    assert not again & {i["id"] for i in items}


def word_item():
    return next(i for i in bank_by_id().values() if i.word == "shinbun")


def test_a_missed_word_can_join_the_reviews_once(client, db):
    from app.content.sync import sync

    sync(db)
    db.commit()
    sign_in(client, "u1")
    item = word_item()
    out = {"id": item.id}
    data = client.post("/api/jlpt/drill/answer", json={"item_id": item.id, "choice": wrong(out)}).json()
    assert data["correct"] is False
    assert data["word"]["slug"] == "shinbun" and data["can_add"] is True

    r = client.post("/api/jlpt/drill/add-word", json={"item_id": item.id})
    assert r.status_code == 200 and r.json() == {"added": True}
    card = db.query(Card).one()
    assert card.kind == "meaning" and card.due.replace(tzinfo=timezone.utc) > NOW
    assert db.get(Item, card.item_id).slug == "shinbun"

    assert client.post("/api/jlpt/drill/add-word", json={"item_id": item.id}).json() == {"added": False}
    data = client.post("/api/jlpt/drill/answer", json={"item_id": item.id, "choice": wrong(out)}).json()
    assert data["can_add"] is False


def test_only_vocabulary_items_with_a_word_go_to_the_reviews(client):
    sign_in(client, "u1")
    grammar = next(i for i in bank_by_id().values() if i.section == "grammar")
    assert client.post("/api/jlpt/drill/add-word", json={"item_id": grammar.id}).status_code == 404
    assert client.post("/api/jlpt/drill/add-word", json={"item_id": "nope"}).status_code == 404


def test_the_jlpt_switch_is_a_labo_flag_on_by_default(client):
    sign_in(client, "u1")
    assert client.get("/api/me").json()["flags"]["jlpt"] is True
    r = client.patch("/api/me/settings", json={"flags": {"jlpt": False}})
    assert r.status_code == 200 and r.json()["flags"]["jlpt"] is False


# ------------------------------------------------------------------ listening (drills only)

def listening_right(item):
    return listening_by_id()[item["id"]].answer


def test_a_listening_drill_offers_only_items_with_audio_and_never_the_script(client):
    sign_in(client, "u1")
    data = client.get("/api/jlpt/drill?section=listening").json()
    assert data["section"] == "listening"
    assert len(data["items"]) == 8
    assert all(i["section"] == "listening" and i["id"] in listening_by_id() for i in data["items"])
    text = str(data)
    assert "script" not in text and "explanation" not in text and "'ok'" not in text
    # Every script line stays out of what the browser gets before answering.
    for i in data["items"]:
        assert not any(line in text for line in listening_by_id()[i["id"]].script)
    # The app names the items whose audio it found: the others never come.
    have = client.get("/api/jlpt/drill?section=listening&audio=n5-li-01,n4-li-02,unknown").json()["items"]
    assert sorted(i["id"] for i in have) == ["n4-li-02", "n5-li-01"]
    assert client.get("/api/jlpt/drill?section=listening&audio=").json()["items"] == []


def test_a_listening_answer_is_corrected_with_its_script_and_kept_as_a_drill(client, db):
    sign_in(client, "u1")
    item = next(i for i in client.get("/api/jlpt/drill?section=listening&audio=n5-li-05").json()["items"])
    script = listening_by_id()[item["id"]]
    r = client.post("/api/jlpt/drill/answer", json={"item_id": item["id"], "choice": listening_right(item)},
                    headers={"Accept-Language": "en"})
    assert r.status_code == 200
    data = r.json()
    assert data["correct"] is True and data["answer"] == script.answer
    assert data["script"] == script.script and data["explanation_fr"] == script.explanation_en
    assert data["word"] is None and data["can_add"] is False
    row = db.query(JlptResponse).one()
    assert row.mode == "drill" and row.section == "listen" and row.level == script.level
    # Three options: a fourth is refused, not counted.
    three = next(i for i in listening_by_id().values() if len(i.options) == 3)
    assert client.post("/api/jlpt/drill/answer", json={"item_id": three.id, "choice": 3}).status_code == 422
    assert db.query(JlptResponse).count() == 1
    # Mon bilan names the section as the app does.
    drills = client.get("/api/bilan").json()["exercises"]["jlpt_drills"]
    assert drills == [{"id": "listening", "n": 1, "ok": drills[0]["ok"]}]


def test_listening_never_enters_the_test_nor_its_estimate(client):
    sign_in(client, "u1")
    _, asked, data = run_test(client)
    assert all(i["section"] != "listening" for i in asked)
    assert data["result"]["sections"]["listening"] is None
    client.get("/api/jlpt/drill?section=listening")
    assert client.get("/api/jlpt").json()["last"]["overall"] == data["result"]["overall"]

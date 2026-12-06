"""L'atelier des composants (flag atelier): kanji learned by their parts, the most profitable components first."""
import json
from datetime import datetime, timedelta, timezone

import pytest

from app.content import atelier as atelier_content
from app.content import kanji as kanji_content
from app.content.schema import ContentError
from app.models import ComponentProgress, ComponentRound, Event, Item, User
from app.services import atelier as service
from app.services import srs

NOW = datetime(2026, 12, 6, 9, 0, tzinfo=timezone.utc)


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


def word(db, slug, jp, reading, meaning, rank):
    item = Item(slug=slug, jp=jp, reading=reading, meaning_fr=meaning, meaning_en=f"{meaning} (en)", pos="nom",
                freq_rank=rank)
    db.add(item)
    db.commit()
    return item


def know(db, user, *items):
    for item in items:
        db.add(srs.new_card(user.id, item.id, NOW - timedelta(days=3)))
    db.commit()


def answer_all(client, rnd, wrong=False):
    """Ask the check for each question's answer, then give it (or another option)."""
    answers = []
    for q in rnd["questions"]:
        body = {"component": rnd["component"]["char"], "seed": rnd["seed"], "kind": rnd["kind"], "id": q["id"],
                "choice": q["choices"][0]["id"]}
        right = client.post("/api/atelier/check", json=body).json()["answer"]
        pick = next(c["id"] for c in q["choices"] if c["id"] != right) if wrong else right
        answers.append({"id": q["id"], "choice": pick})
    return answers


def post_round(client, rnd, answers, source="session"):
    return client.post("/api/atelier/rounds", json={
        "component": rnd["component"]["char"], "seed": rnd["seed"], "kind": rnd["kind"], "source": source,
        "answers": answers})


# The content ------------------------------------------------------------------------------------------------------


def test_the_path_starts_with_the_most_profitable_components():
    at = atelier_content.content()
    assert at.paliers[0][:5] == ["木", "日", "氵", "口", "亻"]
    assert all(len(p) == 10 for p in at.paliers[:-1])
    counts = [len(at.components[c]["kanji"]) for c in at.order]
    assert counts == sorted(counts, reverse=True) and min(counts) >= 3
    assert not set(at.order) & set(at.aside)  # 一, 丿... set aside with their reason


def test_the_notes_are_checked():
    kc = kanji_content.content()
    path = json.loads(atelier_content.PATH_FILE.read_text(encoding="utf-8"))
    notes = json.loads(atelier_content.NOTES_FILE.read_text(encoding="utf-8"))
    bad = json.loads(json.dumps(notes))
    bad["components"]["氵"]["clear"].append("木")  # not one of its kanji
    bad["components"]["木"]["traps"][0]["kind"] = "nope"
    bad["components"]["日"]["origin_fr"] = "Le soleil — rond."
    bad["components"]["龍"] = {"origin_fr": "x", "origin_en": "x"}
    with pytest.raises(ContentError) as err:
        atelier_content.validate(path, bad, kc)
    text = str(err.value)
    assert "木 is not one of its kanji" in text and "kind among" in text and "em dash" in text
    assert "[龍]: not a component of the path" in text
    stale = {**path, "paliers": path["paliers"][::-1]}  # noqa
    with pytest.raises(ContentError, match="stale"):
        atelier_content.validate(stale, notes, kc)


def test_every_lesson_has_3_to_5_kanji_and_questions_without_their_answers(db):
    user = User(sub="x", display_name="X")
    db.add(user)
    db.commit()
    for c in atelier_content.content().order:
        rnd = service.build_round(db, user, c, "lesson", NOW, "fr")
        assert 3 <= len(rnd["kanji"]) <= 5
        assert [q["kind"] for q in rnd["questions"]][2] == "match" and len(rnd["questions"]) == 4
        for q in rnd["questions"]:
            assert not any(k.startswith("_") for k in q)
            assert len(q["choices"]) == 4 and len({x["label"] for x in q["choices"]}) == 4


def test_a_spot_question_never_offers_a_kanji_holding_the_component_deeper():
    at, kc = atelier_content.content(), kanji_content.content()
    for seed in range(20):
        for q in service.questions(at, kc, "口", str(seed), "review", set(), 1, "fr"):
            if q["kind"] == "spot":
                for ch in (x["id"] for x in q["choices"] if x["id"] != q["_answer"]):
                    assert ord("口") not in kc.kanji[ch].get("inner", []), ch  # never 語 (口 inside 言)


def test_a_lookalike_makes_a_distractor_and_a_guess_says_why():
    at, kc = atelier_content.content(), kanji_content.content()
    qs = service.questions(at, kc, "氵", "2026-12-06", "lesson", set(), 1, "fr")
    spots = [q for q in qs if q["kind"] == "spot"]
    assert all(any(ord("冫") in kc.kanji[x["id"]].get("inner", []) for x in q["choices"]) for q in spots)  # 冷 or 冬
    guess = next(q for q in qs if q["kind"] == "guess")
    assert guess["_why"]["verdict"] == "clear"  # 海, 池... follow their water
    assert guess["prompt"] not in [k for k in service.shown_kanji(at, "氵", set())]  # a kanji not shown before


# The API ----------------------------------------------------------------------------------------------------------


def test_brian_starts_at_the_beginning_whatever_he_knows(client, db):
    user = me(client, db)
    know(db, user, word(db, "umi", "海", "うみ", "mer", 1), word(db, "ike", "池", "いけ", "étang", 2))
    rnd = client.get("/api/atelier/today").json()["round"]
    assert rnd["component"]["char"] == "木" and rnd["kind"] == "lesson" and rnd["component"]["palier"] == 1
    lesson = client.get("/api/atelier/氵").json()
    assert lesson["component"]["from"] == "水" and lesson["component"]["origin"].startswith("L'eau")
    assert [k["char"] for k in lesson["kanji"]][:2] == ["海", "池"]  # his own kanji first
    assert lesson["kanji"][0]["known"] and lesson["kanji"][0]["highlight"] == [0, 1, 2]
    assert lesson["kanji"][0]["word"]["jp"] == "海"
    assert any(t["kind"] == "lookalike" and t["with"] == "冫" for t in lesson["component"]["traps"])


def test_a_perfect_lesson_comes_back_in_3_days_then_climbs(client, db):
    me(client, db)
    rnd = client.get("/api/atelier/today").json()["round"]
    out = post_round(client, rnd, answer_all(client, rnd)).json()
    assert out["correct"] == out["total"] == 4 and out["interval_days"] == 3
    assert client.get("/api/atelier/today").json()["round"] is None  # one a day in the session
    events = [e.props for e in db.query(Event).filter_by(name="atelier_round")]
    assert events == [{"component": "木", "kind": "lesson", "source": "session", "total": 4, "correct": 4}]

    set_now(NOW + timedelta(days=1))
    nxt = client.get("/api/atelier/today").json()["round"]
    assert nxt["component"]["char"] == "日" and nxt["kind"] == "lesson"
    post_round(client, nxt, answer_all(client, nxt, wrong=True))
    set_now(NOW + timedelta(days=3))
    due = client.get("/api/atelier/today").json()["round"]  # 日 (due since day 2) before 木 (due on day 3)
    assert due["component"]["char"] == "日" and due["kind"] == "review" and len(due["questions"]) == 3
    out = post_round(client, due, answer_all(client, due)).json()
    assert out["interval_days"] == 3 and out["step"] == 1
    rows = {p.component: p.step for p in db.query(ComponentProgress)}
    assert rows == {"木": 1, "日": 1}


def test_a_round_played_again_before_it_is_due_never_climbs(client, db):
    me(client, db)
    rnd = client.get("/api/atelier/木").json()
    answers = answer_all(client, rnd)
    first = post_round(client, rnd, answers, source="practice").json()
    again = post_round(client, rnd, answers, source="practice").json()  # a retried request, or a replay
    assert first["step"] == again["step"] == 1 and first["due"] == again["due"] and again["interval_days"] == 3
    review = client.get("/api/atelier/木").json()
    assert post_round(client, review, answer_all(client, review), source="practice").json()["step"] == 1
    assert srs.as_utc(db.query(ComponentProgress).one().due) == NOW + timedelta(days=3)
    set_now(NOW + timedelta(days=3))
    review = client.get("/api/atelier/木").json()
    assert post_round(client, review, answer_all(client, review), source="practice").json()["step"] == 2


def test_a_miss_brings_it_back_tomorrow(client, db):
    me(client, db)
    rnd = client.get("/api/atelier/木").json()
    out = post_round(client, rnd, answer_all(client, rnd, wrong=True), source="practice").json()
    assert out["correct"] == 0 and out["interval_days"] == 1
    assert srs.as_utc(db.query(ComponentProgress).one().due) == NOW + timedelta(days=1)
    # Played on demand: the session still offers its own (the next lesson).
    assert client.get("/api/atelier/today").json()["round"]["component"]["char"] == "日"


def test_the_check_judges_without_saving(client, db):
    me(client, db)
    rnd = client.get("/api/atelier/口").json()
    q = rnd["questions"][0]
    body = {"component": "口", "seed": rnd["seed"], "kind": "lesson", "id": q["id"], "choice": q["choices"][0]["id"]}
    out = client.post("/api/atelier/check", json=body).json()
    assert out["ok"] == (out["answer"] == q["choices"][0]["id"]) and out["why"]["char"]
    assert db.query(ComponentRound).count() == 0 and db.query(ComponentProgress).count() == 0
    assert client.post("/api/atelier/check", json={**body, "id": "nope-9"}).status_code == 422
    assert client.post("/api/atelier/check", json={**body, "choice": "龍"}).status_code == 422
    assert client.post("/api/atelier/check", json={**body, "component": "龍"}).status_code == 404


def test_a_round_needs_every_question_once(client, db):
    me(client, db)
    rnd = client.get("/api/atelier/木").json()
    answers = answer_all(client, rnd)
    assert post_round(client, rnd, answers[:-1]).status_code == 422
    assert post_round(client, rnd, answers[:-1] + answers[:1]).status_code == 422
    assert post_round(client, rnd, [{**answers[0], "choice": "龍"}] + answers[1:]).status_code == 422
    assert post_round(client, {**rnd, "component": {"char": "龍"}}, answers).status_code == 404
    assert db.query(ComponentRound).count() == 0


def test_not_today_puts_the_session_lesson_off_until_tomorrow(client, db):
    me(client, db)
    assert client.post("/api/atelier/later", json={"component": "木"}).status_code == 204
    assert client.get("/api/atelier/today").json()["round"] is None
    assert db.query(ComponentProgress).count() == 0
    set_now(NOW + timedelta(days=1))
    assert client.get("/api/atelier/today").json()["round"]["component"]["char"] == "木"
    assert client.post("/api/atelier/later", json={"component": "龍"}).status_code == 404


def test_the_overview_counts_by_palier(client, db):
    me(client, db)
    rnd = client.get("/api/atelier/木").json()
    post_round(client, rnd, answer_all(client, rnd), source="practice")
    body = client.get("/api/atelier").json()
    first = body["paliers"][0]
    assert first["n"] == 1 and first["learned"] == 1 and first["total"] == 10
    row = first["components"][0]
    assert row["char"] == "木" and row["learned"] and row["step"] == 1 and not row["due_now"]
    assert first["components"][2]["from"] == "水"
    assert body["next"] == "日" and body["learned"] == 1 and body["total"] == 77 and body["due"] == 0
    assert body["today"] == {"component": "日", "kind": "lesson"}
    # Learned: on demand it is a review, unless the lesson is asked for again.
    assert client.get("/api/atelier/木").json()["kind"] == "review"
    assert client.get("/api/atelier/木?kind=lesson").json()["kind"] == "lesson"
    assert client.get("/api/atelier/龍").status_code == 404


def test_switched_off(client, db):
    me(client, db)
    client.patch("/api/me/settings", json={"flags": {"atelier": False}})
    assert client.get("/api/atelier/today").json() == {"round": None}
    assert client.get("/api/atelier").status_code == 403
    assert client.get("/api/atelier/木").status_code == 403
    assert client.post("/api/atelier/later", json={"component": "木"}).status_code == 403
    assert client.post("/api/atelier/check", json={"component": "木", "seed": "x", "kind": "lesson", "id": "spot-0",
                                                   "choice": "木"}).status_code == 403
    assert client.post("/api/atelier/rounds", json={"component": "木", "seed": "x", "kind": "lesson",
                                                    "source": "practice", "answers": [{"id": "spot-0", "choice": "木"}]}
                       ).status_code == 403
    assert client.get("/api/kanji/海").json()["components"][0]["lesson"] is False


def test_a_kanji_page_links_to_the_lesson_of_its_components(client, db):
    me(client, db)
    parts = {c["char"]: c["lesson"] for c in client.get("/api/kanji/海").json()["components"]}
    assert parts == {"氵": True, "毎": False}


def test_the_night_digest_knows_the_workshop(client, db):
    from app.services import night

    user = me(client, db)
    rnd = client.get("/api/atelier/木").json()
    post_round(client, rnd, answer_all(client, rnd, wrong=True), source="practice")
    d = night.build_digest(db, user, NOW + timedelta(days=2))
    assert d["atelier"] == {"learned": 1, "total": 77, "due": ["木"], "next": "日"}


# Les astuces ------------------------------------------------------------------------------------------------------


def test_every_component_has_a_trick_and_the_first_paliers_a_story_per_kanji():
    at = atelier_content.content()
    assert all(at.notes[c].get("trick_fr") and at.notes[c].get("trick_en") for c in at.order)
    for c in at.order[:20]:
        for ch in service.shown_kanji(at, c, set()):
            assert ch in at.stories, ch


def test_a_story_must_name_its_parts_and_belong_to_the_path():
    kc = kanji_content.content()
    path = json.loads(atelier_content.PATH_FILE.read_text(encoding="utf-8"))
    notes = json.loads(atelier_content.NOTES_FILE.read_text(encoding="utf-8"))
    bad = {"kanji": {"海": {"fr": "Une histoire sans ses morceaux.", "en": "x 氵"}, "龍": {"fr": "龍", "en": "龍"}}}
    with pytest.raises(ContentError) as err:
        atelier_content.validate(path, notes, kc, bad)
    assert "[海]: fr names none of its parts" in str(err.value) and "[龍]: not a kanji of the path" in str(err.value)


def test_a_lesson_gives_the_trick_and_each_kanji_its_story(client, db):
    me(client, db)
    rnd = client.get("/api/atelier/氵").json()
    assert rnd["component"]["trick"].startswith("Trois gouttes")
    umi = next(k for k in rnd["kanji"] if k["char"] == "海")
    assert "毎" in umi["story"] and umi["own_story"] is None


def test_my_own_story_replaces_akanes_and_stays_mine(client, db):
    me(client, db)
    put = lambda text, ch="海": client.put(f"/api/atelier/stories/{ch}", json={"text": text})  # noqa: E731
    assert put("  La  mer, c'est   chaque goutte. ").json() == {"kanji": "海", "own_story": "La mer, c'est chaque goutte."}
    assert put("Ma mer à moi.").json()["own_story"] == "Ma mer à moi."
    umi = next(k for k in client.get("/api/atelier/氵").json()["kanji"] if k["char"] == "海")
    assert umi["own_story"] == "Ma mer à moi." and umi["story"]  # Akane's stays there, the screen shows mine
    me(client, db, "u2", "Aiko")
    other = next(k for k in client.get("/api/atelier/氵").json()["kanji"] if k["char"] == "海")
    assert other["own_story"] is None  # never shown to anyone else
    me(client, db)
    assert put("x" * 201).status_code == 422
    assert put("Ma\x00 mer\u200b\n à moi.").json()["own_story"] == "Ma mer à moi."  # plain text, one line
    assert put("x", ch="龍").status_code == 404
    assert put("").json()["own_story"] is None  # back to Akane's
    from app.models import KanjiStory
    assert db.query(KanjiStory).count() == 0
    client.patch("/api/me/settings", json={"flags": {"atelier": False}})
    assert put("Encore.").status_code == 403

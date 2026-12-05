"""Les quartiers du sanctuaire: GET /api/map and /api/map/{district}, the focus and what the session reads of it,
the content (districts and rings)."""
import csv
import json
from datetime import date, datetime, timedelta, timezone

import pytest

from app.content import quartiers as content
from app.content.schema import ContentError
from app.models import AnswerLog, Card, DayLog, Item, LookupLog, ReviewLog, Story, User
from app.services import map as service
from app.services import srs

NOW = datetime(2026, 12, 5, 9, 0, tzinfo=timezone.utc)  # Saturday, 10:00 in Paris


@pytest.fixture(autouse=True)
def fixed_now():
    from app.main import app
    from app.services.clock import get_now

    app.dependency_overrides[get_now] = lambda: NOW
    yield


def sign_in(client, db, sub="u1", name="Brian") -> User:
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {"sub": sub, "given_name": name}
    client.get("/api/me")
    return db.query(User).filter_by(sub=sub).one()


RANK = iter(range(1, 100000))


def word(slug, tag="food-drink", n5=True, pos="nom"):
    return Item(slug=slug, jp=slug, reading="あ", meaning_fr=f"fr {slug}", meaning_en=f"en {slug}", pos=pos,
                freq_rank=next(RANK), tags=[tag] + (["jlpt-n5"] if n5 else []))


def card(db, user, item, stability, last_days=1.0, verified=True, due_days=1.0):
    c = srs.new_card(user.id, item.id, NOW - timedelta(days=60))
    c.state, c.stability, c.difficulty = 2, stability, 5.0
    c.last_review = NOW - timedelta(days=last_days)
    c.due = NOW + timedelta(days=due_days)
    c.verified = verified
    db.add(c)
    db.flush()
    return c


def district(data, id_):
    return next(d for d in data["districts"] if d["id"] == id_)


def lantern(data, id_, slug):
    return next(x for x in district(data, id_)["lanterns"] if x[0] == slug)


def log(db, user, c, rating, days_ago, state_before=2):
    db.add(ReviewLog(user_id=user.id, card_id=c.id, rating=rating, reviewed_at=NOW - timedelta(days=days_ago),
                     state_before=state_before, stability_after=1, due_after=NOW))


# ---------------------------------------------------------------- states


def test_states_at_the_bounds_of_7_and_21_days(client, db):
    u = sign_in(client, db)
    items = {s: word(s) for s in ("unseen", "fresh", "l6", "a7", "a20", "r21", "r21unverified")}
    db.add_all(items.values())
    db.commit()
    new = srs.new_card(u.id, items["fresh"].id, NOW)  # created today, never reviewed
    db.add(new)
    card(db, u, items["l6"], 6.99)
    card(db, u, items["a7"], 7.0)
    card(db, u, items["a20"], 20.9)
    card(db, u, items["r21"], 21.0)
    card(db, u, items["r21unverified"], 30.0, verified=False)
    db.commit()
    data = client.get("/api/map").json()
    states = {s: lantern(data, "marche", s)[2] for s in items}
    assert states == {"unseen": "U", "fresh": "U", "l6": "L", "a7": "A", "a20": "A", "r21": "R", "r21unverified": "A"}
    counts = district(data, "marche")["counts"]
    assert counts == {"total": 7, "U": 2, "L": 1, "A": 3, "R": 1, "E": 0, "f": 0}
    # The one number of retained words (app/services/retained.py).
    assert data["retained_total"] == 1


def test_faded_below_a_recall_of_0_8(client, db):
    u = sign_in(client, db)
    near, far, learning = word("near"), word("far"), word("learning")
    db.add_all([near, far, learning])
    db.commit()
    # FSRS-6: R(S, S) = 0.9; R falls under 0.8 a little after 2 S.
    card(db, u, near, 21.0, last_days=21.0, due_days=0)
    card(db, u, far, 21.0, last_days=80.0, due_days=-50)
    card(db, u, learning, 2.0, last_days=40.0, due_days=-30)
    db.commit()
    r_near = service.retrievability(21.0, 21.0)
    r_far = service.retrievability(21.0, 80.0)
    assert r_near >= 0.8 > r_far
    data = client.get("/api/map").json()
    assert lantern(data, "marche", "near")[3] & service.FADED == 0
    assert lantern(data, "marche", "far")[2:] == ["R", service.FADED]
    assert lantern(data, "marche", "learning")[3] & service.FADED == 0  # only A and R fade
    d = district(data, "marche")
    # States are exclusive: the faded retained word counts as "to revive", not as retained (its light stays R).
    assert d["counts"] == {"total": 3, "U": 0, "L": 1, "A": 0, "R": 1, "E": 1, "f": 0}
    assert d["action"] == {"kind": "revive", "count": 1}


@pytest.mark.parametrize("code", ["leech", "confused", "looked_up", "golden"])
def test_fragile_for_each_code(client, db, code):
    u = sign_in(client, db)
    w, other = word("w"), word("other")
    db.add_all([w, other])
    db.commit()
    c = card(db, u, w, 10.0)
    card(db, u, other, 10.0)
    if code == "leech":
        log(db, u, c, 3, 10, state_before=1)  # the presentation
        for k in range(3):
            log(db, u, c, 1, k + 1)
    elif code == "confused":
        db.add(AnswerLog(user_id=u.id, card_id=c.id, item_id=other.id, kind="reading", typed="x", normalized="x",
                         verdict="wrong", confused_with_item_id=w.id, created_at=NOW - timedelta(days=40)))
    elif code == "looked_up":
        story = Story(slug="s", title_jp="s", title_fr="s", theme="t", level=1, segments=[], translation_fr="",
                      word_slugs=[], sort_order=1)
        db.add(story)
        db.flush()
        db.add_all([LookupLog(user_id=u.id, kind="meaning", item_id=w.id, story_id=story.id,
                              created_at=NOW - timedelta(days=2)) for _ in range(3)])
    else:
        db.add(AnswerLog(user_id=u.id, card_id=c.id, item_id=w.id, kind="reading", typed="x", normalized="x",
                         verdict="wrong", confident=True, created_at=NOW - timedelta(days=3)))
    db.commit()
    data = client.get("/api/map").json()
    assert lantern(data, "marche", "w")[3] & service.FRAGILE
    if code == "confused":  # both words of a confusion
        assert lantern(data, "marche", "other")[3] & service.FRAGILE
    else:
        assert lantern(data, "marche", "other")[3] == 0


def _kinds(data, *slugs):
    return {s: lantern(data, "marche", s)[2:] for s in slugs}


def test_leech_at_mon_bilans_bounds(client, db):
    """Mon bilan's leech (bilan.is_leech): 3 lapses, or 4 "again" past each card's first review, meaning and reading
    cards together. An "again" at the presentation never counts."""
    u = sign_in(client, db)
    ws = {s: word(s) for s in ("lapses2", "lapses3", "again3", "again4", "first", "split")}
    db.add_all(ws.values())
    db.commit()
    cards = {s: card(db, u, w, 10.0) for s, w in ws.items()}
    for k in range(2):
        log(db, u, cards["lapses2"], 1, k + 1)
    for k in range(3):
        log(db, u, cards["lapses3"], 1, k + 1)
    for s, n in (("again3", 3), ("again4", 4)):  # learning steps after the presentation (state_before 1: no lapse)
        log(db, u, cards[s], 3, 30, state_before=1)
        for k in range(n):
            log(db, u, cards[s], 1, 20 - k, state_before=1)
    log(db, u, cards["first"], 1, 30, state_before=1)  # again at the presentation, then 3 more: 3 past it
    for k in range(3):
        log(db, u, cards["first"], 1, 20 - k, state_before=1)
    reading = srs.new_card(u.id, ws["split"].id, NOW - timedelta(days=60), kind=srs.READING)
    db.add(reading)
    db.flush()
    for c in (cards["split"], reading):  # 2 past the presentation on each card: 4 for the word
        log(db, u, c, 1, 30, state_before=1)
        log(db, u, c, 1, 20, state_before=1)
        log(db, u, c, 1, 19, state_before=1)
    db.commit()
    kinds = _kinds(client.get("/api/map").json(), *ws)
    fr = {s for s, (_, flags) in kinds.items() if flags & service.FRAGILE}
    assert fr == {"lapses3", "again4", "split"}
    # The same words as Mon bilan's leech tag.
    from app.services import bilan

    rows = bilan.word_rows(bilan.load(db, u, NOW))
    assert {r["slug"] for r in rows if "leech" in r["tags"]} == fr


def test_states_are_exclusive_and_a_retained_word_is_never_fragile(client, db):
    u = sign_in(client, db)
    ws = {s: word(s) for s in ("leech_r", "leech_a_faded", "faded_a", "leech_l", "ok_l", "unseen")}
    db.add_all(ws.values())
    db.commit()
    c_r = card(db, u, ws["leech_r"], 30.0)  # retained, with an old history of lapses
    c_af = card(db, u, ws["leech_a_faded"], 8.0, last_days=40)
    card(db, u, ws["faded_a"], 8.0, last_days=40)
    c_l = card(db, u, ws["leech_l"], 2.0)
    card(db, u, ws["ok_l"], 2.0)
    for c in (c_r, c_af, c_l):
        for k in range(3):
            log(db, u, c, 1, 50 + k)
    db.commit()
    data = client.get("/api/map").json()
    assert _kinds(data, *ws) == {
        "leech_r": ["R", 0], "leech_a_faded": ["A", service.FRAGILE], "faded_a": ["A", service.FADED],
        "leech_l": ["L", service.FRAGILE], "ok_l": ["L", 0], "unseen": ["U", 0]}
    c = district(data, "marche")["counts"]
    assert c == {"total": 6, "U": 1, "L": 1, "A": 0, "R": 1, "E": 1, "f": 2}
    assert sum(c[k] for k in ("U", "L", "A", "R", "E", "f")) == c["total"]
    sheet = client.get("/api/map/marche").json()["words"]
    assert {k: sorted(w["slug"] for w in v) for k, v in sheet.items()} == {
        "R": ["leech_r"], "A": [], "L": ["ok_l"], "f": ["leech_a_faded", "leech_l"], "E": ["faded_a"],
        "U": ["unseen"]}


def test_a_twin_confusion_is_fragile(client, db):
    from app.models import TwinRound

    u = sign_in(client, db)
    a, b = word("a"), word("b")
    db.add_all([a, b])
    db.commit()
    card(db, u, a, 3.0)
    card(db, u, b, 3.0)
    db.add(TwinRound(user_id=u.id, key="a+b", source="practice", total=1, correct=0,
                     answers=[{"kind": "meaning", "target": "a", "chosen": "b"}]))
    db.commit()
    assert _kinds(client.get("/api/map").json(), "a", "b") == {"a": ["L", service.FRAGILE],
                                                               "b": ["L", service.FRAGILE]}


def test_an_old_golden_error_is_no_longer_fragile(client, db):
    u = sign_in(client, db)
    w = word("w")
    db.add(w)
    db.commit()
    c = card(db, u, w, 10.0)
    db.add(AnswerLog(user_id=u.id, card_id=c.id, item_id=w.id, kind="reading", typed="x", normalized="x",
                     verdict="wrong", confident=True, created_at=NOW - timedelta(days=15)))
    db.commit()
    assert lantern(client.get("/api/map").json(), "marche", "w")[3] == 0


def test_another_learners_cards_are_never_seen(client, db):
    other = sign_in(client, db, "u2", "Aiko")
    w = word("w")
    db.add(w)
    db.commit()
    card(db, other, w, 40.0)
    db.commit()
    sign_in(client, db, "u1", "Brian")
    data = client.get("/api/map").json()
    assert lantern(data, "marche", "w")[2] == "U"
    assert data["retained_total"] == 0


def test_every_district_and_ring_with_pale_rings(client, db):
    u = sign_in(client, db)
    data = client.get("/api/map").json()
    assert [d["id"] for d in data["districts"]] == [d["id"] for d in content.districts()]
    w = word("w")
    db.add(w)
    db.commit()
    d = district(client.get("/api/map").json(), "marche")
    assert [t["tier"] for t in d["tiers"]] == [1, 2, 3]
    assert d["word_of_day"] is None  # never a word not seen
    assert d["action"]["kind"] == "discover"


def test_word_of_day_is_stable_in_the_day_and_never_unseen(client, db):
    u = sign_in(client, db)
    ws = [word(f"w{i}") for i in range(6)]
    db.add_all(ws)
    db.commit()
    for w in ws[:4]:
        card(db, u, w, 3.0)
    db.commit()
    a = district(client.get("/api/map").json(), "marche")["word_of_day"]
    b = district(client.get("/api/map").json(), "marche")["word_of_day"]
    assert a == b and a["why"] == "learning" and a["slug"] in {"w0", "w1", "w2", "w3"}


def test_after_a_break_of_more_than_5_days(client, db):
    u = sign_in(client, db)
    w = word("w")
    db.add(w)
    db.commit()
    card(db, u, w, 21.0, last_days=80, due_days=-50)
    db.add(DayLog(user_id=u.id, day=date(2026, 11, 30)))  # 5 days before Saturday 5: no break yet
    db.commit()
    assert client.get("/api/map").json()["after_break"] is None
    db.query(DayLog).delete()
    db.add(DayLog(user_id=u.id, day=date(2026, 11, 29)))
    db.commit()
    ab = client.get("/api/map").json()["after_break"]
    assert ab == {"days": 6, "faded": ["marche"], "minutes": 5, "action": "marche"}


def test_district_sheet_lists_words_by_state(client, db):
    u = sign_in(client, db)
    a, b = word("a"), word("b")
    db.add_all([a, b])
    db.commit()
    card(db, u, a, 30.0)
    db.commit()
    r = client.get("/api/map/marche")
    assert r.status_code == 200
    body = r.json()
    assert [w["slug"] for w in body["words"]["R"]] == ["a"]
    assert [w["slug"] for w in body["words"]["U"]] == ["b"]
    assert body["word_of_day"]["why"] == "memory"
    assert client.get("/api/map/nowhere").status_code == 404


def test_english_names_follow_the_request(client, db):
    sign_in(client, db)
    data = client.get("/api/map", headers={"Accept-Language": "en"}).json()
    assert district(data, "marche")["name_fr"] == "The market"


def test_routes_require_sign_in(client):
    assert client.get("/api/map").status_code == 401
    assert client.put("/api/map/focus", json={"district": "marche", "kind": "discover"}).status_code == 401


# ---------------------------------------------------------------- focus and the session


def test_focus_set_and_cleared(client, db):
    u = sign_in(client, db)
    db.add(word("w"))
    db.commit()
    r = client.put("/api/map/focus", json={"district": "marche", "kind": "discover"})
    assert r.status_code == 200
    f = r.json()["focus"]["discover"]
    assert f["theme"] == "02-cuisine-boissons" and f["tier"] in (1, 2, 3) and f["until"] == "2026-12-11"
    data = client.get("/api/map").json()
    assert district(data, "marche")["action"]["active"] is True
    assert client.put("/api/map/focus", json={"district": "nope", "kind": "discover"}).status_code == 404
    assert client.put("/api/map/focus", json={"district": "marche", "kind": "other"}).status_code == 422
    assert client.delete("/api/map/focus?kind=discover").json() == {"focus": None}


def _start(client):
    return client.post("/api/session/start").json()


def test_discover_brings_this_districts_new_words_first_within_the_quota(client, db):
    u = sign_in(client, db)
    u.placement_done = True
    u.new_per_day = 3
    # Frequent words elsewhere, rarer ones in the market.
    db.add_all([word(f"time{i}", tag="time") for i in range(5)])
    db.add_all([word(f"food{i}") for i in range(5)])
    db.commit()
    client.put("/api/map/focus", json={"district": "marche", "kind": "discover"})
    out = _start(client)
    assert [c["item"]["slug"] for c in out["new"]] == ["food0", "food1", "food2"]
    assert len(out["new"]) == 3  # the quota


def test_discover_takes_the_others_when_the_district_is_done(client, db):
    u = sign_in(client, db)
    u.placement_done = True
    u.new_per_day = 3
    db.add_all([word(f"time{i}", tag="time") for i in range(5)])
    db.add(word("food0"))
    db.commit()
    client.put("/api/map/focus", json={"district": "marche", "kind": "discover"})
    assert [c["item"]["slug"] for c in _start(client)["new"]] == ["food0", "time0", "time1"]


def test_discover_ends_after_7_days(client, db):
    from app.main import app
    from app.services.clock import get_now

    u = sign_in(client, db)
    u.placement_done = True
    u.new_per_day = 1
    db.add_all([word("time0", tag="time"), word("food0")])
    db.commit()
    client.put("/api/map/focus", json={"district": "marche", "kind": "discover"})
    app.dependency_overrides[get_now] = lambda: NOW + timedelta(days=7)
    assert [c["item"]["slug"] for c in _start(client)["new"]] == ["time0"]


def test_revive_puts_due_cards_first_and_never_one_not_due(client, db):
    u = sign_in(client, db)
    u.placement_done = True
    u.new_per_day = 0
    t, f, later = word("t", tag="time"), word("f"), word("later")
    db.add_all([t, f, later])
    db.commit()
    card(db, u, t, 2.0, last_days=20, due_days=-10)  # most at risk: would come first
    card(db, u, f, 21.0, last_days=60, due_days=-1)
    card(db, u, later, 21.0, last_days=60, due_days=+2)  # faded but not due
    db.commit()
    assert [c["item"]["slug"] for c in _start(client)["due"]] == ["t", "f"]
    client.put("/api/map/focus", json={"district": "marche", "kind": "revive"})
    due = [c["item"]["slug"] for c in _start(client)["due"]]
    assert due == ["f", "t"]


def test_focus_is_only_a_column(db):
    # No new table for the map: test_admin_delete needs no row for it.
    assert "map_focus" in User.__table__.c


# ---------------------------------------------------------------- content


def _words_by_theme():
    from app.content.sync import DEFAULT_CONTENT_DIR, _themes_of

    return _themes_of(DEFAULT_CONTENT_DIR / "words")


def test_repository_districts_and_tiers_are_valid():
    from app.content.sync import DEFAULT_CONTENT_DIR
    from app.content.schema import load_stories

    words = _words_by_theme()
    stories = {s.slug for s in load_stories(DEFAULT_CONTENT_DIR / "stories")}
    districts, tiers = content.load(DEFAULT_CONTENT_DIR, words, stories)
    assert len(districts) == 12
    assert set(tiers) == set(words)  # every word has its ring written


def test_every_word_of_a_theme_carries_its_districts_tag():
    from app.content.sync import DEFAULT_CONTENT_DIR

    tags = {d["theme"]: d["tag"] for d in content.districts()}
    for path in sorted((DEFAULT_CONTENT_DIR / "words").glob("*.json")):
        for w in json.loads(path.read_text(encoding="utf-8")):
            assert service._theme_tag(w["tags"]) == tags[path.stem], w["slug"]


def test_tiers_validation():
    words = {"a": "01-x", "b": "01-x"}
    head = "theme,slug,jp,reading,meaning_fr,jlpt,freq_rank,tier,reason\n"
    assert content.parse_tiers(head + "01-x,a,,,,,1,1,n5\n01-x,b,,,,,2,3,main\n", words) == {"a": 1, "b": 3}
    for bad in ("01-x,a,,,,,1,4,x\n", "01-x,zz,,,,,1,1,x\n", "02-y,a,,,,,1,1,x\n",
                "01-x,a,,,,,1,1,x\n01-x,a,,,,,1,2,x\n", "01-x,a,,,,,1,1,a—b\n"):
        with pytest.raises(ContentError):
            content.parse_tiers(head + bad, words)


def test_districts_validation_catches_unknown_words_and_em_dashes():
    data = json.loads(content.QUARTIERS_FILE.read_text(encoding="utf-8"))
    words = _words_by_theme()
    data["districts"][0]["curiosities"][0]["slug"] = "nope"
    with pytest.raises(ContentError, match="unknown word"):
        content.validate_districts(data, words)
    data = json.loads(content.QUARTIERS_FILE.read_text(encoding="utf-8"))
    data["districts"][1]["line_fr"] = "a — b"
    with pytest.raises(ContentError, match="em dash"):
        content.validate_districts(data, words)
    data = json.loads(content.QUARTIERS_FILE.read_text(encoding="utf-8"))
    data["districts"].pop()
    with pytest.raises(ContentError, match="no district"):
        content.validate_districts(data, words)
    data = json.loads(content.QUARTIERS_FILE.read_text(encoding="utf-8"))
    data["districts"][0]["curiosities"][0]["slug"] = data["districts"][1]["curiosities"][0]["slug"]
    with pytest.raises(ContentError, match="not a word of this district"):
        content.validate_districts(data, words)


def test_fallback_tier():
    assert content.fallback_tier(["food-drink", "jlpt-n5"]) == 2
    assert content.fallback_tier(["food-drink", "jlpt-n4"]) == 3


def test_map_stays_under_100_ms_with_three_months_of_reviews(client, db):
    """The audit's heavy learner: about 700 words, 650 meaning cards, 16,000 reviews, 4,000 typed answers.
    Measured on PostgreSQL 16 with /tmp/audit/scripts/heavy_seed.py: about 21 ms (map) and 13 ms (a sheet)."""
    import random
    import time

    rnd = random.Random(1)
    u = sign_in(client, db)
    tags = [d["tag"] for d in content.districts()]
    items = [word(f"h{i}", tag=tags[i % 12]) for i in range(706)]
    db.add_all(items)
    db.commit()
    cards = [card(db, u, it, rnd.choice([2.0, 6.0, 12.0, 25.0, 40.0]), last_days=rnd.uniform(0, 10),
                  due_days=rnd.uniform(-1, 30)) for it in items[:650]]
    db.add_all(ReviewLog(user_id=u.id, card_id=c.id, rating=rnd.choice([1, 3, 3, 3, 2, 4]),
                         reviewed_at=NOW - timedelta(days=rnd.uniform(0, 90)), duration_ms=rnd.randint(1500, 12000),
                         state_before=2, stability_after=5.0, due_after=NOW)
               for c in cards for _ in range(25))
    db.add_all(AnswerLog(user_id=u.id, card_id=c.id, item_id=c.item_id, kind="reading", typed="x", normalized="x",
                         verdict=rnd.choice(["wrong", "right"]), confident=rnd.choice([True, None]),
                         created_at=NOW - timedelta(days=rnd.uniform(0, 90))) for c in rnd.choices(cards, k=4000))
    db.commit()
    best = min(_timed(lambda: service.map_out(db, u, NOW)) for _ in range(3))
    assert best < 100, f"GET /api/map took {best:.0f} ms"
    assert min(_timed(lambda: service.district_out(db, u, "marche", NOW)) for _ in range(3)) < 100


def _timed(fn) -> float:
    import time

    t = time.perf_counter()
    fn()
    return (time.perf_counter() - t) * 1000


def test_revive_comes_before_the_pressing_words(client, db):
    u = sign_in(client, db)
    u.placement_done = True
    u.new_per_day = 0
    t, f = word("t", tag="time"), word("f")
    db.add_all([t, f])
    db.commit()
    card(db, u, t, 2.0, last_days=20, due_days=-10)
    card(db, u, f, 21.0, last_days=60, due_days=-1)
    story = Story(slug="s", title_jp="s", title_fr="s", theme="t", level=1, segments=[], translation_fr="",
                  word_slugs=[], sort_order=1)
    db.add(story)
    db.flush()
    db.add_all([LookupLog(user_id=u.id, kind="meaning", item_id=t.id, story_id=story.id,
                          created_at=NOW - timedelta(days=1)) for _ in range(3)])
    db.commit()
    assert [c["item"]["slug"] for c in _start(client)["due"]] == ["t", "f"]  # pressing first
    client.put("/api/map/focus", json={"district": "marche", "kind": "revive"})
    assert [c["item"]["slug"] for c in _start(client)["due"]] == ["f", "t"]

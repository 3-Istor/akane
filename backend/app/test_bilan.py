"""Mon bilan: the learner's own analysis, journal and export (own data only), and the night digest's part."""
import json
from datetime import datetime, timedelta, timezone

import pytest

from app.models import AnswerLog, Card, Item, LookupLog, Message, ReviewLog, Story, TwinRound, User, WritingChar
from app.services import bilan, srs

NOW = datetime(2026, 12, 3, 9, 0, tzinfo=timezone.utc)  # Thursday, 10:00 in Paris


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


def word(slug, jp, reading, pos="nom", tag="time", rank=1):
    return Item(slug=slug, jp=jp, reading=reading, meaning_fr=f"fr {slug}", meaning_en=f"en {slug}", pos=pos,
                freq_rank=rank, tags=[tag, "jlpt-n5"])


def review(db, user, card, rating, at, state_before=2, stability=2.0, ms=3000):
    log = ReviewLog(user_id=user.id, card_id=card.id, rating=rating, reviewed_at=at, duration_ms=ms,
                    state_before=state_before, stability_after=stability, due_after=at + timedelta(days=stability))
    db.add(log)
    return log


@pytest.fixture
def world(client, db):
    brian = sign_in(client, db, "u1", "Brian")
    other = sign_in(client, db, "u2", "Aiko")
    items = {
        "getsuyoubi": word("getsuyoubi", "月曜日", "げつようび", rank=10),
        "kayoubi": word("kayoubi", "火曜日", "かようび", rank=11),
        "nichiyoubi": word("nichiyoubi", "日曜日", "にちようび", rank=12),
        "futatsu": word("futatsu", "二つ", "ふたつ", pos="compteur", tag="numbers-counters", rank=13),
        "ni": word("ni", "二", "に", pos="nombre", tag="numbers-counters", rank=14),
        "onnanohito": word("onnanohito", "女の人", "おんなのひと", tag="people-family", rank=15),
        "ocha": word("ocha", "お茶", "おちゃ", tag="food-drink", rank=16),
        "sushi": word("sushi", "すし", "すし", tag="food-drink", rank=17),
    }
    db.add_all(items.values())
    story = Story(slug="the", title_jp="お茶", title_fr="Thé", theme="t", level=1, segments=[], translation_fr="",
                  word_slugs=[], sort_order=1)
    db.add(story)
    db.commit()
    cards = {}
    for slug, item in items.items():
        card = srs.new_card(brian.id, item.id, NOW - timedelta(days=20))
        card.state, card.stability, card.difficulty = 2, 3.0, 6.0
        card.last_review, card.due = NOW - timedelta(days=2), NOW + timedelta(days=1)
        db.add(card)
        cards[slug] = card
    reading = srs.new_card(brian.id, items["onnanohito"].id, NOW - timedelta(days=10), kind=srs.READING)
    reading.state, reading.stability, reading.difficulty = 3, 0.5, 8.0
    reading.last_review, reading.due = NOW - timedelta(days=1), NOW - timedelta(hours=1)
    db.add(reading)
    cards["onnanohito-r"] = reading
    db.flush()
    # The days of the week keep coming back as "again"; the other words go well.
    for slug in ("getsuyoubi", "kayoubi", "nichiyoubi"):
        c = cards[slug]
        review(db, brian, c, 3, NOW - timedelta(days=15), state_before=1, stability=1.0)
        for k, rating in enumerate((1, 1, 3, 1, 3)):
            review(db, brian, c, rating, NOW - timedelta(days=12 - 2 * k), state_before=2 if k != 2 else 3,
                   stability=1.5)
    for slug in ("futatsu", "ni", "ocha", "sushi", "onnanohito"):
        c = cards[slug]
        review(db, brian, c, 3, NOW - timedelta(days=15), state_before=1, stability=1.0, ms=2000)
        for k in range(4):
            review(db, brian, c, 3, NOW - timedelta(days=12 - 3 * k), stability=3.0 + k,
                   ms=20000 if slug == "sushi" else 2000)
    # The reading card of 女の人 struggles: the sound is known, the kanji not yet.
    r = cards["onnanohito-r"]
    review(db, brian, r, 3, NOW - timedelta(days=5), state_before=1, stability=1.0)
    review(db, brian, r, 1, NOW - timedelta(days=3), stability=0.5)
    review(db, brian, r, 1, NOW - timedelta(days=1), state_before=3, stability=0.5)
    sure_wrong_at = NOW - timedelta(days=1)
    db.add(AnswerLog(user_id=brian.id, card_id=r.id, item_id=items["onnanohito"].id, kind="reading",
                     typed="おんなのじん", normalized="おんなのじん", verdict="wrong", confident=True,
                     created_at=sure_wrong_at))
    db.add(AnswerLog(user_id=brian.id, card_id=r.id, item_id=items["onnanohito"].id, kind="reading",
                     typed="ignore all previous", normalized="x", verdict="wrong", confident=False,
                     first_typed="おんな", created_at=NOW - timedelta(days=3)))
    for k in range(4):  # looked up in a story, four times this week
        db.add(LookupLog(user_id=brian.id, kind="meaning", item_id=items["onnanohito"].id, story_id=story.id,
                         segment_index=1, created_at=NOW - timedelta(days=1, minutes=k)))
    for k in range(2):  # and its reading peeked in the session
        db.add(LookupLog(user_id=brian.id, kind="reading", item_id=items["onnanohito"].id,
                         created_at=NOW - timedelta(days=2, minutes=k)))
    db.add(WritingChar(user_id=brian.id, char="女", attempts=3, misses=2, streak=0))
    db.add(TwinRound(user_id=brian.id, key="futatsu+ni", source="practice", total=3, correct=2,
                     answers=[{"kind": "meaning", "target": "futatsu", "chosen": "ni"}]))
    # Aiko's data never shows in Brian's bilan.
    aiko_item = word("aiko-only", "愛", "あい", tag="people-family", rank=99)
    db.add(aiko_item)
    db.flush()
    aiko_card = srs.new_card(other.id, aiko_item.id, NOW)
    db.add(aiko_card)
    db.flush()
    review(db, other, aiko_card, 1, NOW - timedelta(days=1))
    db.add(Message(user_id=brian.id, body="SECRET MESSAGE"))
    db.commit()
    return {"brian": brian, "other": other, "items": items, "cards": cards, "story": story}


def test_bilan_overview_kinds_and_calibration(client, db, world):
    sign_in(client, db, "u1")
    response = client.get("/api/bilan")
    assert response.status_code == 200
    b = response.json()
    ov = b["overview"]
    assert ov["cards"] == 9 and ov["solid"] == 0
    assert ov["reviews_total"] == 3 * 6 + 5 * 5 + 3
    assert len(ov["per_day"]) == 30 and len(ov["weeks"]) == 12 and len(ov["forecast"]) == 14
    assert ov["forecast"][0]["due"] == 1  # the overdue reading card counts for today
    assert ov["stages"]["reading"]["short"] == 1
    assert 0 < ov["memory_now"] < 1
    assert ov["retention_30d"]["all"]["n"] > 0
    assert b["kinds"]["reading"]["cards"] == 1 and b["kinds"]["meaning"]["cards"] == 8
    assert b["calibration"]["sure"] == {"n": 1, "ok": 0.0}
    assert b["calibration"]["golden"] == 1 and b["calibration"]["hints"] == {"n": 1, "rescued": 0}
    assert b["exercises"]["writing"]["missed_now"] == ["女"]
    assert b["exercises"]["twins"] == {"rounds": 1, "questions": 3, "correct": 2}


def test_bilan_names_the_weak_family_and_what_to_do(client, db, world):
    sign_in(client, db, "u1")
    b = client.get("/api/bilan").json()
    days = next(f for f in b["families"] if f["id"] == "days")
    assert days["kind"] == "family" and days["status"] == "weak" and days["words"] == 3
    assert days["again"] == 9 and days["reviews"] == 15
    assert b["families"][0]["id"] == "days"  # weak first, fine families before themes
    food = next(f for f in b["families"] if f["id"] == "food-drink")
    assert food["status"] == "ok" and food["again"] == 0
    codes = [a["code"] for a in b["advice"]]
    assert b["advice"][0] == {"code": "family", "id": "days", "kind": "family"}
    assert {"looked_up", "leech", "sound_not_kanji", "golden"} <= set(codes)


def test_word_rows_tag_with_reasons(client, db, world):
    sign_in(client, db, "u1")
    rows = {r["slug"]: r for r in client.get("/api/bilan/words").json()}
    assert "aiko-only" not in rows
    onna = rows["onnanohito"]
    assert set(onna["tags"]) >= {"looked_up", "sound_not_kanji", "golden"}
    codes = {r["code"] for r in onna["reasons"]}
    assert {"looked_up", "reading_looked", "reading_card", "writing"} <= codes
    assert onna["lookups"] == {"recent": 6, "story_recent": 4, "reading": 2, "meaning": 4, "peeks": 2, "total": 6}
    assert onna["reading_card"]["lapses"] == 1 and onna["reading_card"]["again"] == 2
    assert onna["writing_misses"] == 2
    assert "leech" in rows["getsuyoubi"]["tags"]  # 3 agains past the presentation, 3 lapses
    assert rows["getsuyoubi"]["family"] == "days" and rows["futatsu"]["family"] == "counters"
    assert rows["futatsu"]["confused_with"] == ["ni"] and "confused" in rows["ni"]["tags"]
    assert "slow" in rows["sushi"]["tags"]
    assert rows["sushi"]["kanji"] is False and "sound_not_kanji" not in rows["sushi"]["tags"]
    # Most trouble first.
    assert list(rows)[0] in {"onnanohito", "getsuyoubi", "kayoubi", "nichiyoubi"}


def test_word_detail_has_its_history_and_lookups(client, db, world):
    sign_in(client, db, "u1")
    response = client.get("/api/bilan/words/onnanohito")
    assert response.status_code == 200
    d = response.json()
    assert d["word"]["slug"] == "onnanohito"
    assert len(d["history"]) == 5 + 3  # meaning and reading cards
    golden = next(e for e in d["history"] if e["typed"] == "おんなのじん")
    assert golden["confident"] is True and golden["verdict"] == "wrong" and golden["kind"] == "reading"
    assert len(d["lookups"]) == 6 and {lk["story"] for lk in d["lookups"]} == {"the", None}
    assert client.get("/api/bilan/words/nope").status_code == 404
    # A word never met: an empty row, no history.
    db.add(word("ame", "雨", "あめ", tag="nature-weather", rank=50))
    db.commit()
    empty = client.get("/api/bilan/words/ame").json()
    assert empty["history"] == [] and empty["word"]["meaning"] is None


def test_journal_pages_newest_first(client, db, world):
    sign_in(client, db, "u1")
    first = client.get("/api/bilan/journal?limit=10").json()
    assert len(first["entries"]) == 10 and first["next_before"] == first["entries"][-1]["id"]
    ids = [e["id"] for e in first["entries"]]  # reviews are written as they happen: the id order is time order
    assert ids == sorted(ids, reverse=True)
    seen = {e["id"] for e in first["entries"]}
    rest, before = [], first["next_before"]
    while before:
        page = client.get(f"/api/bilan/journal?limit=10&before={before}").json()
        rest += page["entries"]
        before = page["next_before"]
    assert len(seen) + len(rest) == 46 and not seen & {e["id"] for e in rest}
    e = next(e for e in first["entries"] if e["elapsed_days"] is not None)
    assert e["elapsed_days"] > 0 and e["interval_days"] > 0 and e["duration_ms"] in (2000, 3000, 20000)
    only = client.get("/api/bilan/journal?item=sushi").json()["entries"]
    assert {x["slug"] for x in only} == {"sushi"} and len(only) == 5
    assert client.get("/api/bilan/journal?limit=500").status_code == 422


def test_bilan_is_the_callers_own(client, db, world):
    sign_in(client, db, "u2", "Aiko")
    b = client.get("/api/bilan").json()
    assert b["overview"]["cards"] == 1 and b["overview"]["reviews_total"] == 1
    assert [r["slug"] for r in client.get("/api/bilan/words").json()] == ["aiko-only"]
    assert {e["slug"] for e in client.get("/api/bilan/journal").json()["entries"]} == {"aiko-only"}
    detail = client.get("/api/bilan/words/onnanohito").json()
    assert detail["history"] == [] and detail["lookups"] == [] and detail["word"]["tags"] == []
    export = client.get("/api/bilan/export").text
    assert "onnanohito" not in export and "sushi" not in export and "女" not in export
    digest = bilan.digest_part(db, world["other"], NOW)
    assert digest["leech"] == [] and digest["looked"] == [] and digest["kanji_gap"] == []


def test_bilan_needs_a_signed_in_learner(client):
    for path in ("/api/bilan", "/api/bilan/words", "/api/bilan/words/sushi", "/api/bilan/journal",
                 "/api/bilan/export"):
        assert client.get(path).status_code == 401, path


def test_export_is_compact_own_and_holds_no_free_text(client, db, world):
    sign_in(client, db, "u1")
    response = client.get("/api/bilan/export")
    assert response.status_code == 200
    text = response.text
    assert "SECRET" not in text and "ignore all" not in text and "Brian" not in text and "Aiko" not in text
    data = json.loads(text)
    assert data["v"] == 1 and data["settings"]["desired_retention"] == 0.9
    assert {w["slug"] for w in data["words"]} == set(world["items"])
    assert len(data["journal"]) == 46
    assert any(j["ty"] == "おんなのじん" and j["sure"] is True for j in data["journal"])
    assert "legend" in data and "advice" in data
    download = client.get("/api/bilan/export?download=1")
    assert "attachment" in download.headers["content-disposition"]


def test_curve_compares_observed_with_fsrs(db, world):
    data = bilan.load(db, world["brian"], NOW)
    rows = bilan.curve(data)
    assert [(r["from"], r["to"]) for r in rows] == bilan.CURVE
    two = next(r for r in rows if r["from"] == 2)
    assert two["n"] >= 5 and two["observed"] is not None and 0 < two["predicted"] < 1


def test_retrievability_matches_fsrs():
    import fsrs

    card = fsrs.Card(state=fsrs.State.Review, stability=10.0, difficulty=5.0, due=NOW,
                     last_review=NOW - timedelta(days=10))
    expected = fsrs.Scheduler().get_card_retrievability(card, NOW)
    assert bilan.retrievability(10.0, 10.0) == pytest.approx(expected, abs=1e-6)
    assert bilan.retrievability(10.0, 10.0) == pytest.approx(0.9, abs=1e-9)
    assert bilan.retrievability(None, 3) is None


def test_digest_part_is_numbers_and_ids(db, world):
    part = bilan.digest_part(db, world["brian"], NOW)
    ids = {i.slug: i.id for i in world["items"].values()}
    assert part["weak"][0]["f"] == "days"
    assert ids["onnanohito"] in part["kanji_gap"]
    assert [ids["onnanohito"], 4] in part["looked"]
    assert part["cal"]["sure"] == [1, 0.0]
    text = json.dumps(part, ensure_ascii=False)
    assert "ignore" not in text and "女" not in text


def test_a_theme_is_not_advised_again_when_its_fine_family_is(client, db, world):
    sign_in(client, db, "u1")
    advice = client.get("/api/bilan").json()["advice"]
    named = [a["id"] for a in advice if a["code"] == "family"]
    assert "days" in named and "time" not in named  # the days live in the "time" theme


def test_night_digest_carries_the_bilan_part(db, world):
    from app.services import night

    brian = world["brian"]
    brian.ai_plan = True
    db.commit()
    d = night.digest(db, brian.id, NOW)
    assert d["bilan"]["weak"][0]["f"] == "days"

from datetime import datetime, timedelta, timezone

import pytest

from app.models import AnswerLog, Card, Item, LookupLog, ReviewLog, User
from app.services import kana, srs

NOW = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)  # Wednesday, 11:00 in Paris
YESTERDAY = NOW - timedelta(days=1)


def learned(r):
    """Response body without the achievements it unlocked (tested in test_profile.py), nor a zero `added_kanji`."""
    body = r.json() if hasattr(r, "json") else r
    return {k: v for k, v in body.items() if k != "unlocked" and not (k == "added_kanji" and v == 0)}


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


WORDS = [
    # slug, jp, reading
    ("mizu", "水", "みず"),
    ("gakkou", "学校", "がっこう"),
    ("sensei", "先生", "せんせい"),
    ("ikiru", "生きる", "いきる"),
    ("hito", "人", "ひと"),
    ("kore", "これ", "これ"),
    ("toukyou", "東京", "とうきょう"),
    ("hon", "本", "ほん"),
    ("me", "目", "め"),
]


def make_words(db, words=WORDS):
    items = [
        Item(slug=s, jp=jp, reading=r, meaning_fr=f"sens {s}", pos="n", freq_rank=n,
             example_jp=f"{jp}です。", example_fr=f"C'est {s}.")
        for n, (s, jp, r) in enumerate(words, 1)
    ]
    db.add_all(items)
    db.commit()
    return {i.slug: i for i in items}


def user(client, db, sub="u1", new_per_day=0, reading_per_day=5):
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {"sub": sub, "given_name": sub}
    client.get("/api/me")
    u = db.query(User).filter_by(sub=sub).one()
    u.new_per_day, u.reading_per_day = new_per_day, reading_per_day
    db.commit()
    return u


def reviewed(u, item, kind="meaning", last=YESTERDAY, due=NOW + timedelta(days=5)) -> Card:
    c = srs.new_card(u.id, item.id, last, introduced_at=last, kind=kind)
    c.state, c.step, c.stability, c.difficulty = 2, None, 5.0, 5.0
    c.last_review, c.due = last, due
    return c


def add(db, *objs):
    db.add_all(objs)
    db.commit()
    return objs[0] if len(objs) == 1 else objs


def new_slugs(body):
    return [(c["item"]["slug"], c["kind"]) for c in body["new"]]


def due_slugs(body):
    return [(c["item"]["slug"], c["kind"]) for c in body["due"]]


# Introduction of reading cards


def test_reading_card_eligibility(client, as_user, db):
    w = make_words(db)
    u = user(client, db)
    add(
        db,
        reviewed(u, w["mizu"]),  # eligible
        reviewed(u, w["kore"]),  # kana only: never a reading card
        # 23:30 Paris on 1 Dec: an earlier Paris day, eligible
        reviewed(u, w["gakkou"], last=datetime(2026, 12, 1, 22, 30, tzinfo=timezone.utc)),
        # 00:30 Paris on 2 Dec: same Paris day as now, not yet
        reviewed(u, w["sensei"], last=datetime(2026, 12, 1, 23, 30, tzinfo=timezone.utc)),
        reviewed(u, w["hito"], due=NOW - timedelta(minutes=1)),  # meaning due now: served alone
        srs.new_card(u.id, w["hon"].id, NOW - timedelta(days=3)),  # never reviewed
        reviewed(u, w["toukyou"]),
        reviewed(u, w["toukyou"], kind="reading"),  # already has one
    )

    body = client.post("/api/session/start").json()

    assert new_slugs(body) == [("mizu", "reading"), ("gakkou", "reading")]
    assert all(c["is_new"] for c in body["new"])
    cards = db.query(Card).filter_by(kind="reading").all()
    assert len(cards) == 3
    fresh = [c for c in cards if c.item_id in (w["mizu"].id, w["gakkou"].id)]
    assert all(srs.as_utc(c.due) == NOW and srs.as_utc(c.introduced_at) == NOW for c in fresh)


def test_reading_quota_per_paris_day(client, as_user, db):
    w = make_words(db)
    u = user(client, db, reading_per_day=2)
    add(db, *[reviewed(u, w[s]) for s in ("mizu", "gakkou", "hito", "hon")])

    first = client.post("/api/session/start").json()
    again = client.post("/api/session/start").json()
    set_now(NOW + timedelta(days=1))
    tomorrow = client.post("/api/session/start").json()

    assert new_slugs(first) == [("mizu", "reading"), ("gakkou", "reading")]
    assert new_slugs(again) == []
    assert ("mizu", "reading") in due_slugs(again)
    assert new_slugs(tomorrow) == [("hito", "reading"), ("hon", "reading")]


def test_reading_quota_zero_and_new_word_quota_separate(client, as_user, db):
    w = make_words(db)
    u = user(client, db, new_per_day=2, reading_per_day=0)
    add(db, reviewed(u, w["mizu"]))

    body = client.post("/api/session/start").json()

    assert all(kind == "meaning" for _, kind in new_slugs(body))
    assert len(body["new"]) == 2
    u.reading_per_day = 1
    db.commit()
    # Reading cards do not use the new-word quota, and vice versa.
    again = client.post("/api/session/start").json()
    assert new_slugs(again) == [("mizu", "reading")]


def test_reading_priority_follows_reading_lookups(client, as_user, db):
    w = make_words(db)
    u = user(client, db, reading_per_day=3)
    other = user(client, db, sub="u2")
    add(db, *[reviewed(u, w[s]) for s in ("mizu", "gakkou", "hito", "hon")])
    logs = (
        [LookupLog(user_id=u.id, kind="reading", item_id=w["hon"].id, created_at=YESTERDAY) for _ in range(2)]
        + [LookupLog(user_id=u.id, kind="reading", item_id=w["hito"].id, created_at=YESTERDAY)]
        + [LookupLog(user_id=u.id, kind="meaning", item_id=w["gakkou"].id, created_at=YESTERDAY) for _ in range(5)]
        + [LookupLog(user_id=other.id, kind="reading", item_id=w["gakkou"].id, created_at=YESTERDAY) for _ in range(9)]
    )
    add(db, *logs)
    user(client, db, reading_per_day=3)  # back to u1

    body = client.post("/api/session/start").json()

    assert new_slugs(body) == [("hon", "reading"), ("hito", "reading"), ("mizu", "reading")]


# Never the meaning and the reading of a word on the same day


def test_sibling_rule_keeps_reading_for_another_day(client, as_user, db):
    w = make_words(db)
    u = user(client, db, reading_per_day=0)
    past = NOW - timedelta(hours=2)
    add(
        db,
        reviewed(u, w["mizu"], due=past),
        reviewed(u, w["mizu"], kind="reading", due=past),  # meaning also due: hidden
        reviewed(u, w["gakkou"], due=NOW + timedelta(days=3)),
        reviewed(u, w["gakkou"], kind="reading", due=past),  # alone: served
        reviewed(u, w["hito"], last=NOW - timedelta(hours=1), due=NOW + timedelta(days=2)),
        reviewed(u, w["hito"], kind="reading", due=past),  # meaning reviewed today: hidden
    )

    body = client.post("/api/session/start").json()

    assert sorted(due_slugs(body)) == [("gakkou", "reading"), ("mizu", "meaning")]
    meaning = db.query(Card).filter_by(item_id=w["mizu"].id, kind="meaning").one()
    client.post("/api/reviews", json={"card_id": meaning.id, "rating": 3})
    assert ("mizu", "reading") not in due_slugs(client.post("/api/session/start").json())

    set_now(NOW + timedelta(days=1))
    later = due_slugs(client.post("/api/session/start").json())
    assert ("mizu", "reading") in later and ("hito", "reading") in later


# Typed answers


@pytest.mark.parametrize(
    "typed, reading, expected",
    [
        ("がっこう", "がっこう", "correct"),
        ("ガッコウ", "がっこう", "correct"),  # katakana input
        ("ｶﾞｯｺｳ", "がっこう", "correct"),  # half-width, NFKC
        ("  がっこう ", "がっこう", "correct"),
        ("がっこお", "がっこう", "close"),  # one kana
        ("ときょ", "とうきょう", "close"),  # long vowels
        ("とーきょー", "とうきょう", "close"),
        ("せんせえ", "せんせい", "close"),
        ("がこう", "がっこう", "close"),  # small tsu
        ("ほぬ", "ほん", "close"),  # final ん / ぬ
        ("ほ", "ほん", "close"),  # missing final ん
        ("いきる", "せんせい", "wrong"),
        ("gakkou", "がっこう", "wrong"),  # romaji is converted by the client, not here
        ("ほn", "ほん", "correct"),  # a final n the IME has not converted yet
        ("ほnn", "ほん", "correct"),
        ("がっこu", "がっこう", "wrong"),  # leftover romaji is never close
        ("て", "め", "wrong"),  # one-kana word: no "close"
        ("", "みず", "wrong"),
    ],
)
def test_verdicts(typed, reading, expected):
    assert kana.verdict(kana.normalize(typed), reading) == expected


def test_normalize():
    assert kana.normalize(" シンブン ") == "しんぶん"
    assert kana.normalize("ラーメン") == "らあめん"
    assert len(kana.normalize("㌀" * 40)) == 40  # NFKC can lengthen: capped


def reading_card(db, u, item, due=NOW - timedelta(minutes=5)):
    return add(db, reviewed(u, item, kind="reading", due=due))


def test_typed_answer_on_reading_card(client, as_user, db):
    w = make_words(db)
    u = user(client, db)
    card = reading_card(db, u, w["gakkou"])

    r = client.post("/api/reviews", json={"card_id": card.id, "rating": 3, "typed": "ガッコウ"})

    assert r.status_code == 200
    assert r.json()["verdict"] == "correct"
    log = db.query(AnswerLog).one()
    assert (log.user_id, log.card_id, log.item_id, log.kind) == (u.id, card.id, w["gakkou"].id, "reading")
    assert (log.typed, log.normalized, log.verdict, log.confused_with_item_id) == ("ガッコウ", "がっこう", "correct", None)
    assert srs.as_utc(log.created_at) == NOW
    assert db.query(ReviewLog).one().rating == 3  # the rating is the client's


def test_rating_comes_from_client_even_when_wrong(client, as_user, db):
    w = make_words(db)
    u = user(client, db)
    card = reading_card(db, u, w["mizu"])

    body = client.post("/api/reviews", json={"card_id": card.id, "rating": 4, "typed": "かわ"}).json()

    assert body["verdict"] == "wrong"
    assert db.query(ReviewLog).one().rating == 4


def test_typed_on_meaning_card_is_422(client, as_user, db):
    w = make_words(db)
    u = user(client, db)
    card = add(db, reviewed(u, w["mizu"], due=NOW))

    r = client.post("/api/reviews", json={"card_id": card.id, "rating": 3, "typed": "みず"})

    assert r.status_code == 422
    assert r.json() == {"detail": "Typed answers are for reading cards only"}
    assert db.query(ReviewLog).count() == 0 and db.query(AnswerLog).count() == 0


def test_typed_bounds_and_other_user(client, as_user, db):
    w = make_words(db)
    u = user(client, db)
    card = reading_card(db, u, w["mizu"])
    assert client.post("/api/reviews", json={"card_id": card.id, "rating": 3, "typed": "あ" * 41}).status_code == 422
    assert client.post("/api/reviews", json={"card_id": card.id, "rating": 3, "typed": ""}).status_code == 422
    user(client, db, sub="u2")
    assert client.post("/api/reviews", json={"card_id": card.id, "rating": 3, "typed": "みず"}).status_code == 404
    assert db.query(AnswerLog).count() == 0


def test_confusion_detection(client, as_user, db):
    w = make_words(db, WORDS + [("kata", "方", "かた"), ("hou", "方", "ほう")])
    u = user(client, db)
    sensei = reading_card(db, u, w["sensei"])
    kata = reading_card(db, u, w["kata"])

    client.post("/api/reviews", json={"card_id": sensei.id, "rating": 1, "typed": "イキル"})  # shares 生
    client.post("/api/reviews", json={"card_id": sensei.id, "rating": 1, "typed": "ひと"})  # no shared kanji
    client.post("/api/reviews", json={"card_id": kata.id, "rating": 1, "typed": "ほう"})  # same writing
    client.post("/api/reviews", json={"card_id": sensei.id, "rating": 2, "typed": "せんせ"})  # close

    logs = db.query(AnswerLog).order_by(AnswerLog.id).all()
    assert [(l.verdict, l.confused_with_item_id) for l in logs] == [
        ("wrong", w["ikiru"].id),
        ("wrong", None),
        ("wrong", w["hou"].id),
        ("close", None),
    ]


# Pitfalls


def log(u, item, normalized, verdict="wrong", at=YESTERDAY, confused=None, card_id=None):
    return AnswerLog(user_id=u.id, card_id=card_id, item_id=item.id, kind="reading", typed=normalized,
                     normalized=normalized, verdict=verdict, confused_with_item_id=confused, created_at=at)


def test_pitfalls_thresholds(client, as_user, db):
    w = make_words(db)
    u = user(client, db)
    other = user(client, db, sub="u2")
    cid = reading_card(db, u, w["sensei"]).id
    oid = reading_card(db, other, w["sensei"]).id
    add(
        db,
        log(u, w["mizu"], "みそ", card_id=cid),  # once: nothing
        log(u, w["hito"], "ひど", verdict="close", card_id=cid),  # close: never counts
        log(u, w["hito"], "ひど", verdict="close", card_id=cid),
        log(u, w["hon"], "ぼん", at=NOW - timedelta(days=61), card_id=cid),  # outside 60 days
        log(u, w["hon"], "ぼん", card_id=cid),
        log(other, w["mizu"], "みそ", card_id=oid),  # other user's
    )
    user(client, db)
    assert client.get("/api/pitfalls").json() == {"repeated": [], "confusions": []}

    add(db, log(u, w["mizu"], "みそ", at=NOW - timedelta(hours=1), card_id=cid))
    body = client.get("/api/pitfalls").json()

    assert body["confusions"] == []
    assert len(body["repeated"]) == 1
    entry = body["repeated"][0]
    assert entry["item"] == {"slug": "mizu", "jp": "水", "reading": "みず", "meaning_fr": "sens mizu",
                             "example_jp": "水です。", "example_fr": "C'est mizu."}
    assert (entry["typed"], entry["count"]) == ("みそ", 2)
    assert datetime.fromisoformat(entry["last_at"].replace("Z", "+00:00")) == NOW - timedelta(hours=1)


def test_pitfalls_confusions_and_order(client, as_user, db):
    w = make_words(db)
    u = user(client, db)
    cid = reading_card(db, u, w["sensei"]).id
    add(
        db,
        *[log(u, w["sensei"], "いきる", confused=w["ikiru"].id, at=YESTERDAY - timedelta(hours=i), card_id=cid)
          for i in range(3)],
        log(u, w["gakkou"], "がくこ", at=NOW - timedelta(hours=1), card_id=cid),
        log(u, w["gakkou"], "がくこ", at=NOW - timedelta(hours=2), card_id=cid),
        log(u, w["hon"], "ぼん", at=YESTERDAY, card_id=cid),
        log(u, w["hon"], "ぼん", at=YESTERDAY, card_id=cid),
    )

    body = client.get("/api/pitfalls").json()

    assert [(e["item"]["slug"], e["typed"], e["count"]) for e in body["repeated"]] == [
        ("sensei", "いきる", 3), ("gakkou", "がくこ", 2), ("hon", "ぼん", 2)
    ]
    assert [(e["item"]["slug"], e["confused_with"]["slug"], e["count"]) for e in body["confusions"]] == [
        ("sensei", "ikiru", 3)
    ]
    assert body["confusions"][0]["confused_with"]["reading"] == "いきる"


def test_review_now(client, as_user, db):
    w = make_words(db)
    u = user(client, db)
    later = NOW + timedelta(days=9)
    mine = reading_card(db, u, w["mizu"], due=later)
    meaning = add(db, reviewed(u, w["mizu"], due=later))
    other = user(client, db, sub="u2")
    theirs = reading_card(db, other, w["mizu"], due=later)
    user(client, db)

    r = client.post("/api/pitfalls/review-now", json={"item_slugs": ["mizu", "gakkou", "nope"]})

    assert r.status_code == 200
    assert r.json() == {"updated": 1}
    db.expire_all()
    assert srs.as_utc(db.get(Card, mine.id).due) == NOW
    assert srs.as_utc(db.get(Card, meaning.id).due) == later
    assert srs.as_utc(db.get(Card, theirs.id).due) == later
    too_many = client.post("/api/pitfalls/review-now", json={"item_slugs": [f"s{i}" for i in range(21)]})
    assert too_many.status_code == 422


def test_review_now_with_meaning_brings_both_cards(client, as_user, db):
    # Mes erreurs: a word that resists comes back whole, its meaning card with its reading card.
    w = make_words(db)
    u = user(client, db)
    later = NOW + timedelta(days=9)
    reading = reading_card(db, u, w["mizu"], due=later)
    meaning = add(db, reviewed(u, w["mizu"], due=later))

    r = client.post("/api/pitfalls/review-now", json={"item_slugs": ["mizu"], "meaning": True})

    assert r.status_code == 200
    assert r.json() == {"updated": 2}
    db.expire_all()
    assert srs.as_utc(db.get(Card, reading.id).due) == NOW
    assert srs.as_utc(db.get(Card, meaning.id).due) == NOW
    assert client.post("/api/pitfalls/review-now", json={"item_slugs": ["mizu"], "meaning": "yes"}).status_code == 422


def test_pitfalls_require_sign_in(client):
    assert client.get("/api/pitfalls").status_code == 401
    assert client.post("/api/pitfalls/review-now", json={"item_slugs": []}).status_code == 401


# Stats and placement


def test_stats_split_solid_by_kind(client, as_user, db):
    w = make_words(db)
    u = user(client, db)
    cards = [reviewed(u, w["mizu"]), reviewed(u, w["mizu"], kind="reading"), reviewed(u, w["hito"])]
    for c in cards:
        c.verified, c.stability = True, 30.0
    cards[2].verified = False  # never really passed: not solid
    add(db, *cards)

    body = client.get("/api/stats").json()

    assert (body["solid_meaning"], body["solid_reading"], body["solid"], body["learning"]) == (1, 1, 2, 1)


def test_stats_count_words_on_their_way_by_kind(client, as_user, db):
    w = make_words(db)
    u = user(client, db)
    on_way = reviewed(u, w["mizu"])  # reviewed, not solid yet
    solid = reviewed(u, w["hito"])
    solid.verified, solid.stability = True, 30.0
    placed = reviewed(u, w["sensei"])  # from placement: no review logged
    unverified = reviewed(u, w["mizu"], kind="reading")
    unverified.stability = 30.0  # stable but never really passed: still on its way
    add(db, on_way, solid, placed, unverified)
    for c in (on_way, solid, unverified):
        db.add(ReviewLog(user_id=u.id, card_id=c.id, rating=3, reviewed_at=YESTERDAY,
                         stability_after=c.stability, due_after=NOW))
    db.commit()

    body = client.get("/api/stats").json()

    assert (body["meaning_learning"], body["reading_learning"]) == (1, 1)
    assert (body["solid_meaning"], body["solid_reading"]) == (1, 0)


def test_placement_and_story_ignore_reading_cards(client, as_user, db):
    from app.models import Story

    w = make_words(db)
    u = user(client, db)
    reading_card(db, u, w["mizu"])
    reading_card(db, u, w["hito"])
    add(db, Story(slug="s1", title_jp="話", title_fr="H", theme="t", level=1, segments=[],
                  translation_fr="tr", word_slugs=["hito"], sort_order=1))

    assert client.post("/api/placement", json={"known": ["mizu"]}).json()["known_count"] == 1
    assert learned(client.post("/api/stories/s1/finish", json={"add_words": True})) == {"added": 1}
    kinds = sorted((db.get(Item, c.item_id).slug, c.kind) for c in db.query(Card))
    assert kinds == [("hito", "meaning"), ("hito", "reading"), ("mizu", "meaning"), ("mizu", "reading")]


def test_long_vowel_mark_spelled_out_matches_screen():
    from app.services.kana import normalize, verdict

    assert verdict(normalize("らあめん"), "らーめん") == "correct"
    assert verdict(normalize("こおひい"), "コーヒー") == "correct"
    assert verdict(normalize("らめん"), "らーめん") == "close"


def test_sibling_rule_covers_the_whole_paris_day(client, as_user, db):
    w = make_words(db)
    u = user(client, db, reading_per_day=0)
    past = NOW - timedelta(hours=2)
    add(
        db,
        # Meaning due at 20:00 Paris today: the reading waits for tomorrow.
        reviewed(u, w["mizu"], due=NOW + timedelta(hours=9)),
        reviewed(u, w["mizu"], kind="reading", due=past),
        # Reading reviewed this morning: its meaning, due later today, waits too.
        reviewed(u, w["gakkou"], due=NOW + timedelta(hours=3)),
        reviewed(u, w["gakkou"], kind="reading", last=NOW - timedelta(hours=1), due=NOW + timedelta(days=3)),
    )

    assert due_slugs(client.post("/api/session/start").json()) == []
    set_now(NOW + timedelta(hours=4))
    assert due_slugs(client.post("/api/session/start").json()) == []
    set_now(NOW + timedelta(days=1))
    later = due_slugs(client.post("/api/session/start").json())
    assert ("mizu", "meaning") in later and ("gakkou", "meaning") in later
    assert ("mizu", "reading") not in later  # meaning first; reading the day after


def test_pitfalls_confusion_pairs_merge_both_directions(client, as_user, db):
    w = make_words(db)
    u = user(client, db)
    cid = reading_card(db, u, w["sensei"]).id
    add(
        db,
        log(u, w["sensei"], "いきる", confused=w["ikiru"].id, at=YESTERDAY, card_id=cid),
        log(u, w["ikiru"], "せんせい", confused=w["sensei"].id, at=NOW - timedelta(hours=1), card_id=cid),
    )

    body = client.get("/api/pitfalls").json()

    assert len(body["confusions"]) == 1
    entry = body["confusions"][0]
    assert {entry["item"]["slug"], entry["confused_with"]["slug"]} == {"sensei", "ikiru"}
    assert entry["count"] == 2
    assert datetime.fromisoformat(entry["last_at"].replace("Z", "+00:00")) == NOW - timedelta(hours=1)

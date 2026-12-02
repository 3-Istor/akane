from datetime import datetime, timezone

import pytest

from app.models import AnswerLog, Event, ReviewLog
from app.services import kana, srs
from app.test_reading_cards import NOW, add, make_words, reviewed, user


def diag(typed, reading):
    return kana.diagnose(kana.normalize(typed), reading)


@pytest.mark.parametrize(
    "typed, reading, code",
    [
        ("tsuki", "つき", "romaji"),
        ("きて", "きって", "small_tsu"),
        ("きって", "きて", "small_tsu"),
        ("ときょ", "とうきょう", "long_vowel"),
        ("おおきい", "おうきい", "long_vowel"),
        ("かかみ", "かがみ", "dakuten"),
        ("かがみ", "かかみ", "dakuten"),
        ("きよう", "きょう", "small_kana"),
        ("ほ", "ほん", "final_n"),
        ("ほん", "ほ", "final_n"),
        ("ほぬ", "ほん", "final_n"),
        ("みす", "みず", "dakuten"),
        ("さくら", "さくる", "one_kana"),
        ("あめ", "ゆきだ", None),
        ("", "みず", None),
        ("あ", "い", None),  # one-kana words get no near-miss hint
        ("みず", "みず", None),  # nothing to say about a right answer
    ],
)
def test_diagnose_codes(typed, reading, code):
    assert diag(typed, reading) == code


def test_diagnose_order_romaji_first():
    assert diag("kyou", "きょう") == "romaji"


def setup_card(client, db, slug="gakkou"):
    w = make_words(db)
    u = user(client, db)
    card = add(db, reviewed(u, w[slug], kind="reading"))
    return u, w, card


def check(client, card_id, typed):
    return client.post("/api/reviews/check", json={"card_id": card_id, "typed": typed})


def test_check_judges_without_writing(client, as_user, db):
    u, w, card = setup_card(client, db)

    right = check(client, card.id, "がっこう").json()
    close = check(client, card.id, "がこう").json()
    wrong = check(client, card.id, "さかな").json()
    kanaless = check(client, card.id, "gakkou").json()

    assert right == {"verdict": "correct", "hint": None}
    assert close == {"verdict": "close", "hint": "small_tsu"}
    assert wrong == {"verdict": "wrong", "hint": None}
    assert kanaless == {"verdict": "wrong", "hint": "romaji"}
    assert db.query(AnswerLog).count() == 0
    assert db.query(ReviewLog).count() == 0
    assert db.query(Event).count() == 0


def test_hint_never_contains_the_reading(client, as_user, db):
    u, w, card = setup_card(client, db)

    for typed in ("がこう", "かっこう", "gakkou", "がっこ", "がっこお", "さかな"):
        r = check(client, card.id, typed)
        assert r.json()["verdict"] != "correct"
        assert "がっこう" not in r.text


def test_check_other_users_card_is_404(client, as_user, db):
    u, w, card = setup_card(client, db)
    user(client, db, sub="u2")

    assert check(client, card.id, "がっこう").status_code == 404
    assert check(client, 9999, "がっこう").status_code == 404


def test_check_meaning_card_is_422(client, as_user, db):
    w = make_words(db)
    u = user(client, db)
    card = add(db, reviewed(u, w["mizu"]))

    assert check(client, card.id, "みず").status_code == 422


def test_check_typed_length(client, as_user, db):
    u, w, card = setup_card(client, db)

    r = check(client, card.id, "   ")
    assert r.status_code == 200
    assert r.json() == {"verdict": "wrong", "hint": None}
    assert db.query(AnswerLog).count() == 0

    assert check(client, card.id, "").status_code == 422
    assert check(client, card.id, "あ" * 41).status_code == 422


def review(client, card_id, typed, **extra):
    return client.post("/api/reviews", json={"card_id": card_id, "rating": 3, "typed": typed, **extra})


def test_golden_when_confident_and_wrong(client, as_user, db):
    u, w, card = setup_card(client, db)

    body = review(client, card.id, "さかな", confident=True).json()

    assert body["verdict"] == "wrong" and body["golden"] is True
    log = db.query(AnswerLog).one()
    assert log.confident is True and log.first_typed is None
    event = db.query(Event).one()
    assert (event.name, event.feature, event.user_id) == ("golden_error", "golden", u.id)


@pytest.mark.parametrize(
    "typed, extra",
    [
        ("さかな", {"confident": False}),
        ("さかな", {}),
        ("がっこう", {"confident": True}),
        ("がこう", {"confident": True}),  # close, not wrong
    ],
)
def test_not_golden(client, as_user, db, typed, extra):
    u, w, card = setup_card(client, db)

    body = review(client, card.id, typed, **extra).json()

    assert body["golden"] is False
    assert db.query(Event).count() == 0
    assert db.query(AnswerLog).one().confident == extra.get("confident")


def test_confident_on_meaning_card_changes_nothing(client, as_user, db):
    w = make_words(db)
    u = user(client, db)
    card = add(db, reviewed(u, w["mizu"]))

    body = client.post("/api/reviews", json={"card_id": card.id, "rating": 3, "confident": True}).json()

    assert body["golden"] is False
    assert db.query(Event).count() == 0


def test_first_typed_is_recorded_with_a_hint_event(client, as_user, db):
    u, w, card = setup_card(client, db)

    body = client.post(
        "/api/reviews", json={"card_id": card.id, "rating": 2, "typed": "がっこう", "first_typed": "がこう"}
    ).json()

    assert body["verdict"] == "correct" and body["golden"] is False
    log = db.query(AnswerLog).one()
    assert (log.typed, log.first_typed) == ("がっこう", "がこう")
    event = db.query(Event).one()
    assert (event.name, event.feature, event.props) == ("hint_shown", "hint", {"code": "small_tsu"})


def test_first_typed_bounds(client, as_user, db):
    u, w, card = setup_card(client, db)

    assert review(client, card.id, "がっこう", first_typed="").status_code == 422
    assert review(client, card.id, "がっこう", first_typed="あ" * 41).status_code == 422


def test_no_hint_event_when_the_first_try_was_correct(client, as_user, db):
    u, w, card = setup_card(client, db)

    client.post(
        "/api/reviews", json={"card_id": card.id, "rating": 3, "typed": "がっこう", "first_typed": "がっこう"}
    )

    assert db.query(Event).count() == 0
    assert db.query(AnswerLog).one().first_typed == "がっこう"


def test_hint_counted_when_the_learner_gives_up_after_it(client, as_user, db):
    # The card turned by a tap after a hint: the first try is both the answer and first_typed.
    u, w, card = setup_card(client, db)

    body = client.post(
        "/api/reviews", json={"card_id": card.id, "rating": 1, "typed": "がこう", "first_typed": "がこう"}
    ).json()

    assert body["verdict"] != "correct"
    event = db.query(Event).one()
    assert (event.name, event.feature, event.props) == ("hint_shown", "hint", {"code": "small_tsu"})

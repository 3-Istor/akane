"""Débutants: the level a learner gives, the gentle offer to existing accounts, le chemin des kana (its cards, lessons,
answers, the kana check), the words a beginner can read, and what never changes for a learner who reads kana."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.content import kana as kc
from app.content.schema import ContentError, has_kanji
from app.content.sync import DEFAULT_CONTENT_DIR, sync
from app.models import Card, Item, KanaCard, ReviewLog, User
from app.services import kana_path, night, srs

NOW = datetime(2026, 12, 6, 9, 0, tzinfo=timezone.utc)
CLOCK = {"now": NOW}


@pytest.fixture(autouse=True)
def fixed_now():
    from app.main import app
    from app.services.clock import get_now

    CLOCK["now"] = NOW
    app.dependency_overrides[get_now] = lambda: CLOCK["now"]
    yield


@pytest.fixture
def synced(db):
    sync(db, DEFAULT_CONTENT_DIR)
    db.commit()
    return db


def sign_in(client, db, sub="friend", name="Léo") -> User:
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {"sub": sub, "given_name": name}
    client.get("/api/me")
    return db.query(User).filter_by(sub=sub).one()


def brian(client, db) -> User:
    """An account from before the levels: placement done, backfilled "kana" by migration 0037."""
    user = sign_in(client, db, "brian", "Brian")
    user.placement_done = True
    user.kana_level = "kana"
    db.commit()
    return user


def beginner(client, db, level="zero", sub="friend") -> User:
    user = sign_in(client, db, sub)
    assert client.put("/api/me/level", json={"level": level}).status_code == 200
    db.refresh(user)
    return user


def read_kana(db, user, chars):
    for ch in chars:
        card = db.scalar(select(KanaCard).where(KanaCard.user_id == user.id, KanaCard.char == ch,
                                                KanaCard.mode == "sound"))
        if card is None:
            card = kana_path._new_card(user, ch, "sound", NOW - timedelta(days=3))
            db.add(card)
        srs.schedule(card, 4, NOW - timedelta(days=3), fuzz=False)
        card.reviews = 1
    db.commit()


# ---------------------------------------------------------------- content


def test_the_kana_file_is_valid_and_teaches_hiragana_first():
    content = kc.load()
    hira = [lesson for lesson in content.lessons if lesson.script == "hira"]
    assert [lesson.id for lesson in hira[:10]] == ["h-a", "h-ka", "h-sa", "h-ta", "h-na", "h-ha", "h-ma", "h-ya",
                                                   "h-ra", "h-wa"]
    base = [k for lesson in hira if lesson.kind == "base" for k in lesson.kana]
    assert len(base) == 46
    assert all(k.trick_fr and k.trick_en and "**" in k.trick_fr for k in base)
    assert len({k.trick_fr for k in base}) == 46  # one trick per kana, never the same sentence twice
    assert "—" not in (DEFAULT_CONTENT_DIR / "kana" / "kana.json").read_text(encoding="utf-8")
    kata = [k for lesson in content.lessons if lesson.script == "kata" and lesson.kind == "base" for k in lesson.kana]
    assert len(kata) == 46 and all(k.pair == kc.to_hiragana(k.k) and not k.trick_fr for k in kata)
    words = [w.jp for lesson in content.lessons for w in lesson.words]
    assert "ラーメン" in words and "ケーキ" in words


def test_the_checker_refuses_a_katakana_before_the_hiragana_and_a_trick_missing():
    data = {"lessons": [
        {"id": "k-a", "script": "kata", "kind": "base", "kana": [{"k": "ア", "r": "a", "audio": "a", "pair": "あ"}]},
        {"id": "h-a", "script": "hira", "kind": "base", "kana": [{"k": "あ", "r": "a", "audio": "a"}]},
    ]}
    with pytest.raises(ContentError) as e:
        kc.validate(data)
    assert "before the katakana" in str(e.value) and "trick" in str(e.value)


def test_units_split_a_reading_into_the_kana_it_needs():
    assert kc.units("きょう") == ["きょ", "う"]
    assert kc.units("がっこう") == ["が", "っ", "こ", "う"]
    assert kc.units("コーヒー") == ["コ", "ー", "ヒ", "ー"]
    assert kc.units("パーティー") == ["パ", "ー", "テ", "イ", "ー"]
    assert kc.units("雨が") == ["が"]


# ---------------------------------------------------------------- level, onboarding, offer


def test_a_new_account_is_asked_where_it_stands_and_an_old_one_never(client, db):
    sign_in(client, db)
    body = client.get("/api/me").json()
    assert body["needs_onboarding"] is True and body["level_offer"] is False and body["kana_level"] is None
    brian(client, db)
    body = client.get("/api/me").json()
    assert body["needs_onboarding"] is False and body["kana_path"] is False and body["hiragana_done"] is True
    assert body["kana_level"] == "kana"
    assert client.put("/api/me/level", json={"level": "zero"}).status_code == 409  # Brian is never asked


def test_the_level_is_given_once_and_zero_skips_the_placement(client, db):
    user = sign_in(client, db)
    assert client.put("/api/me/level", json={"level": "dix"}).status_code == 422
    body = client.put("/api/me/level", json={"level": "zero"}).json()
    assert body["kana_path"] is True and body["needs_onboarding"] is False and body["placement_done"] is True
    assert body["hiragana_done"] is False
    assert client.put("/api/me/level", json={"level": "kana"}).status_code == 409
    db.refresh(user)
    assert user.kana_level == "zero" and user.level_set_at is not None


def test_hira_and_jlpt_levels_keep_the_placement(client, db):
    user = beginner(client, db, "hira")
    assert user.placement_done is False and kana_path.on_path(user)
    other = beginner(client, db, "n4", sub="other")
    assert other.placement_done is False and not kana_path.on_path(other)


@pytest.mark.parametrize("logs, eligible", [(0, True), (99, True), (100, False), (2500, False)])
def test_the_offer_goes_to_existing_accounts_with_little_history_only(client, db, logs, eligible):
    """The rule: placement done, level never chosen by the learner, offer not answered, fewer than 100 reviews."""
    user = brian(client, db)
    item = Item(slug="ame", jp="雨", reading="あめ", meaning_fr="pluie", pos="nom", freq_rank=1)
    db.add(item)
    db.flush()
    card = Card(user_id=user.id, item_id=item.id, kind="meaning", state=2, stability=3.0, difficulty=5.0, due=NOW,
                last_review=NOW)
    db.add(card)
    db.flush()
    db.add_all([ReviewLog(user_id=user.id, card_id=card.id, rating=3, reviewed_at=NOW, due_after=NOW, stability_after=3.0)
                for _ in range(logs)])
    db.commit()
    assert kana_path.offer_eligible(db, user) is eligible
    assert client.get("/api/me").json()["level_offer"] is eligible
    assert client.get("/api/home").json()["me"]["level_offer"] is eligible


def test_the_offer_never_goes_to_a_new_account_nor_one_that_chose(client, db):
    user = sign_in(client, db)
    assert kana_path.offer_eligible(db, user) is False  # it gets the onboarding itself
    user.placement_done = True  # created by the previous release's code: no level, placement done
    db.commit()
    assert kana_path.offer_eligible(db, user) is True
    user.level_set_at = NOW
    db.commit()
    assert kana_path.offer_eligible(db, user) is False
    user.level_set_at, user.kana_level = None, "n3"
    db.commit()
    assert kana_path.offer_eligible(db, user) is False


def test_dismissing_the_offer_ends_it(client, db):
    brian(client, db)
    body = client.post("/api/me/level-offer", json={"action": "dismiss"}).json()
    assert body["level_offer"] is False and body["needs_onboarding"] is False
    assert client.post("/api/me/level-offer", json={"action": "accept"}).status_code == 409


def test_accepting_the_offer_opens_the_onboarding_and_keeps_every_card(client, db, synced):
    user = brian(client, db)
    item = db.scalar(select(Item).where(Item.slug == "ie"))
    db.add(Card(user_id=user.id, item_id=item.id, kind="meaning", state=2, stability=30.0, difficulty=5.0, due=NOW,
                last_review=NOW, verified=True))
    db.commit()
    body = client.post("/api/me/level-offer", json={"action": "accept"}).json()
    assert body["needs_onboarding"] is True and body["level_offer"] is False
    body = client.put("/api/me/level", json={"level": "hira"}).json()
    assert body["kana_path"] is True and body["needs_onboarding"] is False
    assert client.post("/api/placement", json={"known": [], "unknown": [], "recognized": []}).status_code == 200
    assert db.scalar(select(Card).where(Card.user_id == user.id)).stability == 30.0
    # The same answer again (a retried request) changes nothing; the other one is refused.
    assert client.post("/api/me/level-offer", json={"action": "accept"}).status_code == 200
    assert client.get("/api/me").json()["needs_onboarding"] is False
    assert client.post("/api/me/level-offer", json={"action": "dismiss"}).status_code == 409


def test_answering_the_offer_twice_is_idempotent(client, db):
    brian(client, db)
    assert client.post("/api/me/level-offer", json={"action": "dismiss"}).status_code == 200
    assert client.post("/api/me/level-offer", json={"action": "dismiss"}).status_code == 200
    assert client.get("/api/me").json()["level_offer"] is False


# Brian's friend: an account he made before the levels existed, as a beginner. Two cases, whatever 0037 backfilled.

def test_the_friend_left_at_the_start_of_the_placement_gets_the_onboarding(client, db, synced):
    """Created by the previous release, placement never finished: backfilled nothing (or "kana" by an older run), and
    never chose a level. Home invites to the placement (placement_done false) and it opens on "Où en es-tu ?"."""
    for level in (None, "kana"):
        user = sign_in(client, db, sub=f"friend-{level}")
        user.kana_level = level
        db.commit()
        body = client.get("/api/me").json()
        assert body["needs_onboarding"] is True and body["placement_done"] is False
        assert body["level_offer"] is False  # the onboarding itself, not the offer
        body = client.put("/api/me/level", json={"level": "zero"}).json()
        assert body["kana_path"] is True and body["placement_done"] is True and body["needs_onboarding"] is False
        assert client.get("/api/kana").status_code == 200


def test_the_friend_who_finished_the_placement_gets_the_offer(client, db, synced):
    """Placement done, backfilled "kana", a few reviews: the offer on Home, then the onboarding and the kana path."""
    user = brian(client, db)
    assert client.get("/api/me").json()["level_offer"] is True
    assert client.get("/api/home").json()["me"]["level_offer"] is True
    assert client.post("/api/me/level-offer", json={"action": "accept"}).json()["needs_onboarding"] is True
    body = client.put("/api/me/level", json={"level": "zero"}).json()
    assert body["kana_path"] is True and body["placement_done"] is True
    assert client.get("/api/home").json()["kana"] is not None
    db.refresh(user)
    assert user.kana_level == "zero"


def test_an_account_past_the_offer_is_never_counted_again(client, db, synced):
    """100 reviews: written "past" once, then GET /api/me reads no review_logs for the offer (Brian's case)."""
    from sqlalchemy import event

    user = brian(client, db)
    item = db.scalar(select(Item).where(Item.slug == "ie"))
    card = Card(user_id=user.id, item_id=item.id, kind="meaning", state=2, stability=3.0, difficulty=5.0, due=NOW,
                last_review=NOW)
    db.add(card)
    db.flush()
    db.add_all([ReviewLog(user_id=user.id, card_id=card.id, rating=3, reviewed_at=NOW, due_after=NOW,
                          stability_after=3.0) for _ in range(100)])
    db.commit()
    assert client.get("/api/me").json()["level_offer"] is False
    db.refresh(user)
    assert user.level_offer == "past"
    seen = []
    engine = db.get_bind()
    listen = lambda *a: seen.append(a[2])  # noqa: E731
    event.listen(engine, "before_cursor_execute", listen)
    try:
        assert client.get("/api/me").json()["level_offer"] is False
    finally:
        event.remove(engine, "before_cursor_execute", listen)
    assert not [q for q in seen if "review_logs" in q]
    assert client.post("/api/me/level-offer", json={"action": "accept"}).status_code == 409


def test_the_offer_answer_is_checked(client, db):
    brian(client, db)
    assert client.post("/api/me/level-offer", json={"action": "maybe"}).status_code == 422


# ---------------------------------------------------------------- the day's kana


def test_kana_routes_are_for_the_path_only(client, db, synced):
    brian(client, db)
    assert client.get("/api/kana").status_code == 409
    assert client.post("/api/kana/answers", json={"char": "あ", "mode": "sound", "choice": "a"}).status_code == 409
    assert client.get("/api/kana/check").status_code == 409
    assert client.post("/api/kana/check", json={"read": ["あ"]}).status_code == 409
    assert client.get("/api/kana/known").json() == {"path": False, "read": [], "hiragana_done": True}
    table = client.get("/api/kana/table").json()
    assert table["path"] is False and len(table["lessons"]) == len(kc.content().lessons)


def test_a_beginner_gets_fifteen_new_kana_in_whole_rows_once_a_day(client, db, synced):
    user = beginner(client, db)
    body = client.get("/api/kana").json()
    assert [lesson["id"] for lesson in body["lessons"]] == ["h-a", "h-ka", "h-sa"]
    assert body["lessons"][0]["kana"][0]["trick"].startswith("Une croix")
    assert len(body["questions"]) == 15 and all(q["is_new"] for q in body["questions"])
    q = body["questions"][0]
    assert q["prompt"] == "あ" and "a" in q["options"] and len(set(q["options"])) == 4
    again = client.get("/api/kana").json()
    assert len(again["questions"]) == 15
    assert db.query(KanaCard).filter_by(user_id=user.id).count() == 15
    CLOCK["now"] = NOW + timedelta(days=1)
    # Yesterday's lessons not begun: they come back first, nothing new on top.
    assert [lesson["id"] for lesson in client.get("/api/kana").json()["lessons"]] == ["h-a", "h-ka", "h-sa"]
    for q in body["questions"]:
        client.post("/api/kana/answers", json={"char": q["char"], "mode": "sound", "choice": q["options"][0]})
    nxt = client.get("/api/kana").json()
    assert [lesson["id"] for lesson in nxt["lessons"]] == ["h-ta", "h-na", "h-ha"]


def test_two_right_answers_make_a_kana_read_and_a_wrong_one_brings_it_back(client, db, synced):
    user = beginner(client, db)
    client.get("/api/kana")
    first = client.post("/api/kana/answers", json={"char": "あ", "mode": "sound", "choice": "a"}).json()
    assert first["ok"] is True and first["known"] is False
    second = client.post("/api/kana/answers", json={"char": "あ", "mode": "sound", "choice": "a"}).json()
    assert second["known"] is True
    assert client.get("/api/kana/known").json()["read"] == ["あ"]
    wrong = client.post("/api/kana/answers", json={"char": "い", "mode": "sound", "choice": "ri"}).json()
    assert wrong == {**wrong, "ok": False, "answer": "i", "known": False}
    assert client.post("/api/kana/answers", json={"char": "ぬ", "mode": "sound", "choice": "nu"}).status_code == 404
    assert client.post("/api/kana/answers", json={"char": "あ", "mode": "sound"}).status_code == 422
    assert client.post("/api/kana/answers", json={"char": "あ", "mode": "fly", "choice": "a"}).status_code == 422
    # Never a word card nor a review log.
    assert db.query(ReviewLog).filter_by(user_id=user.id).count() == 0


def test_a_rule_is_checked_on_its_example_words(client, db, synced):
    user = beginner(client, db)
    lesson = next(lesson for lesson in kc.content().lessons if lesson.id == "h-tsu")
    db.add(kana_path._new_card(user, "っ", "sound", NOW))
    db.commit()
    right = lesson.kana[0].quiz[1].options[0]
    assert client.post("/api/kana/answers", json={"char": "っ", "mode": "sound", "choice": right, "q": 1}).json()["ok"]
    assert client.post("/api/kana/answers", json={"char": "っ", "mode": "sound", "choice": right}).status_code == 404


def test_write_cards_come_the_day_after_a_kana_is_read_and_the_shadow_caps_them(client, db, synced):
    user = beginner(client, db)
    read_kana(db, user, "あいう")
    body = client.get("/api/kana").json()
    writes = [q for q in body["questions"] if q["mode"] == "write"]
    assert {q["char"] for q in writes} == {"あ", "い", "う"} and writes[0]["r"]
    out = client.post("/api/kana/answers", json={"char": "あ", "mode": "write", "ok": True, "shadow": True}).json()
    assert out["ok"] is True
    card = db.scalar(select(KanaCard).where(KanaCard.user_id == user.id, KanaCard.char == "あ", KanaCard.mode == "write"))
    assert card.reviews == 1
    assert client.post("/api/kana/answers", json={"char": "あ", "mode": "write"}).status_code == 422


def test_a_second_call_the_same_day_never_adds_a_row_past_the_quota(client, db, synced):
    """ま (5), や (3) and ら (5) make 13 today; わ (3) would make 16: it waits for tomorrow, even on a second call."""
    user = beginner(client, db)
    first = [k.k for lesson in kc.content().lessons[:6] for k in lesson.kana]  # あ to は, read on earlier days
    read_kana(db, user, first)
    ids = [lesson["id"] for lesson in client.get("/api/kana").json()["lessons"]]
    assert ids == ["h-ma", "h-ya", "h-ra"]
    assert [lesson["id"] for lesson in client.get("/api/kana").json()["lessons"]] == ids
    assert client.get("/api/home").json()["kana"]["fresh"] == 0
    assert db.query(KanaCard).filter_by(user_id=user.id, mode="sound").count() == len(first) + 13


def test_katakana_wait_for_every_hiragana(client, db, synced):
    user = beginner(client, db)
    read_kana(db, user, kana_path.hira_keys())
    CLOCK["now"] = NOW + timedelta(days=1)
    body = client.get("/api/kana").json()
    assert [lesson["id"] for lesson in body["lessons"]] == ["k-a"]
    assert body["lessons"][0]["kana"][0]["pair"] == "あ"
    assert client.get("/api/me").json()["hiragana_done"] is True


# ---------------------------------------------------------------- the kana check


def test_the_kana_check_puts_the_kana_read_straight_in_review(client, db, synced):
    user = beginner(client, db, "hira")
    rows = client.get("/api/kana/check").json()["rows"]
    assert rows[0]["id"] == "h-a" and rows[0]["kana"][0]["r"] == "a" and len(rows) == 13
    assert client.post("/api/kana/check", json={"read": ["あ", "い", "う", "ア", "zz"]}).json() == {"added": 3}
    assert client.post("/api/kana/check", json={"read": ["あ"]}).json() == {"added": 0}
    assert client.get("/api/kana/known").json()["read"] == ["あ", "い", "う"]
    # Never taught again: today's first lesson skips the row already read.
    body = client.get("/api/kana").json()
    assert all(q["char"] not in "あいう" for q in body["questions"] if q["is_new"])
    del user


def test_the_word_placement_of_a_beginner_holds_only_words_they_can_read(client, db, synced):
    user = beginner(client, db, "hira")
    assert client.get("/api/placement").json()["items"] == []
    read_kana(db, user, [k.k for lesson in kc.content().lessons[:5] for k in lesson.kana])
    items = client.get("/api/placement").json()["items"]
    assert items and all(kana_path.can_read(i["reading"], kana_path.known(db, user)) for i in items)


# ---------------------------------------------------------------- words, Home, the night


def test_a_beginner_gets_only_kana_words_they_read_and_brian_gets_his_usual_words(client, db, synced):
    user = beginner(client, db)
    assert client.post("/api/session/start").json()["new"] == []  # no kana read, no word
    read_kana(db, user, [k.k for lesson in kc.content().lessons[:10] for k in lesson.kana])
    new = client.post("/api/session/start").json()["new"]
    read = kana_path.known(db, user)
    assert new and all(not has_kanji(c["item"]["jp"]) and kana_path.can_read(c["item"]["jp"], read) for c in new)
    assert all(kana_path.can_read(c["item"]["reading"], read) for c in new)

    b = brian(client, db)
    usual = client.post("/api/session/start").json()["new"]
    assert len(usual) == b.new_per_day and any(has_kanji(c["item"]["jp"]) for c in usual)


def test_home_carries_the_kana_line_for_a_beginner_only(client, db, synced):
    beginner(client, db)
    kana = client.get("/api/home").json()["kana"]
    assert kana["hira"]["rows_done"] == 0 and kana["hira"]["rows"] >= 10 and kana["fresh"] == 15
    brian(client, db)
    assert client.get("/api/home").json()["kana"] is None


def test_the_night_digest_carries_kana_progress_for_a_beginner_only(client, db, synced):
    user = beginner(client, db)
    read_kana(db, user, "あいうえお")
    part = night.build_digest(db, user, NOW)["kana"]
    assert part["level"] == "zero" and part["hira"]["rows_done"] == 1 and part["hiragana_done"] is False
    b = brian(client, db)
    assert night.build_digest(db, b, NOW)["kana"] is None

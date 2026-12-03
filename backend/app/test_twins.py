"""Les jumeaux (flag twins): groups of look-alike words contrasted once each is known, apart from FSRS."""
from datetime import datetime, timedelta, timezone

import fsrs
import pytest

from app.content import twins as twins_content
from app.content.schema import ContentError
from app.models import AnswerLog, Card, Event, Item, TwinGroup, TwinRound, User
from app.services import srs
from app.services import twins as service

NOW = datetime(2026, 12, 3, 9, 0, tzinfo=timezone.utc)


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


_rank = iter(range(1, 10_000))


def word(db, slug, jp, reading, meaning, pos="nom", example=None, example_fr=None):
    item = Item(slug=slug, jp=jp, reading=reading, meaning_fr=meaning, meaning_en=f"{meaning} (en)", pos=pos,
                freq_rank=next(_rank), example_jp=example, example_fr=example_fr,
                example_en=f"{example_fr} (en)" if example_fr else None)
    db.add(item)
    db.commit()
    return item


def know(db, user, *items, state=fsrs.State.Review):
    """A meaning card for each item, past learning (Review) by default."""
    for item in items:
        card = srs.new_card(user.id, item.id, NOW - timedelta(days=20))
        card.state = int(state)
        card.stability = 10.0
        card.last_review = NOW - timedelta(days=5)
        card.due = NOW + timedelta(days=5)
        db.add(card)
    db.commit()


def meals(db):
    return (
        word(db, "asagohan", "朝ご飯", "あさごはん", "petit-déjeuner", example="朝ご飯はパンです。",
             example_fr="Le petit-déjeuner, c'est du pain."),
        word(db, "hirugohan", "昼ご飯", "ひるごはん", "déjeuner", example="昼ご飯にうどんを食べます。",
             example_fr="Je mange des udon au déjeuner."),
        word(db, "bangohan", "晩ご飯", "ばんごはん", "dîner"),
    )


MEALS = "asagohan+bangohan+hirugohan"


# The groups -----------------------------------------------------------------------------------------------------


def test_words_sharing_a_kanji_and_differing_by_one_kanji_are_twins(db):
    meals(db)
    word(db, "amai", "甘い", "あまい", "sucré", pos="adjectif-i")
    word(db, "akai", "赤い", "あかい", "rouge", pos="adjectif-i")
    groups = service.static_groups(db.query(Item).all())
    assert MEALS in groups
    assert groups[MEALS]["origin"] in ("curated", "kanji")
    # 甘い and 赤い share only a kana: not twins by kanji (and their readings are too short for kana twins).
    assert not any({"amai", "akai"} <= set(g["slugs"]) for g in groups.values())


def test_a_group_inside_a_curated_one_is_not_repeated(db):
    word(db, "gakusei", "学生", "がくせい", "étudiant")
    word(db, "gakkou", "学校", "がっこう", "école")
    word(db, "daigaku", "大学", "だいがく", "université")
    groups = service.static_groups(db.query(Item).all())
    assert "daigaku+gakkou+gakusei" in groups
    assert "gakkou+gakusei" not in groups


def test_near_homophones_of_five_mora_or_more_are_twins(db):
    word(db, "muzu-x", "難しいx", "むずかしい", "difficile", pos="adjectif-i")
    word(db, "hazu-x", "恥ずかしいx", "はずかしい", "gênant", pos="adjectif-i")
    groups = service.static_groups(db.query(Item).all())
    assert groups["hazu-x+muzu-x"]["origin"] == "kana"


def test_homophones_written_with_different_kanji_are_twins(db):
    word(db, "hashi-a", "箸x", "はし", "baguettes")
    word(db, "hashi-b", "橋x", "はし", "pont")
    word(db, "hashi-c", "はしx", "はし", "bord")  # written in kana: not a twin
    word(db, "hashi-d", "端x", "はし", "bord", pos="verbe")  # another kind of word: not a twin
    groups = service.static_groups(db.query(Item).all())
    assert groups["hashi-a+hashi-b"]["origin"] == "kana"
    assert not any("hashi-c" in g["slugs"] or "hashi-d" in g["slugs"] for g in groups.values())


def test_short_words_one_mora_apart_are_noise_not_twins(db):
    # 4 mora, one apart: they share too little for a learner to mix them up (弁当 / 伝統 / 神道, 新聞 / 半分).
    word(db, "bentou-x", "弁当", "べんとう", "bento")
    word(db, "dentou-x", "伝統", "でんとう", "tradition")
    word(db, "shintou-x", "神道", "しんとう", "shinto")
    word(db, "shinbun-x", "新聞", "しんぶん", "journal")
    word(db, "hanbun-x", "半分", "はんぶん", "moitié")
    # りゅうがく / にゅうがく: 5 kana but 4 mora (りゅ・う・が・く).
    word(db, "ryuugaku-x", "留学x", "りゅうがく", "études à l'étranger")
    word(db, "nyuugaku-x", "入学y", "にゅうがく", "entrée à l'école")
    groups = service.static_groups(db.query(Item).all())
    assert not [g for g in groups.values() if g["origin"] == "kana"]


def test_mora_join_small_kana_and_count_sokuon_and_n():
    assert service.mora("りゅうがく") == ["りゅ", "う", "が", "く"]
    assert service.mora("がっこう") == ["が", "っ", "こ", "う"]
    assert service.mora("きょう") == ["きょ", "う"]


def test_a_large_family_is_cut_into_groups_of_two_to_four():
    sizes = [len(c) for c in service.chunks(list(range(7)))]
    assert sizes == [4, 3]
    assert [len(c) for c in service.chunks(list(range(5)))] == [3, 2]
    assert [len(c) for c in service.chunks(list(range(9)))] == [3, 3, 3]
    assert service.chunks([1]) == []


def test_curated_groups_bring_their_hook(db):
    meals(db)
    groups = service.static_groups(db.query(Item).all())
    assert groups[MEALS]["origin"] == "curated"
    assert "朝" in groups[MEALS]["hook_fr"] and groups[MEALS]["hook_en"]


def test_repository_twins_file_is_valid():
    from app.content.schema import load_words
    from app.content.sync import DEFAULT_CONTENT_DIR

    slugs = {w.slug for w in load_words(DEFAULT_CONTENT_DIR / "words")}
    groups = twins_content.load(word_slugs=slugs)
    assert len(groups) >= 20


def test_twins_file_rules():
    good = {"words": ["a", "b"], "hook_fr": "x", "hook_en": "y"}
    twins_content.validate([good], {"a", "b"})
    for bad in (
        [{**good, "words": ["a"]}],
        [{**good, "words": ["a", "a"]}],
        [{**good, "words": ["a", "zz"]}],
        [{**good, "hook_fr": "a — b"}],
        [{**good, "hook_en": ""}],
        [good, {**good, "words": ["b", "a"]}],
    ):
        with pytest.raises(ContentError):
            twins_content.validate(bad, {"a", "b"})


def test_contrast_dims_the_shared_part_and_names_the_differing_kanji(db):
    meals(db)
    groups = service.static_groups(db.query(Item).all())
    words = service.contrast(groups[MEALS], {i.slug: i for i in db.query(Item)}, "fr")
    asa = next(w for w in words if w["slug"] == "asagohan")
    assert [(p["t"], p["shared"]) for p in asa["parts"]] == [("朝", False), ("ご", True), ("飯", True)]
    assert asa["keys"][0]["char"] == "朝" and asa["keys"][0]["meaning"]
    ban = next(w for w in words if w["slug"] == "bangohan")
    # Only the shared ending of the readings is dimmed: the ん of ばん is not.
    assert [p["shared"] for p in ban["reading_parts"]] == [False, False, True, True, True]


def test_a_kanji_written_in_every_word_is_shared_wherever_it_stands(db):
    for slug, jp, reading in (("gakusei", "学生", "がくせい"), ("gakkou", "学校", "がっこう"), ("daigaku", "大学", "だいがく")):
        word(db, slug, jp, reading, slug)
    items = {i.slug: i for i in db.query(Item)}
    words = service.contrast({"slugs": ["gakusei", "gakkou", "daigaku"]}, items, "fr")
    dai = next(w for w in words if w["slug"] == "daigaku")
    assert [(p["t"], p["shared"]) for p in dai["parts"]] == [("大", False), ("学", True)]
    assert [k["char"] for k in dai["keys"]] == ["大"]


def test_questions_are_interleaved_cover_every_word_and_avoid_ambiguity(db):
    meals(db)
    items = {i.slug: i for i in db.query(Item)}
    group = service.static_groups(list(items.values()))[MEALS]
    qs = service.questions(group, items, seed="x", lang="fr")
    assert len(qs) == 5  # three words: five questions
    assert {q["target"] for q in qs} == {"asagohan", "hirugohan", "bangohan"}
    assert all(a["target"] != b["target"] for a, b in zip(qs, qs[1:]))
    assert len({q["kind"] for q in qs}) >= 3
    for q in qs:
        assert sorted(c["slug"] for c in q["choices"]) == sorted(group["slugs"])
        if q["kind"] == "sentence":
            assert "＿＿" in q["prompt"] and q["hint"]
            assert q["target"] != "bangohan"  # no example sentence
    assert service.questions(group, items, seed="x", lang="fr") == qs  # deterministic


def test_homophones_never_get_a_reading_question(db):
    a = word(db, "kiru-a", "切る", "きる", "couper", pos="verbe")
    b = word(db, "kiru-b", "着る", "きる", "porter", pos="verbe")
    group = {"key": "kiru-a+kiru-b", "slugs": ["kiru-a", "kiru-b"], "origin": "curated"}
    qs = service.questions(group, {"kiru-a": a, "kiru-b": b}, seed="s", lang="fr")
    assert len(qs) == 4
    assert "reading" not in {q["kind"] for q in qs}


# The API --------------------------------------------------------------------------------------------------------


def test_today_offers_nothing_until_every_word_of_a_group_is_known(client, db):
    u = me(client, db)
    asa, hiru, ban = meals(db)
    know(db, u, asa, hiru)
    know(db, u, ban, state=fsrs.State.Learning)
    assert client.get("/api/twins/today").json() == {"round": None}


def test_today_offers_a_round_once_every_word_is_known(client, db):
    u = me(client, db)
    know(db, u, *meals(db))
    body = client.get("/api/twins/today", headers={"Accept-Language": "fr"}).json()["round"]
    assert body["key"] == MEALS
    assert body["hook"] and "朝" in body["hook"]
    assert len(body["words"]) == 3 and len(body["questions"]) == 5
    assert body["yours"] is False


def test_a_round_changes_no_card_and_sets_the_group_calendar(client, db):
    u = me(client, db)
    know(db, u, *meals(db))
    before = [(c.id, c.due, c.stability, c.state) for c in db.query(Card).order_by(Card.id)]
    rnd = client.get("/api/twins/today").json()["round"]
    answers = [{"kind": q["kind"], "target": q["target"], "chosen": q["target"]} for q in rnd["questions"]]

    r = client.post("/api/twins/rounds", json={"key": MEALS, "source": "session", "answers": answers})

    assert r.status_code == 200, r.text
    assert r.json()["correct"] == 5 and r.json()["total"] == 5
    assert r.json()["step"] == 1 and r.json()["interval_days"] == 3
    db.expire_all()
    assert [(c.id, c.due, c.stability, c.state) for c in db.query(Card).order_by(Card.id)] == before
    assert db.query(TwinRound).one().correct == 5
    assert db.query(Event).filter_by(name="twins_round").count() == 1
    # Once a day in the session.
    assert client.get("/api/twins/today").json() == {"round": None}


def test_a_wrong_answer_brings_the_group_back_the_next_day(client, db):
    u = me(client, db)
    know(db, u, *meals(db))
    db.add(TwinGroup(user_id=u.id, key=MEALS, step=3, due=NOW - timedelta(days=1)))
    db.commit()
    rnd = client.get(f"/api/twins/{MEALS}").json()
    answers = [{"kind": q["kind"], "target": q["target"], "chosen": q["target"]} for q in rnd["questions"]]
    answers[0]["chosen"] = next(s for s in ("asagohan", "hirugohan") if s != answers[0]["target"])
    r = client.post("/api/twins/rounds", json={"key": MEALS, "source": "practice", "answers": answers}).json()
    assert r["step"] == 0 and r["interval_days"] == 1
    db.expire_all()
    assert srs.as_utc(db.query(TwinGroup).one().due) == NOW + timedelta(days=1)


def test_the_steps_expand_up_to_thirty_days(client, db):
    u = me(client, db)
    know(db, u, *meals(db))
    seen = []
    for _ in range(6):
        rnd = client.get(f"/api/twins/{MEALS}").json()
        answers = [{"kind": q["kind"], "target": q["target"], "chosen": q["target"]} for q in rnd["questions"]]
        seen.append(client.post("/api/twins/rounds", json={"key": MEALS, "source": "practice", "answers": answers})
                    .json()["interval_days"])
    assert seen == [3, 7, 14, 30, 30, 30]


def test_a_due_group_is_offered_and_a_waiting_one_is_not(client, db):
    u = me(client, db)
    know(db, u, *meals(db))
    db.add(TwinGroup(user_id=u.id, key=MEALS, step=2, due=NOW + timedelta(days=2)))
    db.commit()
    assert client.get("/api/twins/today").json() == {"round": None}
    set_now(NOW + timedelta(days=3))
    assert client.get("/api/twins/today").json()["round"]["key"] == MEALS


def test_the_learners_own_confusions_come_first_and_stay_private(client, db):
    u = me(client, db)
    meal_items = meals(db)
    gakkou = word(db, "gakkou", "学校", "がっこう", "école")
    kousha = word(db, "kousha", "校舎", "こうしゃ", "bâtiment d'école")
    know(db, u, *meal_items, gakkou, kousha)
    card = db.query(Card).filter_by(user_id=u.id, item_id=gakkou.id).one()
    db.add(AnswerLog(user_id=u.id, card_id=card.id, item_id=gakkou.id, kind="reading", typed="こうしゃ",
                     normalized="こうしゃ", verdict="wrong", confused_with_item_id=kousha.id,
                     created_at=NOW - timedelta(days=1)))
    db.commit()

    body = client.get("/api/twins/today").json()["round"]
    assert body["key"] == "gakkou+kousha" and body["yours"] is True
    listed = client.get("/api/twins").json()
    assert listed["groups"][0]["key"] == "gakkou+kousha" and listed["groups"][0]["yours"] is True

    other = me(client, db, sub="u2", name="Other")
    know(db, other, gakkou, kousha, *meal_items)
    assert all(g["key"] != "gakkou+kousha" for g in client.get("/api/twins").json()["groups"])
    assert client.get("/api/twins/gakkou+kousha").status_code == 404
    r = client.post("/api/twins/rounds", json={"key": "gakkou+kousha", "source": "practice", "answers": [
        {"kind": "word", "target": "gakkou", "chosen": "gakkou"}] * 3})
    assert r.status_code == 404


def test_a_repeated_wrong_reading_that_is_another_words_reading_makes_a_pair(client, db):
    u = me(client, db)
    kasu = word(db, "kasu", "貸す", "かす", "prêter", pos="verbe")
    kariru = word(db, "kariru-x", "借りるx", "かりる", "emprunter", pos="verbe")
    know(db, u, kasu, kariru)
    card = db.query(Card).filter_by(user_id=u.id, item_id=kariru.id).one()
    for d in (1, 2):
        db.add(AnswerLog(user_id=u.id, card_id=card.id, item_id=kariru.id, kind="reading", typed="かす",
                         normalized="かす", verdict="wrong", created_at=NOW - timedelta(days=d)))
    db.commit()
    keys = [g["key"] for g in client.get("/api/twins").json()["groups"]]
    assert "kariru-x+kasu" in keys


def test_list_shows_ready_groups_and_counts_the_waiting_ones(client, db):
    u = me(client, db)
    asa, hiru, ban = meals(db)
    assert client.get("/api/twins").json() == {"groups": [], "waiting": 0}
    know(db, u, asa)
    assert client.get("/api/twins").json()["waiting"] >= 1
    know(db, u, hiru, ban)
    body = client.get("/api/twins").json()
    g = next(g for g in body["groups"] if g["key"] == MEALS)
    assert g["due_now"] is True and g["origin"] == "curated"
    assert [w["jp"] for w in g["words"]] == ["朝ご飯", "昼ご飯", "晩ご飯"]


def test_practice_needs_a_ready_group(client, db):
    u = me(client, db)
    asa, hiru, ban = meals(db)
    assert client.get("/api/twins/nope+nada").status_code == 404
    know(db, u, asa, hiru)
    assert client.get(f"/api/twins/{MEALS}").status_code == 409
    know(db, u, ban)
    assert client.get(f"/api/twins/{MEALS}").status_code == 200


def test_rounds_are_judged_within_the_group(client, db):
    u = me(client, db)
    know(db, u, *meals(db))
    outside = [{"kind": "word", "target": "asagohan", "chosen": "sushi"}] * 3
    assert client.post("/api/twins/rounds", json={"key": MEALS, "source": "session", "answers": outside}).status_code == 422
    too_few = [{"kind": "word", "target": "asagohan", "chosen": "asagohan"}] * 2
    assert client.post("/api/twins/rounds", json={"key": MEALS, "source": "session", "answers": too_few}).status_code == 422


def test_the_switch_off_hides_everything(client, db):
    u = me(client, db)
    know(db, u, *meals(db))
    client.patch("/api/me/settings", json={"flags": {"twins": False}})
    assert client.get("/api/twins/today").json() == {"round": None}
    assert client.get("/api/twins").status_code == 403
    assert client.get(f"/api/twins/{MEALS}").status_code == 403
    ok = [{"kind": "word", "target": "asagohan", "chosen": "asagohan"}] * 3
    assert client.post("/api/twins/rounds", json={"key": MEALS, "source": "practice", "answers": ok}).status_code == 403


def test_the_twins_switch_is_on_by_default(client, db):
    me(client, db)
    assert client.get("/api/me").json()["flags"]["twins"] is True


# New words: never two twins on the same day ------------------------------------------------------------------------


def _new_slugs(client):
    return [c["item"]["slug"] for c in client.post("/api/session/start").json()["new"]]


def test_two_twins_never_come_as_new_words_on_the_same_day(client, db):
    u = me(client, db)
    u.new_per_day = 3
    db.commit()
    meals(db)  # three twins, next to each other in frequency
    word(db, "neko-n", "猫", "ねこ", "chat")
    word(db, "inu-n", "犬", "いぬ", "chien")
    assert _new_slugs(client) == ["asagohan", "neko-n", "inu-n"]  # the other meals wait

    set_now(NOW + timedelta(days=1))
    # A twin met yesterday no longer holds one back, but two twins still never come the same day.
    assert [s for s in _new_slugs(client) if s.endswith("gohan")] == ["hirugohan"]


def test_new_words_are_unchanged_with_the_switch_off(client, db):
    u = me(client, db)
    u.new_per_day = 3
    db.commit()
    client.patch("/api/me/settings", json={"flags": {"twins": False}})
    meals(db)
    word(db, "neko-n", "猫", "ねこ", "chat")
    assert _new_slugs(client) == ["asagohan", "hirugohan", "bangohan"]

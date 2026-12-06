"""Les épisodes (flag episodes): the switch, the weekly rhythm (after the session, one new a week, the previous one
finished, the season; never the words: a beginner follows the weekly rhythm), replays always open, the choices judged by the server (the right one told
after two misses), no FSRS row ever written, and the content checks."""
import copy
import json
import shutil
from datetime import datetime, timedelta, timezone

import pytest

from app.content import episodes as content
from app.content import monde as world
from app.content.schema import ContentError
from app.models import Card, DayLog, EpisodeView, Event, Item, ReviewLog, User
from app.services import days, srs

NOW = datetime(2026, 12, 6, 17, 30, tzinfo=timezone.utc)  # a winter evening in Paris
clock = {"now": NOW}


@pytest.fixture(autouse=True)
def fixed_now():
    from app.main import app
    from app.services.clock import get_now

    clock["now"] = NOW
    app.dependency_overrides[get_now] = lambda: clock["now"]
    yield


@pytest.fixture
def synced(db):
    from app.content.sync import DEFAULT_CONTENT_DIR, sync

    sync(db, DEFAULT_CONTENT_DIR)
    db.commit()
    return db


def me(client, db, sub="u1", name="Brian") -> User:
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {"sub": sub, "given_name": name}
    client.get("/api/me")
    return db.query(User).filter_by(sub=sub).one()


def session_done(db, user):
    db.add(DayLog(user_id=user.id, day=days.today(clock["now"])))
    db.commit()


def know(db, user, slugs, kind=srs.MEANING, **card):
    items = {i.slug: i for i in db.query(Item).filter(Item.slug.in_(slugs))}
    for slug in slugs:
        db.add(Card(user_id=user.id, item_id=items[slug].id, kind=kind, state=card.get("state", 2),
                    stability=card.get("stability", 3.0), due=clock["now"] + timedelta(days=3),
                    introduced_at=clock["now"] - timedelta(days=10), verified=card.get("verified", False)))
    db.commit()


def status(client, ep_id):
    for arc in client.get("/api/episodes").json()["arcs"]:
        for e in arc["episodes"]:
            if e["id"] == ep_id:
                return e
    return None


def play_through(client, ep_id):
    """Begins an episode, answers each choice with its right option, finishes it."""
    assert client.post(f"/api/episodes/{ep_id}/start").status_code == 200
    ep = content.content().episodes[ep_id]
    for _, beat in ep.beats():
        if beat.choose:
            right = next(o.id for o in beat.choose.options if o.ok)
            r = client.post(f"/api/episodes/{ep_id}/choices/{beat.id}", json={"answer": right})
            assert r.status_code == 200 and r.json()["ok"], r.text
    assert client.post(f"/api/episodes/{ep_id}/finish").status_code == 200


# ---------------------------------------------------------------- switch and rhythm


def test_switched_off_is_403_everywhere(client, synced):
    me(client, synced)
    assert client.patch("/api/me/settings", json={"flags": {"episodes": False}}).status_code == 200
    assert client.get("/api/episodes").status_code == 403
    assert client.get("/api/episodes/hiver-1").status_code == 403
    assert client.post("/api/episodes/hiver-1/start").status_code == 403
    assert client.post("/api/episodes/hiver-1/finish").status_code == 403
    assert client.get("/api/me").json()["flags"]["episodes"] is False


def test_the_first_episode_waits_for_the_session_and_can_be_read_before(client, synced):
    me(client, synced)
    first = status(client, "hiver-1")
    assert first["status"] == "wait" and first["wait"] == {"reason": "session"}
    assert first["title_jp"] == "雪の駅"
    later = status(client, "hiver-2")
    assert later == {"id": "hiver-2", "n": 2, "status": "later"}  # no title, no summary before its time
    assert client.get("/api/episodes/hiver-1").status_code == 200
    assert client.post("/api/episodes/hiver-1/start").status_code == 409
    assert client.get("/api/episodes/hiver-2").status_code == 409


def test_the_episode_never_gives_the_right_option_away(client, synced):
    me(client, synced)
    body = client.get("/api/episodes/hiver-1").json()
    choices = [b["choose"] for s in body["scenes"] for b in s["beats"] if "choose" in b]
    assert choices
    raw = json.dumps(choices, ensure_ascii=False)
    assert '"ok"' not in raw and "reply" not in raw
    assert body["cast"]["kon"]["name_jp"] == "コン" and body["cast"]["kon"]["parts"]["tail"] == "kon-tail"
    gare = body["scenes"][0]["decor"]["props"][1]
    assert gare["art"] == "eki" and gare["w"] == 256 and gare["lights"] and gare["name"]["fr"] == "la gare"


def test_lines_carry_the_worlds_audio_key(client, synced):
    me(client, synced)
    body = client.get("/api/episodes/hiver-2").status_code
    assert body == 409
    body = client.get("/api/episodes/hiver-1").json()
    first = body["scenes"][0]["beats"][0]["line"]
    kon = world.content().npcs["kon"]
    text = world.spoken(world.Line.model_validate({"who": "kon", "seg": [{"t": "コン"}, {"t": "！"}, {"t": " "},
                                                                               {"t": "コン"}, {"t": "！"}],
                                                   "fr": "x", "en": "x"}))
    assert first["audio"] == f"kon/{world.audio_key('kon', kon.voice, text)}"
    # A line of punctuation alone is never voiced.
    ep2 = content.content().episodes["hiver-2"]
    silent = [line for line in ep2.lines() if world.is_punct(world.spoken(line))]
    assert silent


def test_one_new_episode_a_week_once_the_previous_is_finished(client, synced):
    user = me(client, synced)
    session_done(synced, user)
    assert status(client, "hiver-1")["status"] == "open"
    assert client.post("/api/episodes/hiver-1/start").status_code == 200
    assert status(client, "hiver-1")["status"] == "seen"
    assert status(client, "hiver-2")["wait"] == {"reason": "previous"}
    play_through(client, "hiver-1")
    second = status(client, "hiver-2")
    assert second["wait"] == {"reason": "week", "on": "2026-12-13"}
    # A week later, after the session: open, though this learner has not one card (every word is glossed).
    clock["now"] = NOW + timedelta(days=7)
    session_done(synced, user)
    assert synced.query(Card).filter_by(user_id=user.id).count() == 0
    assert status(client, "hiver-2")["status"] == "open"
    assert client.get("/api/episodes/hiver-2").status_code == 200
    assert client.post("/api/episodes/hiver-2/start").status_code == 200


def test_a_beginner_gets_each_episode_on_the_weekly_rhythm_with_every_word_glossed(client, synced):
    """Brian with a handful of cards: the words never hold an episode back, and each word of a line carries its
    reading and its meaning for the gloss."""
    user = me(client, synced)
    know(synced, user, ["eki", "samui"])
    session_done(synced, user)
    play_through(client, "hiver-1")
    clock["now"] = NOW + timedelta(days=6, hours=4)  # 22:30 on the 12th in Paris: a week is counted in Paris days
    session_done(synced, user)
    assert status(client, "hiver-2")["wait"] == {"reason": "week", "on": "2026-12-13"}
    clock["now"] = datetime(2026, 12, 12, 23, 30, tzinfo=timezone.utc)  # 00:30 on the 13th in Paris
    session_done(synced, user)
    assert status(client, "hiver-2")["status"] == "open"
    body = client.get("/api/episodes/hiver-2").json()
    segs = [sg for sc in body["scenes"] for b in sc["beats"] if "line" in b for sg in b["line"]["seg"] if sg.get("s")]
    assert segs and all(sg.get("g") for sg in segs)
    assert all(sg.get("r") for sg in segs if any("\u4e00" <= ch <= "\u9fff" for ch in sg["t"]))


def test_a_new_episode_waits_for_the_session_but_a_replay_never_does(client, synced):
    user = me(client, synced)
    session_done(synced, user)
    play_through(client, "hiver-1")
    clock["now"] = NOW + timedelta(days=1)  # no session yet today
    r = client.post("/api/episodes/hiver-1/start")
    assert r.status_code == 200 and r.json() == {"id": "hiver-1", "plays": 2, "finished": True}
    assert status(client, "hiver-1")["plays"] == 2


def test_an_arc_out_of_season(client, synced):
    user = me(client, synced)
    clock["now"] = datetime(2027, 4, 10, 12, 0, tzinfo=timezone.utc)
    assert client.get("/api/episodes").json()["arcs"] == []  # never begun: not listed
    assert client.get("/api/episodes/hiver-1").status_code == 409
    clock["now"] = NOW
    session_done(synced, user)
    play_through(client, "hiver-1")
    clock["now"] = datetime(2027, 4, 10, 12, 0, tzinfo=timezone.utc)
    session_done(synced, user)
    arcs = client.get("/api/episodes").json()["arcs"]
    assert [a["id"] for a in arcs] == ["hiver"]
    assert arcs[0]["episodes"][0]["status"] == "done"
    assert arcs[0]["episodes"][1]["wait"] == {"reason": "season"}
    assert client.post("/api/episodes/hiver-1/start").status_code == 200  # a replay, out of season


def test_an_episode_dated_in_its_season(client, synced, monkeypatch):
    from app.services import episodes as service

    user = me(client, synced)
    session_done(synced, user)
    lib = content.content()
    dated = lib.model_copy(deep=True)
    dated.episodes["hiver-1"].opens = "12-31"
    monkeypatch.setattr(content, "content", lambda: dated)
    assert status(client, "hiver-1")["wait"] == {"reason": "date", "on": "2026-12-31"}
    clock["now"] = datetime(2027, 1, 2, 18, 0, tzinfo=timezone.utc)
    session_done(synced, user)
    assert status(client, "hiver-1")["status"] == "open"
    assert service.new_episode(synced, user, clock["now"]) == {"id": "hiver-1", "title_jp": "雪の駅"}


# ---------------------------------------------------------------- choices, finish, nothing on the reviews


def test_choices_are_judged_by_the_server(client, synced):
    user = me(client, synced)
    session_done(synced, user)
    assert client.post("/api/episodes/hiver-1/choices/merci", json={"answer": "arigatou"}).status_code == 409
    assert client.post("/api/episodes/hiver-1/start").status_code == 200
    wrong = client.post("/api/episodes/hiver-1/choices/merci", json={"answer": "gomen", "attempt": 1}).json()
    assert wrong["ok"] is False and "answer" not in wrong and wrong["reply"][0]["who"] == "rai"
    wrong = client.post("/api/episodes/hiver-1/choices/merci", json={"answer": "sayonara", "attempt": 2}).json()
    assert wrong["ok"] is False and wrong["answer"] == "arigatou"
    right = client.post("/api/episodes/hiver-1/choices/merci", json={"answer": "arigatou", "attempt": 3}).json()
    assert right["ok"] is True and right["reply"][0]["fr"]
    assert client.post("/api/episodes/hiver-1/choices/merci", json={"answer": "nope"}).status_code == 422
    assert client.post("/api/episodes/hiver-1/choices/merci", json={"answer": "Bad!"}).status_code == 422
    assert client.post("/api/episodes/hiver-1/choices/nowhere", json={"answer": "arigatou"}).status_code == 404
    assert client.post("/api/episodes/nowhere/start").status_code == 404
    names = [e.name for e in synced.query(Event).filter_by(user_id=user.id)]
    assert names.count("episode_choice") == 3 and "episode_start" in names


def test_the_server_counts_the_tries_and_a_play_starts_over(client, synced):
    """A client cannot ask for the right option before missing twice (the tries it sends are ignored), and a replay
    counts its own tries."""
    user = me(client, synced)
    session_done(synced, user)
    assert client.post("/api/episodes/hiver-1/start").status_code == 200
    wrong = client.post("/api/episodes/hiver-1/choices/merci", json={"answer": "gomen", "attempt": 9}).json()
    assert wrong["ok"] is False and "answer" not in wrong
    right = client.post("/api/episodes/hiver-1/choices/merci", json={"answer": "arigatou"}).json()
    assert right["ok"] is True and "answer" not in right
    clock["now"] = NOW + timedelta(minutes=5)
    assert client.post("/api/episodes/hiver-1/start").status_code == 200  # the play starts over
    wrong = client.post("/api/episodes/hiver-1/choices/merci", json={"answer": "gomen"}).json()
    assert "answer" not in wrong
    wrong = client.post("/api/episodes/hiver-1/choices/merci", json={"answer": "gomen"}).json()
    assert wrong["answer"] == "arigatou"


def test_an_episode_is_not_finished_without_playing_it(client, synced):
    user = me(client, synced)
    session_done(synced, user)
    assert client.post("/api/episodes/hiver-1/start").status_code == 200
    assert client.post("/api/episodes/hiver-1/finish").status_code == 409
    ep = content.content().episodes["hiver-1"]
    choices = [b for _, b in ep.beats() if b.choose]
    for b in choices[:-1]:
        right = next(o.id for o in b.choose.options if o.ok)
        client.post(f"/api/episodes/hiver-1/choices/{b.id}", json={"answer": right})
    assert client.post("/api/episodes/hiver-1/finish").status_code == 409
    last = choices[-1]
    wrongs = [o.id for o in last.choose.options if not o.ok]
    for w in (wrongs * 2)[:2]:  # two misses: the right option is told, the choice is settled
        client.post(f"/api/episodes/hiver-1/choices/{last.id}", json={"answer": w})
    assert client.post("/api/episodes/hiver-1/finish").json() == {"id": "hiver-1", "first": True}
    assert status(client, "hiver-2")["wait"]["reason"] == "week"


def test_finish_once_and_nothing_touches_the_reviews(client, synced):
    user = me(client, synced)
    session_done(synced, user)
    cards, logs = synced.query(Card).count(), synced.query(ReviewLog).count()
    play_through(client, "hiver-1")
    again = client.post("/api/episodes/hiver-1/finish").json()
    assert again == {"id": "hiver-1", "first": False}
    view = synced.query(EpisodeView).filter_by(user_id=user.id).one()
    assert view.finished_at is not None and view.plays == 1
    assert synced.query(Card).count() == cards and synced.query(ReviewLog).count() == logs
    assert client.post("/api/episodes/hiver-2/finish").status_code == 409  # never begun


def test_furigana_fade_follows_the_reading_cards(client, synced):
    user = me(client, synced)
    know(synced, user, ["eki"], kind=srs.READING, state=2, stability=60.0, verified=True)
    know(synced, user, ["samui"], kind=srs.READING, state=2, stability=8.0)
    know(synced, user, ["kurai"], kind=srs.MEANING, state=2, stability=60.0, verified=True)  # meaning cards never count
    fade = client.get("/api/episodes/hiver-1").json()["fade"]
    assert fade == {"eki": "gone", "samui": "pale"}
    client.patch("/api/me/settings", json={"flags": {"furigana_fade": False}})
    assert client.get("/api/episodes/hiver-1").json()["fade"] == {}


def test_english(client, synced):
    me(client, synced)
    body = client.get("/api/episodes/hiver-1", headers={"Accept-Language": "en"}).json()
    assert body["title_fr"] == "The station in the snow"
    assert body["scenes"][0]["caption"].startswith("Evening falls")


# ---------------------------------------------------------------- content checks


def _copy(tmp_path):
    shutil.copytree(content.EPISODES_DIR, tmp_path / "episodes")
    return tmp_path / "episodes"


def _vocab():
    from app.content.monde_check import vocab
    from app.content.packs import load_packs
    from app.content.schema import load_words

    words = load_words(content.CONTENT / "words")
    packs = load_packs(content.CONTENT / "packs", {w.slug for w in words}, {w.freq_rank for w in words})
    return vocab(words, packs)


def _edit(directory, ep_id, change):
    path = directory / f"{ep_id}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def test_the_repository_episodes_pass_every_check():
    known, pack = _vocab()
    lib = content.load(content.EPISODES_DIR, world.content(), known, pack)
    assert [a.id for a in lib.arcs] == ["hiver"] and len(lib.arcs[0].episodes) >= 2
    assert content.warnings(lib, world.content().npcs) == []
    for ep in lib.episodes.values():
        assert len(ep.new_words) <= 2
        assert any(b.choose for _, b in ep.beats())


@pytest.mark.parametrize("change, message", [
    (lambda d: d["scenes"][0]["beats"][1]["line"]["seg"].append({"t": "ねこ", "s": "no-such-word"}), "unknown word"),
    (lambda d: d["scenes"][0]["beats"][1]["line"]["seg"].append({"t": "犬", "r": "いぬ", "s": "inu"}), "not declared"),
    (lambda d: d["scenes"][0]["beats"][1]["line"]["seg"].append({"t": "ねこ"}), "neither a word"),
    (lambda d: d.update(new_words=["monde-suzu", "monde-noren", "monde-kago"]), "new_words, 2 at most"),
    (lambda d: d.update(new_words=["eki"]), "not in the `monde` pack"),
    (lambda d: d["scenes"][0]["beats"][0]["stage"][0].update(who="tanuki"), "unknown inhabitant"),
    (lambda d: d["scenes"][0]["beats"][1]["line"].update(who="tsuru"), "speaks but is not on stage"),
    (lambda d: d["scenes"][0]["decor"]["props"][0].update(art="kon"), "unknown decor art"),
    (lambda d: d["scenes"][0]["beats"][1].update(stage=[{"prop": "nowhere", "lit": True}]), "unknown prop"),
    (lambda d: d.update(quest="no-such-quest"), "unknown quest"),
])
def test_the_checks_refuse(tmp_path, change, message):
    directory = _copy(tmp_path)
    _edit(directory, "hiver-1", change)
    known, pack = _vocab()
    with pytest.raises(ContentError, match=message):
        content.load(directory, world.content(), known, pack)


def test_a_choice_needs_a_right_option_and_a_beat_one_thing(tmp_path):
    directory = _copy(tmp_path)

    def no_right(d):
        for o in d["scenes"][0]["beats"][9]["choose"]["options"]:
            o["ok"] = False
    _edit(directory, "hiver-1", no_right)
    with pytest.raises(ContentError, match="right option"):
        content.load(directory, world.content())
    directory = _copy(tmp_path / "b")
    _edit(directory, "hiver-1", lambda d: d["scenes"][0]["beats"][0].update(
        choose=copy.deepcopy(d["scenes"][0]["beats"][9]["choose"]), id="x"))
    with pytest.raises(ContentError, match="a line or a choice"):
        content.load(directory, world.content())


def test_every_episode_is_in_an_arc(tmp_path):
    directory = _copy(tmp_path)
    arcs = json.loads((directory / "arcs.json").read_text(encoding="utf-8"))
    arcs[0]["episodes"] = ["hiver-1"]
    (directory / "arcs.json").write_text(json.dumps(arcs, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ContentError, match="in no arc"):
        content.load(directory, world.content())


def test_the_episodes_check_command(capsys):
    assert content.main(["--lines"]) == 0
    out = capsys.readouterr().out
    assert "episodes-check: ok" in out and "雪" in out


def test_et_maintenant_offers_a_new_episode_in_its_turn(client, synced):
    user = me(client, synced)
    assert client.get("/api/suggestions").json() == {"done": False, "items": []}
    session_done(synced, user)
    items = client.get("/api/suggestions").json()["items"]
    found = [s for s in items if s["id"] == "episode"]
    assert found == [{"id": "episode", "kind": "useful", "feature": "episodes", "href": "#/episodes/hiver-1",
                      "vars": {"title": "雪の駅"}}]
    play_through(client, "hiver-1")
    assert not [s for s in client.get("/api/suggestions").json()["items"] if s["id"] == "episode"]
    client.patch("/api/me/settings", json={"flags": {"episodes": False}})
    assert not [s for s in client.get("/api/suggestions").json()["items"] if s["id"] == "episode"]

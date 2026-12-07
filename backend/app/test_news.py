"""Les nouveautés: backend/content/news.json (its checks), GET /api/news, POST /api/news/seen and `news_unseen` of
GET /api/me and GET /api/home."""
import copy
import json
from datetime import date, datetime, timezone

import pytest

from app.content import news as news_content
from app.content.schema import ContentError
from app.models import User
from app.services import news as service

REAL = json.loads(news_content.NEWS_FILE.read_text(encoding="utf-8"))
OLD = datetime(2026, 11, 1, 9, 0, tzinfo=timezone.utc)  # an account made before every entry


def entry(**over):
    base = {
        "id": "x", "date": "2026-12-06", "version": "0.28.0", "kind": "nouveau",
        "title_fr": "Titre", "title_en": "Title",
        "text_fr": "Une phrase assez longue pour passer.", "text_en": "A sentence long enough to pass.",
    }
    return {**base, **over}


def me(client, db, sub="u1", created=OLD):
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {"sub": sub, "given_name": "Brian"}
    client.get("/api/me")
    user = db.query(User).filter_by(sub=sub).one()
    user.created_at = created
    db.commit()
    return user


# ---------------------------------------------------------------- the file


def test_the_real_file_is_valid_and_sorted_newest_first():
    content = news_content.load()
    assert len(content.entries) >= 10
    versions = [news_content.semver(e.version) for e in content.entries]
    dates = [e.date for e in content.entries]
    assert versions == sorted(versions, reverse=True)
    assert dates == sorted(dates, reverse=True)
    assert len(set(content.ids)) == len(content.ids)


def test_the_real_file_versions_and_dates_are_well_formed():
    for e in REAL["entries"]:
        assert news_content.SEMVER_RE.fullmatch(e["version"]), e["id"]
        datetime.strptime(e["date"], "%Y-%m-%d")
        assert "—" not in json.dumps(e, ensure_ascii=False)


@pytest.mark.parametrize("bad", [
    {"version": "0.28"}, {"version": "v0.28.0"}, {"version": "01.2.3"},
    {"date": "06/12/2026"}, {"date": "2026-12-6"}, {"date": "2026-13-01"},
    {"kind": "news"}, {"link": "https://example.com"}, {"link": "#atelier"}, {"labo": "nope"},
    {"action": "launch"}, {"id": "Bad Id"}, {"title_fr": "Un titre — long"}, {"text_fr": "court"},
])
def test_a_wrong_entry_is_refused(bad):
    with pytest.raises(ContentError):
        news_content.validate({"entries": [entry(**bad)]})


def test_order_and_duplicates_are_checked():
    with pytest.raises(ContentError, match="newest first"):
        news_content.validate({"entries": [entry(id="a", version="0.27.0"), entry(id="b", version="0.28.0")]})
    with pytest.raises(ContentError, match="newest first"):
        news_content.validate({"entries": [entry(id="a", date="2026-12-05"), entry(id="b", date="2026-12-06")]})
    with pytest.raises(ContentError, match="duplicate"):
        news_content.validate({"entries": [entry(id="a"), entry(id="a")]})


def test_links_labo_and_actions_known_are_taken():
    content = news_content.validate({"entries": [
        entry(id="a", link="#/ecrire/dictee?kanji=水", labo="atelier", action="level_offer"),
        entry(id="b", link="#/atelier", version="0.27.0"),
    ]})
    assert content.entries[0].action == "level_offer"


def test_the_content_sync_checks_the_file(tmp_path):
    from app.content import sync as sync_module

    data = copy.deepcopy(REAL)
    data["entries"][0]["version"] = "nonsense"
    (tmp_path / "news.json").write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ContentError):
        news_content.load(tmp_path / "news.json")
    assert "news_content.load(content_dir / \"news.json\")" in open(sync_module.__file__, encoding="utf-8").read()


# ---------------------------------------------------------------- the API


def test_get_news_lists_every_entry_new_for_an_old_account(client, db):
    me(client, db)
    res = client.get("/api/news")
    assert res.status_code == 200
    body = res.json()
    assert [e["id"] for e in body["entries"]] == [e["id"] for e in REAL["entries"]]
    assert body["unseen"] == len(REAL["entries"])
    assert all(e["new"] for e in body["entries"])
    first = body["entries"][0]
    assert set(first) == {"id", "date", "version", "kind", "title_fr", "text_fr", "link", "labo", "action", "new"}


def test_get_news_answers_in_the_learners_language(client, db):
    user = me(client, db)
    user.language = "en"
    db.commit()
    body = client.get("/api/news").json()
    real = {e["id"]: e for e in REAL["entries"]}
    for e in body["entries"]:
        assert e["title_fr"] == real[e["id"]]["title_en"]


def test_seen_counts_down_to_zero_on_every_device(client, db):
    me(client, db)
    assert client.get("/api/me").json()["news_unseen"] == len(REAL["entries"])
    res = client.post("/api/news/seen")
    assert res.status_code == 200
    assert res.json() == {"unseen": 0}
    assert client.get("/api/me").json()["news_unseen"] == 0
    body = client.get("/api/news").json()
    assert body["unseen"] == 0 and not any(e["new"] for e in body["entries"])


def test_a_new_entry_after_seen_counts_again(client, db, monkeypatch):
    user = me(client, db)
    client.post("/api/news/seen")
    fresh = news_content.validate({"entries": [entry(id="fresh", version="9.0.0", date="2027-01-01"), *REAL["entries"]]})
    monkeypatch.setattr(news_content, "content", lambda: fresh)
    db.refresh(user)
    assert client.get("/api/me").json()["news_unseen"] == 1
    news = client.get("/api/news").json()
    assert [e["id"] for e in news["entries"] if e["new"]] == ["fresh"]


def test_a_newcomer_is_not_greeted_with_the_whole_history(client, db):
    # Created the evening of the newest entry's day: every entry is on or before the account's first day.
    newest = max(date.fromisoformat(e["date"]) for e in REAL["entries"])
    me(client, db, created=datetime(newest.year, newest.month, newest.day, 20, 0, tzinfo=timezone.utc))
    assert client.get("/api/me").json()["news_unseen"] == 0
    assert client.get("/api/news").json()["unseen"] == 0


def test_home_carries_the_count_in_me(client, db):
    me(client, db)
    from app.services.clock import get_now
    from app.main import app

    app.dependency_overrides[get_now] = lambda: datetime(2026, 12, 6, 10, 0, tzinfo=timezone.utc)
    body = client.get("/api/home").json()
    assert body["me"]["news_unseen"] == len(REAL["entries"])


def test_unseen_count_never_breaks_me(monkeypatch):
    def broken():
        raise ContentError("broken")

    monkeypatch.setattr(news_content, "content", broken)
    assert service.unseen_count(User(sub="x", display_name="x")) == 0


def test_seen_on_an_older_release_keeps_a_newer_ones_ids_bounded(client, db, monkeypatch):
    """A rollout: seen on the new release, then on a pod still on the old file. The newer entry stays seen, and the
    list never grows past the file plus KEEP_UNKNOWN ids."""
    user = me(client, db)
    newer = news_content.validate({"entries": [entry(id="fresh", version="9.0.0", date="2027-01-01"), *REAL["entries"]]})
    monkeypatch.setattr(news_content, "content", lambda: newer)
    client.post("/api/news/seen")
    monkeypatch.setattr(news_content, "content", lambda: news_content.validate(REAL))
    client.post("/api/news/seen")
    monkeypatch.setattr(news_content, "content", lambda: newer)
    db.refresh(user)
    assert client.get("/api/me").json()["news_unseen"] == 0

    user.news_seen = [f"gone-{i}" for i in range(100)]
    db.commit()
    client.post("/api/news/seen")
    db.refresh(user)
    assert len(user.news_seen) == len(newer.entries) + service.KEEP_UNKNOWN


def test_seen_twice_writes_once(client, db, monkeypatch):
    user = me(client, db)
    client.post("/api/news/seen")
    db.refresh(user)
    first = list(user.news_seen)
    commits = []
    monkeypatch.setattr(type(db), "commit", lambda self: commits.append(1))
    assert client.post("/api/news/seen").json() == {"unseen": 0}
    assert commits == [] and user.news_seen == first

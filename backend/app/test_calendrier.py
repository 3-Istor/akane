"""Le calendrier d'Akane: the content checker, the day's sekki, kō and event, the "?" sheets and the decor switch."""
import copy
import json
from datetime import date, datetime, timezone

import pytest

from app.content import calendrier as content
from app.content.schema import ContentError
from app.services import calendrier as service


def at(day: str, hour: int = 10):
    """A moment of a Paris day (UTC+1 in winter, +2 in summer: noon UTC is the same Paris day either way)."""
    y, m, d = map(int, day.split("-"))
    return datetime(y, m, d, hour, 0, tzinfo=timezone.utc)


@pytest.fixture
def now():
    from app.main import app
    from app.services.clock import get_now

    holder = {"value": at("2026-12-06")}
    app.dependency_overrides[get_now] = lambda: holder["value"]
    yield holder
    app.dependency_overrides.pop(get_now, None)


def raw():
    return json.loads(content.CALENDAR_FILE.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- the content


def test_the_file_passes_its_checker_with_the_words():
    data = content.load(words=content._word_forms(content.CONTENT))
    assert len(data["sekki"]) == 24 and len(data["ko"]) == 72
    ids = {e["id"] for e in data["events"]}
    assert ids == {"shogatsu", "hatsu_uma", "setsubun", "hinamatsuri", "hanami", "kodomo", "tsuyu", "tanabata",
                   "obon", "tsukimi", "momiji", "shichigosan", "toji", "omisoka"}
    # Every festival has its dates in both years the app shows.
    for e in data["events"]:
        assert {"2026", "2027"} <= set(e["dates"]), e["id"]


def test_the_sekki_start_on_the_naoj_dates():
    cal = content.calendar()
    # 立春 2026: 4 February 05:02 JST (暦要項); 春分 2027: 21 March; 冬至 2026: 22 December.
    assert content.ko_on(date(2026, 2, 4))[0] == 1 and content.ko_on(date(2026, 2, 3))[0] == 72
    assert cal["sekki_by_n"][content.ko_on(date(2027, 3, 21))[0]]["jp"] == "春分"
    assert cal["sekki_by_n"][content.ko_on(date(2027, 3, 20))[0]]["jp"] == "啓蟄"
    assert content.ko_on(date(2026, 12, 22))[0] == 64


@pytest.mark.parametrize("change, message", [
    (lambda d: d["ko_dates"].pop(40), "does not follow"),
    (lambda d: d["naoj"]["2026"].__setitem__("risshun", "2026-02-05 05:02"), "risshun"),
    (lambda d: d["events"][0].__setitem__("button", "dragon"), "unknown button"),
    (lambda d: d["events"][0]["words"].append({"jp": "雪", "reading": "ゆき", "fr": "neige", "en": "snow", "slug": "nope"}),
     "unknown word"),
    (lambda d: d["events"][0]["sources"][0].__setitem__("url", "http://example.org"), "https URL"),
    (lambda d: d["events"][1]["facts"].pop() and d["events"][1]["facts"].pop(), "2 or 3 facts"),
    (lambda d: d["events"][2].__setitem__("what_fr", "Un tiret — long"), "em dash"),
    (lambda d: d["events"][3]["dates"]["2026"].__setitem__("day", "2026-04-01"), "start <= day <= end"),
    (lambda d: d["events"][4].__setitem__("branch", None), "branch"),
])
def test_the_checker_refuses_a_broken_file(change, message):
    data = raw()
    change(data)
    with pytest.raises(ContentError, match=message):
        content.validate(copy.deepcopy(data), content._word_forms(content.CONTENT))


# ---------------------------------------------------------------- the day


def test_today_is_小雪_橘始黄_with_no_event():
    out = service.on_day(date(2026, 12, 6), "fr")
    assert out["sekki"] == {"id": "shosetsu", "jp": "小雪", "reading": "しょうせつ", "name": "Petite neige"}
    assert out["ko"]["jp"] == "橘始黄" and (out["ko"]["start"], out["ko"]["end"]) == ("2026-12-02", "2026-12-06")
    assert out["season"] == "hiver" and out["branch"] == "tsubaki" and out["event"] is None
    # The next day, the next sekki.
    nxt = service.on_day(date(2026, 12, 7), "en")
    assert nxt["sekki"]["name"] == "Greater snow" and nxt["ko"]["jp"] == "閉塞成冬"


def test_one_event_at_a_time_a_festival_beats_a_season():
    # Tanabata (1 to 7 July) inside tsuyu (7 June to 19 July).
    assert service.on_day(date(2026, 7, 3), "fr")["event"]["id"] == "tanabata"
    assert service.on_day(date(2026, 7, 8), "fr")["event"]["id"] == "tsuyu"
    # Ōmisoka inside the New Year's decor (28 December to 7 January).
    assert service.on_day(date(2026, 12, 31), "fr")["event"]["id"] == "omisoka"
    assert service.on_day(date(2026, 12, 30), "fr")["event"]["id"] == "shogatsu"
    # Shichi-go-san inside momiji.
    assert service.on_day(date(2026, 11, 15), "fr")["event"]["id"] == "shichigosan"
    assert service.on_day(date(2026, 11, 20), "fr")["event"]["id"] == "momiji"
    # Hatsu-uma is the first Day of the Horse of February: 1 February 2026, 8 February 2027.
    assert service.on_day(date(2026, 2, 1), "fr")["event"]["id"] == "hatsu_uma"
    assert service.on_day(date(2027, 2, 8), "fr")["event"]["id"] == "hatsu_uma"
    # Tsukimi: 25 September 2026, 15 September 2027 (NAOJ).
    assert service.on_day(date(2026, 9, 25), "fr")["event"]["day"] == "2026-09-25"
    assert service.on_day(date(2027, 9, 15), "fr")["event"]["id"] == "tsukimi"


def test_kon_greets_on_the_events_own_day_only():
    first = service.on_day(date(2027, 1, 1), "fr")["event"]
    assert first["id"] == "shogatsu" and first["greeting"] == {"jp": "あけまして おめでとう！", "text": "Bonne année, {name} !"}
    assert service.on_day(date(2027, 1, 2), "fr")["event"]["greeting"] is None
    assert service.on_day(date(2026, 12, 29), "fr")["event"]["greeting"] is None
    # With the decor off, the event is still named, with no greeting.
    off = service.on_day(date(2027, 1, 1), "fr", decor=False)
    assert off["event"]["id"] == "shogatsu" and off["event"]["greeting"] is None and off["decor"] is False


def test_outside_the_stored_years_there_is_no_almanac():
    assert service.on_day(date(2024, 6, 1), "fr") is None
    assert service.on_day(date(2029, 6, 1), "fr") is None


# ---------------------------------------------------------------- the API


def test_get_calendar_answers_the_paris_day_in_the_learners_language(client, as_user, now):
    as_user()
    r = client.get("/api/calendar")
    assert r.status_code == 200
    assert r.json()["ko"]["jp"] == "橘始黄" and r.json()["decor"] is True
    now["value"] = at("2026-07-07")
    body = client.get("/api/calendar", headers={"Accept-Language": "en"}).json()
    assert body["event"]["id"] == "tanabata" and body["event"]["greeting"]["text"] == "And you, what's your wish?"
    assert body["event"]["backdrop"] == "A" and body["event"]["button"] == "lantern"


def test_the_decor_switch_turns_the_greeting_off(client, as_user, now):
    as_user()
    now["value"] = at("2026-09-25")
    assert client.get("/api/calendar").json()["event"]["greeting"] is not None
    assert client.patch("/api/me/settings", json={"flags": {"fete_decor": False}}).status_code == 200
    body = client.get("/api/calendar").json()
    assert body["decor"] is False and body["event"]["id"] == "tsukimi" and body["event"]["greeting"] is None
    assert client.get("/api/home").json()["calendar"] == body


def test_a_sheet_tells_what_a_festival_is(client, as_user, now):
    as_user()
    r = client.get("/api/calendar/setsubun")
    assert r.status_code == 200
    sheet = r.json()
    assert sheet["jp"] == "節分" and sheet["dates"] == {"start": "2027-02-02", "end": "2027-02-03", "day": "2027-02-03"}
    assert len(sheet["facts"]) == 3 and all(s["url"].startswith("https://") for s in sheet["sources"])
    en = client.get("/api/calendar/tsukimi", headers={"Accept-Language": "en"}).json()
    assert en["name"] == "Tsukimi, the autumn moon" and {"jp": "月", "reading": "つき", "meaning": "moon", "slug": "tsuki"} in en["words"]


def test_the_almanac_sheet_names_the_days_sekki_and_ko(client, as_user, now):
    as_user()
    sheet = client.get("/api/calendar/almanac").json()
    assert sheet["kind"] == "almanac" and sheet["sekki"]["jp"] == "小雪" and sheet["ko"]["jp"] == "橘始黄"
    assert client.get("/api/calendar/dragon").status_code == 404


def test_the_calendar_needs_a_login(client):
    assert client.get("/api/calendar").status_code == 401
    assert client.get("/api/calendar/almanac").status_code == 401

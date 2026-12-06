"""Le calendrier d'Akane: the 24 sekki, the 72 kō and the festivals of the Japanese year, with real dates per year.

`backend/content/calendrier.json` is read at runtime (never synced to the database) and validated by the content sync:
the kō follow each other without a gap, each sekki starts on the NAOJ's date of the 暦要項 stored beside them
(`naoj`), every festival has its texts in both languages, its sources, known words and dates inside their year.
Nothing is computed at runtime: the dates are proposed offline by tools/calendar/propose_dates.py and checked by hand.
Design: docs/superpowers/specs/2026-12-06-calendrier-design.md."""
from __future__ import annotations

import json
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

from app.content.schema import EM_DASH, ContentError

CONTENT = Path(__file__).resolve().parents[2] / "content"
CALENDAR_FILE = CONTENT / "calendrier.json"
YEARS = ("2026", "2027")  # each must be covered by the kō and hold every festival (or say why not in the design)
SEASONS = ("printemps", "ete", "automne", "hiver")
BRANCHES = ("ume", "momo", "sakura", "fuji", "ajisai", "asagao", "susuki", "momiji", "tsubaki")
BUTTONS = ("branch", "sun", "window", "lantern", "suzu", "taiko", "mask")
BACKDROPS = ("A", "B", "C-hanami", "C-momiji")
KINDS = ("festival", "season")
EVENT_KEYS = {"id", "kind", "priority", "jp", "reading", "name_fr", "name_en", "backdrop", "button", "branch",
              "greeting", "what_fr", "what_en", "how_fr", "how_en", "facts", "words", "sources", "dates"}
ALMANAC_KEYS = {"what_fr", "what_en", "how_fr", "how_en", "facts", "words", "sources"}
MAX_TEXT = 320
MAX_GREETING = 40


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)


def _day(value, label: str, errors: list[str]) -> date | None:
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        errors.append(f"{label}: not a date: {value!r}")
        return None


def _texts(entry: dict, label: str, errors: list[str], words: dict[str, str] | None) -> None:
    """The culture sheet: what, how, 2 or 3 facts, 2 to 6 words, 1 to 4 sources with an https URL."""
    for key in ("what_fr", "what_en", "how_fr", "how_en"):
        if not isinstance(entry.get(key), str) or not entry[key].strip() or len(entry[key]) > MAX_TEXT:
            errors.append(f"{label}: {key} must be a text of 1 to {MAX_TEXT} characters")
    facts = entry.get("facts")
    if not isinstance(facts, list) or not 2 <= len(facts) <= 3:
        errors.append(f"{label}: 2 or 3 facts")
    else:
        for n, f in enumerate(facts):
            if not isinstance(f, dict) or set(f) != {"fr", "en"} or not all(isinstance(f[k], str) and f[k] for k in f):
                errors.append(f"{label}: fact {n} needs fr and en")
            elif any(len(f[k]) > MAX_TEXT for k in f):
                errors.append(f"{label}: fact {n} longer than {MAX_TEXT}")
    ws = entry.get("words")
    if not isinstance(ws, list) or not 2 <= len(ws) <= 6:
        errors.append(f"{label}: 2 to 6 words")
    else:
        for w in ws:
            if not isinstance(w, dict) or not {"jp", "reading", "fr", "en"} <= set(w) or set(w) - {"jp", "reading", "fr", "en", "slug"}:
                errors.append(f"{label}: a word is {{jp, reading, fr, en, slug?}}")
                continue
            slug = w.get("slug")
            if slug is not None and words is not None:
                if slug not in words:
                    errors.append(f"{label}: unknown word {slug}")
                elif words[slug] != w["jp"]:
                    errors.append(f"{label}: word {slug} is written {words[slug]}, not {w['jp']}")
    sources = entry.get("sources")
    if not isinstance(sources, list) or not 1 <= len(sources) <= 4:
        errors.append(f"{label}: 1 to 4 sources")
    else:
        for s in sources:
            if not isinstance(s, dict) or set(s) != {"label", "url"} or not str(s.get("url", "")).startswith("https://"):
                errors.append(f"{label}: a source is {{label, url}} with an https URL")


def validate(data, words: dict[str, str] | None = None) -> dict:
    """`words`: slug -> written form of every Akane word, to check the words that may get a 🔊."""
    if not isinstance(data, dict):
        raise ContentError("calendrier: an object")
    errors: list[str] = []
    if any(EM_DASH in s for s in _strings(data)):
        errors.append("calendrier: em dash")

    sekki = data.get("sekki")
    if not isinstance(sekki, list) or len(sekki) != 24:
        raise ContentError("calendrier: 24 sekki")
    ids = [s.get("id") for s in sekki]
    if len(set(ids)) != 24:
        errors.append("calendrier: sekki ids must be unique")
    for s in sekki:
        if set(s) != {"id", "jp", "reading", "fr", "en", "season", "branch"}:
            errors.append(f"calendrier sekki {s.get('id')}: exactly id, jp, reading, fr, en, season, branch")
        elif s["season"] not in SEASONS or s["branch"] not in BRANCHES:
            errors.append(f"calendrier sekki {s['id']}: unknown season or branch")

    ko = data.get("ko")
    if not isinstance(ko, list) or [k.get("n") for k in ko] != list(range(1, 73)):
        raise ContentError("calendrier: 72 kō numbered 1 to 72")
    for k in ko:
        if set(k) != {"n", "jp", "reading", "fr", "en"} or not all(isinstance(k[x], str) and k[x] for x in ("jp", "reading", "fr", "en")):
            errors.append(f"calendrier kō {k.get('n')}: exactly n, jp, reading, fr, en")

    # The kō one after the other: 4 to 6 days each, numbers in a cycle, no gap over the years shown.
    rows = data.get("ko_dates")
    if not isinstance(rows, list) or not rows:
        raise ContentError("calendrier: ko_dates")
    previous = None
    starts: list[tuple[date, int]] = []
    for row in rows:
        if not isinstance(row, list) or len(row) != 2 or not isinstance(row[1], int) or not 1 <= row[1] <= 72:
            errors.append(f"calendrier ko_dates: [date, n] expected, got {row!r}")
            continue
        d = _day(row[0], "calendrier ko_dates", errors)
        if d is None:
            continue
        if previous is not None:
            gap = (d - previous[0]).days
            if not 4 <= gap <= 6:
                errors.append(f"calendrier ko_dates: {previous[0]} to {d} is {gap} days")
            if row[1] != previous[1] % 72 + 1:
                errors.append(f"calendrier ko_dates: kō {row[1]} on {d} does not follow kō {previous[1]}")
        previous = (d, row[1])
        starts.append(previous)
    if starts:
        first, last = starts[0][0], starts[-1][0]
        if first > date(int(YEARS[0]), 1, 1) or last < date(int(YEARS[-1]), 12, 27):
            errors.append(f"calendrier ko_dates: must cover {YEARS[0]} to {YEARS[-1]}")

    # Each sekki starts with its first kō, on the NAOJ's date.
    naoj = data.get("naoj")
    if not isinstance(naoj, dict):
        errors.append("calendrier: naoj, the 暦要項 dates of the sekki")
    else:
        first_ko = {d: n for d, n in starts}
        for year, table in naoj.items():
            for sid, when in table.items():
                if sid not in ids:
                    errors.append(f"calendrier naoj {year}: unknown sekki {sid}")
                    continue
                d = _day(str(when)[:10], f"calendrier naoj {year} {sid}", errors)
                n = ids.index(sid) * 3 + 1
                if d is not None and first_ko.get(d) != n:
                    errors.append(f"calendrier: sekki {sid} starts on {d} (NAOJ), kō {n} does not")
        for year in YEARS:
            if len(naoj.get(year, {})) != 24:
                errors.append(f"calendrier naoj: the 24 sekki of {year}")

    almanac = data.get("almanac")
    if not isinstance(almanac, dict) or set(almanac) != ALMANAC_KEYS:
        errors.append(f"calendrier almanac: exactly {sorted(ALMANAC_KEYS)}")
    else:
        _texts(almanac, "calendrier almanac", errors, words)

    events = data.get("events")
    if not isinstance(events, list) or not events:
        raise ContentError("calendrier: events")
    seen = set()
    for e in events:
        label = f"calendrier event {e.get('id') if isinstance(e, dict) else e!r}"
        if not isinstance(e, dict) or set(e) != EVENT_KEYS:
            errors.append(f"{label}: exactly the keys {sorted(EVENT_KEYS)}")
            continue
        if e["id"] in seen or e["id"] in ("ko", "almanac"):
            errors.append(f"{label}: duplicate or reserved id")
        seen.add(e["id"])
        if e["kind"] not in KINDS or not isinstance(e["priority"], int) or not 1 <= e["priority"] <= 3:
            errors.append(f"{label}: kind festival or season, priority 1 to 3")
        if e["button"] not in BUTTONS:
            errors.append(f"{label}: unknown button {e['button']}")
        if (e["button"] == "branch") != (e["branch"] in BRANCHES):
            errors.append(f"{label}: a branch button needs a known branch, and only it")
        if e["backdrop"] is not None and e["backdrop"] not in BACKDROPS:
            errors.append(f"{label}: unknown backdrop {e['backdrop']}")
        for key in ("jp", "reading", "name_fr", "name_en"):
            if not isinstance(e[key], str) or not e[key]:
                errors.append(f"{label}: {key}")
        g = e["greeting"]
        if not isinstance(g, dict) or set(g) != {"jp", "fr", "en"} or not all(isinstance(v, str) and 0 < len(v) <= MAX_GREETING for v in g.values()):
            errors.append(f"{label}: greeting {{jp, fr, en}} of {MAX_GREETING} characters at most")
        _texts(e, label, errors, words)
        dates = e["dates"]
        if not isinstance(dates, dict):
            errors.append(f"{label}: dates by year")
            continue
        for year, span in dates.items():
            if not isinstance(span, dict) or set(span) != {"start", "end", "day"}:
                errors.append(f"{label} {year}: {{start, end, day}}")
                continue
            start, end, day = (_day(span[k], f"{label} {year} {k}", errors) for k in ("start", "end", "day"))
            if None in (start, end, day):
                continue
            if not start <= day <= end or (end - start).days > 60:
                errors.append(f"{label} {year}: start <= day <= end, 60 days at most")
            if str(day.year) != year:
                errors.append(f"{label} {year}: its day must be in {year}")
    if errors:
        raise ContentError("\n".join(errors))
    return data


def _word_forms(content_dir: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for f in sorted((content_dir / "words").glob("*.json")):
        raw = json.loads(f.read_text(encoding="utf-8"))
        for w in raw if isinstance(raw, list) else raw.get("words", []):
            out[w["slug"]] = w["jp"]
    return out


def load(path: Path = CALENDAR_FILE, words: dict[str, str] | None = None) -> dict:
    return validate(json.loads(Path(path).read_text(encoding="utf-8")), words)


@lru_cache(maxsize=1)
def calendar() -> dict:
    """The calendar as the app reads it, with its lookups: kō starts sorted, sekki by id, events by id."""
    data = load()
    return {
        **data,
        "starts": [(date.fromisoformat(d), n) for d, n in data["ko_dates"]],
        "sekki_by_n": {i * 3 + j + 1: s for i, s in enumerate(data["sekki"]) for j in range(3)},
        "event_by_id": {e["id"]: e for e in data["events"]},
    }


def ko_on(day: date) -> tuple[int, date, date] | None:
    """The kō of `day`: its number, first and last day; None outside the stored years."""
    starts = calendar()["starts"]
    if not starts or day < starts[0][0]:
        return None
    for (d, n), nxt in zip(starts, starts[1:] + [(None, None)]):
        if nxt[0] is None:
            # The last stored kō is known to last about five days, no more.
            return (n, d, d + timedelta(days=4)) if day <= d + timedelta(days=4) else None
        if d <= day < nxt[0]:
            return n, d, nxt[0] - timedelta(days=1)
    return None


def event_on(day: date) -> tuple[dict, dict] | None:
    """The one event of `day` (the highest priority, then the one that started last) and its span that year."""
    best = None
    for e in calendar()["events"]:
        for span in e["dates"].values():
            start, end = date.fromisoformat(span["start"]), date.fromisoformat(span["end"])
            if start <= day <= end:
                key = (e["priority"], start)
                if best is None or key > best[0]:
                    best = (key, e, span)
    return (best[1], best[2]) if best else None

"""Le calendrier d'Akane on Home: the sekki and kō of the Paris day, and its one event (a festival beats a season).

`today` is the small block of GET /api/home (and GET /api/calendar): what the shrine's almanac tag, Kon's greeting,
the backdrop and the living session button need. `sheet` is the "?" sheet of an event or of the almanac (the sekki and
kō of the day). The learner's switch "Décor des fêtes" (flag `fete_decor`, on by default) only turns the event's decor
off: the event stays named in the tag and its sheet, with no props, greeting, backdrop or button of its own.
Design: docs/superpowers/specs/2026-12-06-calendrier-design.md."""
from __future__ import annotations

from datetime import date, datetime

from app.content import calendrier as content
from app.models import User
from app.services import days
from app.services.events import flags_of
from app.services.language import EN

FLAG = "fete_decor"


def _pick(entry: dict, base: str, lang: str) -> str:
    return entry[f"{base}_en"] if lang == EN else entry[f"{base}_fr"]


def decor_on(user: User) -> bool:
    return bool(flags_of(user).get(FLAG, True))


def today(user: User, now: datetime, lang: str) -> dict | None:
    """None outside the stored years (the app then shows no almanac line)."""
    return on_day(days.today(now), lang, decor=decor_on(user))


def on_day(day: date, lang: str, *, decor: bool = True) -> dict | None:
    cal = content.calendar()
    found = content.ko_on(day)
    if found is None:
        return None
    n, start, end = found
    ko = cal["ko"][n - 1]
    sekki = cal["sekki_by_n"][n]
    lang_key = "en" if lang == EN else "fr"
    out = {
        "day": day.isoformat(),
        "season": sekki["season"],
        "branch": sekki["branch"],
        "sekki": {"id": sekki["id"], "jp": sekki["jp"], "reading": sekki["reading"], "name": sekki[lang_key]},
        "ko": {"n": n, "jp": ko["jp"], "reading": ko["reading"], "name": ko[lang_key],
               "start": start.isoformat(), "end": end.isoformat()},
        "event": None,
        "decor": decor,
    }
    hit = content.event_on(day)
    if hit is not None:
        e, span = hit
        greet_day = span["day"] == day.isoformat()
        g = e["greeting"]
        out["event"] = {
            "id": e["id"],
            "kind": e["kind"],
            "jp": e["jp"],
            "reading": e["reading"],
            "name": _pick(e, "name", lang),
            "start": span["start"],
            "end": span["end"],
            "day": span["day"],
            # Kon says it on the event's own day only (Shrine), and never with the decor off.
            "greeting": {"jp": g["jp"], "text": g[lang_key]} if greet_day and decor else None,
            "backdrop": e["backdrop"],
            "button": e["button"],
            "branch": e["branch"],
        }
    return out


def sheet(key: str, day: date, lang: str) -> dict | None:
    """The "?" sheet: an event by id, or `almanac` (the sekki and kō of `day`). None when unknown."""
    cal = content.calendar()
    lang_key = "en" if lang == EN else "fr"

    def texts(entry: dict) -> dict:
        return {
            "what": _pick(entry, "what", lang),
            "how": _pick(entry, "how", lang),
            "facts": [f[lang_key] for f in entry["facts"]],
            "words": [{"jp": w["jp"], "reading": w["reading"], "meaning": w[lang_key], "slug": w.get("slug")}
                      for w in entry["words"]],
            "sources": entry["sources"],
        }

    if key == "almanac":
        block = on_day(day, lang)
        return {"kind": "almanac", "id": "almanac", "jp": "暦", "reading": "こよみ",
                "name": "The Japanese almanac" if lang == EN else "L'almanach japonais",
                "sekki": block["sekki"] if block else None, "ko": block["ko"] if block else None,
                "dates": None, **texts(cal["almanac"])}
    e = cal["event_by_id"].get(key)
    if e is None:
        return None
    # This year's when it is under way or still to come, else the next one stored.
    spans = sorted(e["dates"].values(), key=lambda s: s["start"])
    span = next((s for s in spans if s["end"] >= day.isoformat()), None)
    return {"kind": e["kind"], "id": e["id"], "jp": e["jp"], "reading": e["reading"], "name": _pick(e, "name", lang),
            "sekki": None, "ko": None, "dates": span, **texts(e)}

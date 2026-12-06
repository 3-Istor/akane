"""Le monde, les secrets (PR 5; bible-lore.md section 9, backend/content/monde/secrets.json): twenty small things
hidden in the village that each teach a word or a fact, never a reward one counts. The app knows only where they hide
(GET /api/monde/content `secrets`: a prop, an inhabitant or a place, the taps or the emote it waits for); when the
learner touches one, POST /api/monde/secrets/{id} checks here, on Paris time, whether it is there now: the right
zone, within its radius of where the learner stands (the position sent, taken only when reachable, as a `go` step),
not under the mist, its conditions (the hour, the day, the season, the weather of the village, the full moon, the
retained words...) and, for Shika, a bow made in the last EMOTE_WITHIN. Found, it is kept in progress["secrets"]
(Mes découvertes, never shown to anyone else) and said again each time it is there; not there, `{found: false}`
and the app goes on as if nothing (the inhabitant's usual line)."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.content import monde as content
from app.models import Card, Item, User, WorldPlayer
from app.services import days, events, monde, srs
from app.services.language import pick

EMOTE_WITHIN = timedelta(seconds=30)
# The world locks at midnight until the new day's session is done; Suzu speaks from 00:00 to 00:15 (bible section 9,
# secret 16). So for a learner whose session of the day just ended is done, the secrets stay reachable this long after
# midnight (the world already open on the screen), and "the last word retained of the day" reads that day.
MIDNIGHT_GRACE = "00:15"


def _target(sec: content.Secret, zone: content.Zone, now: datetime) -> tuple[float, float] | None:
    """Where the secret stands now: its prop, its place, or the spot its inhabitant stands at this hour."""
    if sec.prop:
        p = zone.prop(sec.prop)
        return (p.x, p.y) if p and monde.clock_holds(p.when, now) else None
    if sec.place:
        pl = zone.place(sec.place)
        return (pl.x, pl.y) if pl else None
    spot = next((n for n in zone.npc_spots(sec.npc) if monde.clock_holds(n.when, now)), None)
    return (spot.x, spot.y) if spot else None


def _last_retained(db: Session, user: User, now: datetime, lang: str) -> dict | None:
    """The last word retained in the day (Paris), what Suzu says at midnight: a meaning card that became solid that
    day. Just after midnight (MIDNIGHT_GRACE) the day is the one that just ended (and these few minutes)."""
    day = days.today(now)
    if _just_after_midnight(now):
        day -= timedelta(days=1)
    start = datetime.combine(day, datetime.min.time(), tzinfo=days.PARIS).astimezone(timezone.utc)
    row = db.execute(
        select(Item.slug, Item.jp, Item.reading, Item.meaning_fr, Item.meaning_en).join(Card, Card.item_id == Item.id)
        .where(Card.user_id == user.id, Card.kind == srs.MEANING, Card.verified.is_(True),
               Card.stability >= srs.SOLID_DAYS, Card.last_review >= start)
        .order_by(Card.last_review.desc()).limit(1)
    ).first()
    if row is None:
        return None
    slug, jp, reading, fr, en = row
    return {"slug": slug, "jp": jp, "reading": reading, "meaning_fr": pick(fr, en, lang)}


def _words(db: Session, slugs: set[str], lang: str) -> dict[str, dict]:
    if not slugs:
        return {}
    return {i.slug: {"slug": i.slug, "jp": i.jp, "reading": i.reading, "meaning_fr": pick(i.meaning_fr, i.meaning_en, lang)}
            for i in db.scalars(select(Item).where(Item.slug.in_(slugs)))}


def _card(sec: content.Secret, line: dict | None, word: dict | None, lang: str, found_at: str | None) -> dict:
    out = {"id": sec.id, "title_jp": sec.title_jp, "title_fr": pick(sec.title_fr, sec.title_en, lang),
           "fact": pick(sec.fact_fr, sec.fact_en, lang), "word": word, "zone": sec.zone}
    if line is not None:
        out["line"] = line
    if found_at:
        out["found_at"] = found_at
    return out


def found_out(db: Session, user: User, row: WorldPlayer, lang: str) -> list[dict]:
    """Mes découvertes: the secrets found, newest first, each with its title, word and fact (never the others')."""
    world = content.content()
    found = (row.progress or {}).get("secrets") or {}
    secrets = [world.secrets[k] for k in found if k in world.secrets]
    words = _words(db, {s.word for s in secrets if s.word}, lang)
    cards = [_card(s, None, words.get(s.word), lang, found[s.id]) for s in secrets]
    return sorted(cards, key=lambda c: c["found_at"], reverse=True)


def _just_after_midnight(now: datetime) -> bool:
    return now.astimezone(days.PARIS).strftime("%H:%M") < MIDNIGHT_GRACE


def _guard(db: Session, user: User, now: datetime) -> None:
    """The world's guard, with the minutes after midnight for a learner whose session of the ended day is done."""
    try:
        monde._guard(db, user, now)
    except monde.Locked:
        if not (_just_after_midnight(now) and monde.completed_on(db, user, days.today(now) - timedelta(days=1))):
            raise


def find(db: Session, user: User, now: datetime, secret_id: str, where, lang: str) -> dict:
    """POST /api/monde/secrets/{id}: {found: false} when it is not there now, else {found: true, first, secret}."""
    _guard(db, user, now)
    world = content.content()
    sec = world.secrets.get(secret_id)
    if sec is None:
        raise monde.NotFound()
    monde._throttle(db, user, now, "secret")
    row = monde._player(db, user, now, lock=True)
    ctx = monde.Ctx(db, user, row, now)
    if row.zone == sec.zone:
        monde._take_position(ctx, where)  # where the app stands, when reachable from the last saved position
    zone = world.zones[sec.zone]
    at = _target(sec, zone, now)
    here = row.zone == sec.zone and at is not None and \
        max(abs(row.x - at[0]), abs(row.y - at[1])) <= sec.radius + 0.5
    ok = here and not monde.under_mist(ctx, zone, at[0], at[1]) and ctx.holds(sec.when)
    if ok and sec.emote:
        made = row.emote_at is not None and now - srs.as_utc(row.emote_at) <= EMOTE_WITHIN
        ok = row.emote == sec.emote and made
    if not ok:
        db.commit()  # the position taken, if any
        return {"found": False}
    saying = next(s for s in sec.say if ctx.holds(s.when))
    line = monde._line(saying.line, lang)
    progress = dict(row.progress or {})
    found = dict(progress.get("secrets") or {})
    first = sec.id not in found
    if first:
        found[sec.id] = now.isoformat()
        progress["secrets"] = found
        row.progress = progress
        events.add_event(db, user, "monde_secret", now, feature=monde.FEATURE, props={"secret": sec.id})
    word = _words(db, {sec.word}, lang).get(sec.word) if sec.word else None
    out = {"found": True, "first": first, "secret": _card(sec, line, word, lang, found[sec.id])}
    if sec.dynamic == "last_retained":
        out["secret"]["said"] = _last_retained(db, user, now, lang)
    row.seen_at = now
    db.commit()
    return out

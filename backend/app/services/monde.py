"""Le monde d'Akane (Labo flag `monde`): the shrine and the village, the avatar walking in them, the inhabitants and
their quests, the objects that are words. Open only once the day's session is done. No currency, no points, no
FSRS: nothing here touches the reviews (the one bridge, `add_words`, gives the `monde` pack's new words a meaning
card from tomorrow, like the survival kit, only when the learner asks). Design:
docs/superpowers/specs/2026-12-05-monde.md (sections 1, 3, 4, 7, 12, 13).

Every step is judged here, never in the browser: talk (always right), choose (an option `ok`, or `ok_if` the hour
of Paris), pick (the right objects in the right number from a stall), give (from the inventory), read (the right
arrow of a sign), listen (the object Suzu named), build (the sentence put together, with the tokens of the scenes),
go (the player stands within two tiles of the step's place, in its zone, as last saved), place (a piece put in the
house where the inhabitant says: まえ, うしろ, よこ, うえ, した, なか; services/house.py). A miss never blocks: the inhabitant reacts, the right answer is shown after
two misses (lib/choice.js's rule), one tries again.

Presence of others (PR 4, services/presence.py) reads world_players by (zone, seen_at); what another learner may ever
see is {public_name, avatar, zone, x, y, facing, emote, emote_at} and, if its owner opened it, the house's placed
pieces: never `progress` nor the bag of `world_items`.
"""
import hashlib
import math
import random
import unicodedata
from datetime import date as date_, datetime, timedelta, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.content import monde as content
from app.content.packs import pack_by_slug
from app.models import Card, Item, Profile, User, WorldAction, WorldItem, WorldPlayer
from app.services import achievements, cosmetics, days, events, house, retained, srs
from app.services.language import pick, segments
from app.services.placement import _missing_items, story_word_due
from app.services.session import completed_on
from app.services.village import public_name

FEATURE = "monde"
PACK = "monde"
POSITION_EVERY = timedelta(seconds=1)  # the app sends at most one position every 2 s; a little slack here
SHOW_ANSWER_AFTER = 2  # wrong tries before the right answer is shown (lib/choice.js's rule)
# The dev server's --monde-debug (scripts/dev_server.py sets it): every quest open, POST /api/monde/debug/items.
# A module flag, never a setting: no environment variable or .env of a deployed pod can turn it on.
DEBUG = False
COVERAGE = 0.9  # share of a quest's words the learner must have met (a meaning card) for it to be offered
MAIN_EVERY = timedelta(days=7)  # at most one quest of the main thread a week (the pilot's starters apart)
WORDS_PER_DAY = 3
GO_RADIUS = 2  # a `go` step is reached within 2 tiles of its place (monde/quest.js `arrived`)
# A `go` step may carry where the app stands ({zone, x, y}): taken when it is a walkable tile of the zone one is in,
# reachable from the last saved position at this many tiles a second (the avatar walks 4), plus a little slack.
GO_REACH_PER_S = 5
GO_REACH_SLACK = 3
ROOM = "maison"  # the learner's house (zones/maison.json)
# The world's writes, counted in the database (world_actions) so the cap holds whatever pod answers: answers to the
# quests' steps and layouts of the house, per minute.
RATE = {"step": 30, "house": 30, "emote": 10, "secret": 30}
RATE_WINDOW = timedelta(minutes=1)
RATE_KEEP = timedelta(minutes=10)  # rows older than this are of no use: purged, for every learner, at each write


class SwitchedOff(Exception):
    """The learner switched the world off in the Labo."""


class Locked(Exception):
    """The day's session is not done yet."""


class NotFound(Exception):
    pass


class Invalid(Exception):
    pass


class TooSoon(Exception):
    pass


class NotYet(Exception):
    """A step after the current one, or a quest that is not open (yet)."""


class TooMany(Exception):
    """Too many writes in the last minute (world_actions)."""


def _throttle(db: Session, user: User, now: datetime, kind: str) -> None:
    """Counts this write in world_actions and refuses it past RATE[kind] in the last minute. Committed at once, so a
    refused or invalid request counts too, and the count holds across pods (the table is the only memory). The
    learner's users row is locked first (PostgreSQL's FOR UPDATE), so two requests at once on two pods count one
    after the other and never both pass at 29. Old rows of every learner go at each write: the table only ever holds
    the last few minutes of the world's writes, even for a learner who never comes back."""
    db.execute(select(User.id).where(User.id == user.id).with_for_update())
    since = now - RATE_WINDOW
    n = db.scalar(select(func.count(WorldAction.id)).where(
        WorldAction.user_id == user.id, WorldAction.kind == kind, WorldAction.created_at > since)) or 0
    if n >= RATE[kind]:
        raise TooMany()
    db.add(WorldAction(user_id=user.id, kind=kind, created_at=now))
    db.execute(delete(WorldAction).where(WorldAction.created_at < now - RATE_KEEP))
    db.commit()


def is_on(user: User) -> bool:
    return events.flags_of(user)[FEATURE]


def unlocked(db: Session, user: User, now: datetime) -> bool:
    return completed_on(db, user, days.today(now))


def _guard(db: Session, user: User, now: datetime) -> None:
    if not is_on(user):
        raise SwitchedOff()
    if not unlocked(db, user, now):
        raise Locked()


def _player(db: Session, user: User, now: datetime, lock: bool = False) -> WorldPlayer:
    # `lock`: a step answered twice at once (a double tap, two tabs) is judged one after the other, so a gift or a
    # reward is never granted twice (PostgreSQL's FOR UPDATE; SQLite writes one at a time anyway).
    row = db.get(WorldPlayer, user.id, with_for_update=lock)
    if row is None:
        world = content.content()
        zone = world.zones["sanctuaire"]
        row = WorldPlayer(user_id=user.id, zone=zone.id, x=zone.spawn.x, y=zone.spawn.y, facing=zone.spawn.facing,
                          progress={"quests": {}}, seen_at=now, updated_at=now)
        db.add(row)
        db.flush()
    return row


def _avatar(profile: Profile | None) -> dict:
    data = dict(cosmetics.DEFAULTS)
    if profile is not None:
        data.update(character=profile.character, bandana=profile.bandana, accessory=profile.accessory)
    entry = cosmetics.find("bandana", data["bandana"]) or cosmetics.find("bandana", "vermillon")
    return {"character": data["character"], "bandana": data["bandana"], "hex": entry["hex"], "accessory": data["accessory"]}


# ---------------------------------------------------------------- time of Paris

def daypart(now: datetime) -> str:
    """The same cut as lib/universe.js's daypart(), on Paris time."""
    h = now.astimezone(days.PARIS).hour
    if 5 <= h < 11:
        return "matin"
    if 11 <= h < 17:
        return "jour"
    if 17 <= h < 20:
        return "soir"
    return "nuit"


def season(now: datetime) -> str:
    m = now.astimezone(days.PARIS).month
    return "printemps" if 3 <= m <= 5 else "ete" if 6 <= m <= 8 else "automne" if 9 <= m <= 11 else "hiver"


WEEKDAYS = ("lun", "mar", "mer", "jeu", "ven", "sam", "dim")
# The village's weather of the day (PR 5), the same for every learner: seeded by the Paris day, a rainy day about
# one in five (one in three in June, the rainy season), snow on about a third of the winter days. The engine draws
# it (rain, heavier snow), and a secret waits for it (the rain cat under the kissaten's awning).
RAIN_SHARE = {"printemps": .2, "ete": .22, "automne": .22}
JUNE_RAIN = .35
SNOW_SHARE = .3


def weather(now: datetime) -> str:
    local = now.astimezone(days.PARIS)
    r = int(hashlib.sha1(f"akane-meteo|{local.date().isoformat()}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    sea = season(now)
    if sea == "hiver":
        return "neige" if r < SNOW_SHARE else "clair"
    return "pluie" if r < (JUNE_RAIN if local.month == 6 else RAIN_SHARE[sea]) else "clair"


SYNODIC = 29.530588853  # days from one new moon to the next
NEW_MOON = datetime.fromisoformat("2000-01-06T18:14:00+00:00")


def moon_age(now: datetime) -> float:
    """Days since the last new moon (0 to 29.5), the mean synodic month from a known new moon: within half a day of
    the real phase, enough for a full moon seen from the village."""
    return ((now - NEW_MOON).total_seconds() / 86400) % SYNODIC


def full_moon(now: datetime) -> bool:
    return abs(moon_age(now) - SYNODIC / 2) <= 1.0


def _clock(now: datetime) -> str:
    return now.astimezone(days.PARIS).strftime("%H:%M")


def in_hours(now: datetime, span) -> bool:
    start, end = span
    t = _clock(now)
    return start <= t < end if start < end else (t >= start or t < end)


def clock_holds(when: "content.When | None", now: datetime) -> bool:
    """The conditions on the clock and the sky only (CLOCK_KEYS): what an inhabitant's hours or a prop's `when` read."""
    if when is None:
        return True
    local = now.astimezone(days.PARIS)
    if when.daypart_in and daypart(now) not in when.daypart_in:
        return False
    if when.season_in and season(now) not in when.season_in:
        return False
    if when.date_between:
        today = local.strftime("%m-%d")
        start, end = when.date_between
        if not (start <= today <= end if start <= end else (today >= start or today <= end)):
            return False
    if when.hours and not in_hours(now, when.hours):
        return False
    if when.weekday_in and WEEKDAYS[local.weekday()] not in when.weekday_in:
        return False
    if when.weather_in and weather(now) not in when.weather_in:
        return False
    if when.full_moon is not None and full_moon(now) != when.full_moon:
        return False
    return True


# ---------------------------------------------------------------- what the learner has

class Ctx:
    """What conditions read, loaded once per request and only when asked for."""

    def __init__(self, db: Session, user: User, row: WorldPlayer, now: datetime):
        self.db, self.user, self.row, self.now = db, user, row, now
        self._inventory: dict[str, int] | None = None
        self._retained: int | None = None
        self._cards: dict[str, int] | None = None  # slug -> state of the meaning card (introduced)

    @property
    def progress(self) -> dict:
        return self.row.progress or {}

    def quest(self, quest_id: str) -> dict:
        return (self.progress.get("quests") or {}).get(quest_id) or {}

    def done(self, quest: content.Quest) -> bool:
        steps = set(self.quest(quest.id).get("steps") or [])
        return all(s.id in steps for s in quest.steps)

    def flags(self) -> set[str]:
        return set(self.progress.get("flags") or [])

    def inventory(self) -> dict[str, int]:
        if self._inventory is None:
            rows = self.db.execute(select(WorldItem.item_id, func.count(WorldItem.id))
                                   .where(WorldItem.user_id == self.user.id).group_by(WorldItem.item_id)).all()
            self._inventory = {k: int(n) for k, n in rows}
        return self._inventory

    def retained(self) -> int:
        if self._retained is None:
            self._retained = retained.words(self.db, self.user)
        return self._retained

    def card_states(self, slugs: set[str]) -> dict[str, int]:
        """slug -> the state of the learner's meaning card, for the words with one introduced (learning or more).
        The first call loads every word the quests name at once (one query for the whole state)."""
        if self._cards is None:
            self._cards, self._asked = {}, set()
        missing = set(slugs) - self._asked
        if missing:
            if not self._asked:
                missing |= {s for q in content.content().quests.values() for s in q.known_words()}
            rows = self.db.execute(
                select(Item.slug, Card.state).join(Card, Card.item_id == Item.id)
                .where(Card.user_id == self.user.id, Card.kind == srs.MEANING, Item.slug.in_(missing),
                       Card.introduced_at <= self.now)
            ).all()
            self._cards.update({slug: state for slug, state in rows})
            self._asked |= missing
        return {s: self._cards[s] for s in slugs if s in self._cards}

    def holds(self, when: content.When | None) -> bool:
        if when is None:
            return True
        world = content.content()
        if when.session_done is not None and when.session_done != unlocked(self.db, self.user, self.now):
            return False
        if when.quests_done and not all(q in world.quests and self.done(world.quests[q]) for q in when.quests_done):
            return False
        if when.retained_at_least is not None and self.retained() < when.retained_at_least:
            return False
        if not clock_holds(when, self.now):
            return False
        if when.flag and when.flag not in self.flags():
            return False
        if when.not_flag and when.not_flag in self.flags():
            return False
        if when.has_item and self.inventory().get(when.has_item, 0) < 1:
            return False
        if when.word_state:
            state = self.card_states({when.word_state.slug}).get(when.word_state.slug)
            if state is None:
                return False
            if when.word_state.at_least == "review" and state not in (2, 3):
                return False
        return True


# ---------------------------------------------------------------- the mist, Kon's tails (PR 5)

# What the retained words bring Kon (bible-lore.md section 7): never lost once reached (progress["kon_best"]).
KON_BELL, KON_GOLD, KON_SHADOW = 10, 100, 200
KON_TAILS = ((1000, 4), (500, 3), (250, 2))


def area_open(ctx: "Ctx", area: content.Area) -> bool:
    return DEBUG or ctx.retained() >= area.opens_at


def under_mist(ctx: "Ctx", zone: content.Zone, x: float, y: float) -> content.Area | None:
    """The closed area this tile lies in (nobody walks there yet), or None. Reads the retained words only when the
    tile is in an area."""
    area = zone.area_at(x, y)
    return area if area is not None and not area_open(ctx, area) else None


def areas_out(ctx: "Ctx") -> dict:
    """{zone: {area: {open, left}}}: what the mist still hides and how many retained words lift it."""
    out = {}
    for z in content.content().zones.values():
        if z.areas:
            out[z.id] = {a.id: {"open": area_open(ctx, a), "left": max(0, a.opens_at - ctx.retained())} for a in z.areas}
    return out


def kon_look(ctx: "Ctx") -> dict:
    """Kon as the retained words made him: the bell at his neck shines (10), gold rims his ears (100), his shadow has
    two tails (200), a second tail (250), a third (500), a fourth (1000). The best ever reached is kept: a tail is
    never lost (the lanterns of the map tell the honest count)."""
    progress = ctx.progress
    best = max(int(progress.get("kon_best") or 0), ctx.retained())
    if best > int(progress.get("kon_best") or 0):
        ctx.row.progress = {**progress, "kon_best": best}
    tails = next((n for at, n in KON_TAILS if best >= at), 1)
    return {"tails": tails, "bell": best >= KON_BELL, "gold": best >= KON_GOLD, "shadow": best >= KON_SHADOW,
            "next": next((at for at in (KON_BELL, KON_GOLD, KON_SHADOW, 250, 500, 1000) if best < at), None)}


# ---------------------------------------------------------------- the requests of the day (PR 5)

DAILY_MAX = 2  # one request of the day, a second once the first is done, never a third
DAILY_REST = timedelta(days=6)  # a request done is not asked again for this long, while others are there
# A request of the day is offered even to a beginner: when none has COVERAGE of its words met, the few with the most
# met words still come (every word of a request is glossed), so the requests never wait for hundreds of cards.
DAILY_CLOSEST = 3


def _offerable(ctx: "Ctx", quest: content.Quest, words: bool = True) -> str | None:
    """None when the quest may be offered now, else why not: requires, words (with the first unknown one), week.
    `words=False`: the share of words met is not asked (the requests of the day, see daily_picks)."""
    if DEBUG:
        return None
    if not ctx.holds(quest.requires):
        return "requires"
    if not quest.starter and words:
        words = quest.known_words()
        known = ctx.card_states(set(words))
        if words and len(known) < COVERAGE * len(words):
            return "words"
        if quest.kind == "main":
            for other in content.content().quests.values():
                at = ctx.quest(other.id).get("done_at")
                if other.kind == "main" and not other.starter and at and \
                        ctx.now - datetime.fromisoformat(at) < MAIN_EVERY:
                    return "week"
    return None


def _coverage(ctx: "Ctx", quest: content.Quest) -> float:
    """The share of the quest's words with a meaning card introduced (1 for a quest with none)."""
    words = quest.known_words()
    return len(ctx.card_states(set(words))) / len(words) if words else 1.0


def _pressing_slugs(ctx: "Ctx", slugs: set[str]) -> set[str]:
    """The words among `slugs` whose meaning card is due today or fragile (relearning): a request on them is a
    meeting in context with the day's cards, never a change to their schedule."""
    if not slugs:
        return set()
    end = datetime.combine(days.today(ctx.now) + timedelta(days=1), datetime.min.time(),
                           tzinfo=days.PARIS).astimezone(timezone.utc)
    rows = ctx.db.execute(
        select(Item.slug).join(Card, Card.item_id == Item.id)
        .where(Card.user_id == ctx.user.id, Card.kind == srs.MEANING, Item.slug.in_(slugs),
               (Card.due < end) | (Card.state == 3))
    ).all()
    return {r[0] for r in rows}


def daily_picks(ctx: "Ctx") -> list[str]:
    """Today's requests (Paris day): picked by the server, seeded by learner and day, among the daily quests one may
    be offered, those on words due today or fragile first; the first in the morning, a second once it is done, two
    at most. Kept in progress["daily"] so a request stays the same all day. A request picked again on a later day
    starts over (its steps of last time are forgotten)."""
    world = content.content()
    today = days.today(ctx.now).isoformat()
    progress = ctx.progress
    daily = progress.get("daily") or {}
    picks = list(daily.get("picks") or []) if daily.get("day") == today else []
    picks = [q for q in picks if q in world.quests]
    done_today = [q for q in picks if ctx.quest(q).get("day") == today and ctx.quest(q).get("done_at")]
    if len(picks) >= DAILY_MAX or len(done_today) < len(picks):
        return picks
    last = progress.get("daily_last") or {}
    pool = [q for q in world.quests.values() if q.kind == "daily" and q.id not in picks and not (
        last.get(q.id) == today)]
    pool = [q for q in pool if _offerable(ctx, q, words=False) is None]
    if not pool:
        return picks
    rested = [q for q in pool if not last.get(q.id) or
              days.today(ctx.now) - date_.fromisoformat(last[q.id]) >= DAILY_REST]
    pool = rested or pool
    # Those whose words the learner has met (COVERAGE) first; a beginner who has met too few for any still gets the
    # DAILY_CLOSEST nearest ones, never nothing.
    covered = [q for q in pool if _coverage(ctx, q) >= COVERAGE]
    pool = covered or sorted(pool, key=lambda q: (-_coverage(ctx, q), q.id))[:DAILY_CLOSEST]
    pressing = _pressing_slugs(ctx, {w for q in pool for w in q.known_words()})
    preferred = [q for q in pool if pressing & set(q.known_words())] or pool
    rnd = random.Random(f"{ctx.user.id}|{today}|{len(picks)}")
    chosen = rnd.choice(sorted(preferred, key=lambda q: q.id))
    picks.append(chosen.id)
    quests = dict(progress.get("quests") or {})
    quests[chosen.id] = {"day": today}  # begins anew
    ctx.row.progress = {**progress, "daily": {"day": today, "picks": picks}, "quests": quests}
    return picks


def quest_status(ctx: Ctx, quest: content.Quest) -> dict:
    """{status: done | active | open | hidden, step, done, steps_done, soon?}. A quest is offered (`open`) when its
    conditions hold, at least 90 % of its words have a meaning card (the pilot's starters apart: all glossed) and,
    for the main thread, no other main quest was finished in the last 7 days. Begun, it stays open."""
    mine = ctx.quest(quest.id)
    steps = set(mine.get("steps") or [])
    current = next((s.id for s in quest.steps if s.id not in steps), None)
    out = {"step": current, "done": current is None, "steps_done": [s.id for s in quest.steps if s.id in steps]}
    if quest.kind == "daily" and not DEBUG:
        # A request of the day lives for its Paris day only: one begun yesterday and not finished waits for its turn.
        daily = ctx.progress.get("daily") or {}
        today = days.today(ctx.now).isoformat()
        if daily.get("day") != today or quest.id not in (daily.get("picks") or []) or mine.get("day") != today:
            return {**out, "status": "done"} if current is None else {**out, "status": "hidden", "why": "daily"}
        out["daily"] = True
    if current is None:
        return {**out, "status": "done"}
    if steps or mine.get("started_at"):
        return {**out, "status": "active"}
    # A request of the day picked today is there whatever share of its words is met (daily_picks chose it).
    why = _offerable(ctx, quest, words=quest.kind != "daily")
    if why == "words":
        unknown = [w for w in quest.known_words() if w not in ctx.card_states(set(quest.known_words()))]
        return {**out, "status": "hidden", "why": "words", "soon": unknown[0]}
    if why:
        return {**out, "status": "hidden", "why": why}
    return {**out, "status": "open"}


def _inventory_out(ctx: Ctx) -> list[dict]:
    items = content.content().items
    return [{"item": k, "n": n} for k, n in sorted(ctx.inventory().items()) if k in items]


def _met_words(db: Session, user: User, ctx: Ctx, lang: str) -> list[dict]:
    """The new words of the quests done, with whether they are in the reviews yet (the offer "Ajouter à mes
    révisions ?")."""
    world = content.content()
    slugs = [w for q in world.quests.values() if ctx.done(q) for w in q.new_words]
    pack = pack_by_slug(PACK)
    order = {w: n for n, w in enumerate(pack.slugs())} if pack else {}
    slugs = sorted(set(slugs), key=lambda w: (order.get(w, len(order)), w))
    if not slugs:
        return []
    items = {i.slug: i for i in db.scalars(select(Item).where(Item.slug.in_(slugs)))}
    have = set(db.scalars(select(Card.item_id).where(Card.user_id == user.id, Card.kind == srs.MEANING,
                                                     Card.item_id.in_([i.id for i in items.values()]))))
    out = []
    for s in slugs:
        item = items.get(s)
        if item is None:  # the pack is not synced yet
            continue
        out.append({"slug": s, "jp": item.jp, "reading": item.reading,
                    "meaning_fr": pick(item.meaning_fr, item.meaning_en, lang), "in_reviews": item.id in have})
    return out


def state(db: Session, user: User, now: datetime, lang: str = "fr") -> dict:
    """GET /api/monde: `locked` until the day's session is done, then the zone, where the avatar stands, its look,
    each quest's status and step, the inventory, the flags and the new words met. Opening is an event."""
    if not is_on(user):
        raise SwitchedOff()
    if not unlocked(db, user, now):
        return {"locked": True}
    world = content.content()
    # Locked (PostgreSQL's FOR UPDATE): this read may write progress (the requests of the day, Kon's best), and a
    # step answered at the same moment must not be overwritten by a copy of progress read before it.
    row = _player(db, user, now, lock=True)
    row.seen_at = now
    profile = db.get(Profile, user.id)
    ctx = Ctx(db, user, row, now)
    events.add_event(db, user, "monde_open", now, feature=FEATURE, props={"zone": row.zone})
    gifts = _seal_gifts(db, user, row, now)
    rows = _item_rows(db, user)  # one read of the objects: the bag's counts and the house's pieces
    counts: dict[str, int] = {}
    for r in rows:
        counts[r.item_id] = counts.get(r.item_id, 0) + 1
    ctx._inventory = counts
    picks = daily_picks(ctx)
    quests = {q.id: quest_status(ctx, q) for q in world.quests.values()}
    from app.services import monde_secrets  # the secrets read this module: imported here, not at the top

    out = {
        "locked": False,
        "version": world.version,
        "zone": row.zone,
        "daypart": daypart(now),
        "player": {"x": row.x, "y": row.y, "facing": row.facing, "name": public_name(user, profile),
                   "avatar": _avatar(profile)},
        "quests": quests,
        "inventory": _inventory_out(ctx),
        "flags": sorted(ctx.flags()),
        "words": _met_words(db, user, ctx, lang),
        "house": house_out(db, user, rows),
        "gifts": gifts,
        "settings": {"hidden": bool(row.hidden), "house_public": bool(row.house_public)},
        "debug": DEBUG,
        # PR 5: the mist and what lifts it, Kon as the words made him, the requests of the day, the sky of the
        # village, the secrets found (Mes découvertes).
        "retained": ctx.retained(),
        "areas": areas_out(ctx),
        "kon": kon_look(ctx),
        "daily": [{"quest": q, "done": quests.get(q, {}).get("status") == "done"} for q in picks],
        "weather": weather(now),
        "full_moon": full_moon(now),
        "secrets": monde_secrets.found_out(db, user, row, lang),
    }
    db.commit()
    return out


# ---------------------------------------------------------------- the house

def _seal_gifts(db: Session, user: User, row: WorldPlayer, now: datetime) -> list[dict]:
    """Each seal the learner has (achievements, before the world or since) gives its object once: a lantern for 灯,
    a teacup for 茶... (objets.json `seal`). Remembered in progress["seals"], so an object given away or a seal
    obtained again never gives twice. -> the gifts of this visit, [{item, seal, kanji}]."""
    by_seal = {o.seal: o for o in content.content().items.values() if o.seal}
    if not by_seal:
        return []
    progress = dict(row.progress or {})
    given = set(progress.get("seals") or [])
    if not set(by_seal) - given:
        return []
    have = achievements.unlocked_keys(db, user) & set(by_seal)
    if not have - given:
        return []
    # A seal to give: GET /api/monde twice at once (two tabs, a reload) must give it once. Lock the player's row
    # (PostgreSQL's FOR UPDATE) and read again what was given, as another request may have just given it.
    db.flush()
    db.refresh(row, with_for_update=True)
    progress = dict(row.progress or {})
    given = set(progress.get("seals") or [])
    new = sorted(have - given)
    if not new:
        return []
    for key in new:
        _grant(db, user, by_seal[key].id, 1, f"seal:{key}", now)
    progress["seals"] = sorted(given | set(new))
    row.progress = progress
    db.flush()
    return [{"item": by_seal[k].id, "seal": k, "kanji": achievements.BY_KEY[k]["kanji"]} for k in new]


def _item_rows(db: Session, user: User) -> list:
    return db.execute(select(WorldItem.id, WorldItem.item_id, WorldItem.room, WorldItem.x, WorldItem.y, WorldItem.rot)
                      .where(WorldItem.user_id == user.id).order_by(WorldItem.id)).all()


def house_out(db: Session, user: User, rows: list | None = None) -> dict:
    """The pieces one can put in the house, each a row of world_items: [{id, item, x, y, rot}] with x and y null while
    it is in the bag. Private (PR 4 shows a house only if its owner opens it)."""
    items = content.content().items
    rows = _item_rows(db, user) if rows is None else rows
    pieces = []
    for id_, item_id, room, x, y, rot in rows:
        obj = items.get(item_id)
        if obj is None or obj.place == "none":
            continue
        placed = room == ROOM and x is not None and y is not None
        pieces.append({"id": id_, "item": item_id, "x": x if placed else None, "y": y if placed else None,
                       "rot": (rot or 0) if placed else 0})
    return {"room": ROOM, "pieces": pieces}


def _pieces(db: Session, user: User, layout, lock: bool = False) -> list[house.Piece]:
    """The layout sent ([{id, x, y, rot}]) as pieces, each one of the learner's own objects, or LayoutError."""
    if not isinstance(layout, list):
        raise house.LayoutError("shape")
    if len(layout) > house.LIMIT:
        raise house.LayoutError("many")
    items = content.content().items
    ids = []
    for entry in layout:
        if not isinstance(entry, dict) or not all(isinstance(entry.get(k), int) and not isinstance(entry.get(k), bool)
                                                 for k in ("id", "x", "y")):
            raise house.LayoutError("shape")
        ids.append(entry["id"])
    mine = dict(db.execute(select(WorldItem.id, WorldItem.item_id)
                           .where(WorldItem.user_id == user.id, WorldItem.id.in_(ids or [0]))).all())
    out = []
    for entry in layout:
        item = items.get(mine.get(entry["id"], ""))
        if entry["id"] not in mine or item is None:
            raise house.LayoutError("owned", entry["id"])
        rot = entry.get("rot", 0)
        if not isinstance(rot, int) or isinstance(rot, bool):
            raise house.LayoutError("turn", entry["id"])
        out.append(house.Piece(id=entry["id"], item=item, x=entry["x"], y=entry["y"], rot=rot))
    return out


def house_npcs(ctx: "Ctx") -> set[tuple[int, int]]:
    """The tiles of the house no piece may take for its inhabitants: one who lives there always, and one who comes
    only during a quest (Gen-san, chapter 3) until that quest is done; then his tile is free like any other."""
    world = content.content()
    out = set()
    for n in world.zones[ROOM].npcs:
        quest = world.quests.get(n.during) if n.during else None
        if quest is None or not ctx.done(quest):
            out.add((n.x, n.y))
    return out


def _store_layout(db: Session, user: User, pieces: list[house.Piece]) -> None:
    """The room as laid out: the pieces listed in their place, every other piece of the room back in the bag."""
    placed = {p.id: p for p in pieces}
    rows = db.scalars(select(WorldItem).where(WorldItem.user_id == user.id,
                                              (WorldItem.room == ROOM) | WorldItem.id.in_(list(placed) or [0]))).all()
    for row in rows:
        p = placed.get(row.id)
        if p is None:
            row.room = row.x = row.y = row.rot = None
        else:
            row.room, row.x, row.y, row.rot = ROOM, p.x, p.y, p.rot


def save_house(db: Session, user: User, now: datetime, layout) -> dict:
    """PUT /api/monde/house: the whole layout of the room, checked (bounds, surfaces, overlaps, the learner's own
    objects) and stored; what is not in it goes back to the bag. -> the house as GET /api/monde gives it."""
    _guard(db, user, now)
    _throttle(db, user, now, "house")
    row = _player(db, user, now, lock=True)
    zone = content.content().zones[ROOM]
    try:
        pieces = _pieces(db, user, layout)
        house.check(zone, pieces, npcs=house_npcs(Ctx(db, user, row, now)))
    except house.LayoutError as e:
        raise Invalid(f"Layout refused: {e.code}" + (f" (piece {e.piece})" if e.piece is not None else "")) from e
    _store_layout(db, user, pieces)
    row.seen_at = now
    events.add_event(db, user, "monde_place", now, feature=FEATURE, props={"n": len(pieces)})
    db.commit()
    return house_out(db, user)


def _auto_place(db: Session, user: User, item_id: str, at: tuple[int, int, int], now: datetime, source: str) -> None:
    """A gift put straight into the house (Gen-san brings the desk in): where the content says, else the nearest
    place it fits, else in the bag."""
    zone = content.content().zones[ROOM]
    obj = content.content().items[item_id]
    row = WorldItem(user_id=user.id, item_id=item_id, source=source[:80], acquired_at=now)
    db.add(row)
    db.flush()
    current = house_out(db, user)["pieces"]
    others = [house.Piece(id=p["id"], item=content.content().items[p["item"]], x=p["x"], y=p["y"], rot=p["rot"])
              for p in current if p["x"] is not None and p["id"] != row.id]
    x0, y0, rot = at
    row_ = db.get(WorldPlayer, user.id)
    npcs = house_npcs(Ctx(db, user, row_, now)) if row_ is not None else None
    spots = sorted(((x, y) for y in range(zone.height) for x in range(zone.width)),
                   key=lambda t: (abs(t[0] - x0) + abs(t[1] - y0), t[1], t[0]))
    for x, y in spots:
        try:
            house.check(zone, others + [house.Piece(id=row.id, item=obj, x=x, y=y, rot=rot)], npcs=npcs)
        except house.LayoutError:
            continue
        row.room, row.x, row.y, row.rot = ROOM, x, y, rot
        return


# ---------------------------------------------------------------- content, localized

def _seg(raw, lang: str) -> list:
    return segments([s.model_dump(exclude_none=True) for s in raw], lang)


def _line(line: content.Line, lang: str) -> dict:
    out = {"who": line.who, "seg": _seg(line.seg, lang), "fr": pick(line.fr, line.en, lang)}
    if line.pose:
        out["pose"] = line.pose
    text = content.spoken(line)
    npc = content.content().npcs.get(line.who)
    if text and npc is not None:
        out["audio"] = f"{line.who}/{content.audio_key(line.who, npc.voice, text)}"
    return out


def _lines(lines, lang: str) -> list[dict]:
    return [_line(x, lang) for x in lines or []]


def _named(obj, lang: str) -> dict:
    return {"name_jp": obj.name_jp, "name_fr": pick(obj.name_fr, obj.name_en, lang)}


def _zone(zone: content.Zone, lang: str) -> dict:
    props = []
    for p in zone.props:
        item = {"id": p.id, "art": p.art, "x": p.x, "y": p.y, "flip": p.flip, "solid": [list(t) for t in p.solid_tiles()]}
        if p.name_jp:
            item.update(_named(p, lang))
        if p.sign:
            item["sign"] = p.sign
        if p.stall:
            item["stall"] = [s.model_dump() for s in p.stall]
        if p.door:
            item["door"] = list(p.door)
        for k in ("district", "fog", "watch"):
            if getattr(p, k):
                item[k] = getattr(p, k)
        if p.when is not None:
            item["when"] = p.when.model_dump(exclude_none=True)
        if p.melt is not None:
            item["melt"] = list(p.melt)
        props.append(item)
    return {
        "id": zone.id, **_named(zone, lang), "legend": zone.legend, "ground": zone.ground, "props": props,
        "npcs": [n.model_dump(exclude_none=True) for n in zone.npcs],
        "places": [{"id": pl.id, "x": pl.x, "y": pl.y, **_named(pl, lang)} for pl in zone.places],
        "exits": [{"x": e.x, "y": e.y, "to": e.to.model_dump()} for e in zone.exits],
        "spawn": zone.spawn.model_dump(), "ambience": zone.ambience.model_dump(),
        "walkable": sorted(content.WALKABLE),
        "room": zone.room.model_dump() if zone.room else None, "atlas": zone.atlas,
        "areas": [{"id": a.id, "x": a.x, "y": a.y, "w": a.w, "h": a.h, "opens_at": a.opens_at, **_named(a, lang)}
                  for a in zone.areas],
    }


def _step(step: content.Step, lang: str, quest_id: str = "", readings: dict | None = None) -> dict:
    """A step as the app shows it: never the right option, arrow or object, never the replies (the server judges and
    answers with them)."""
    out = {"id": step.id, "type": step.type, "npc": step.npc}
    if step.prop:
        out["prop"] = step.prop
    if step.lines:
        out["lines"] = _lines(step.lines, lang)
    if step.prompt:
        out["prompt"] = _lines(step.prompt, lang)
    if step.type == "choose":
        out["options"] = [{"id": o.id, "seg": _seg(o.seg, lang), "fr": pick(o.fr, o.en, lang)} for o in step.options]
        if step.taste:
            out["taste"] = True
    elif step.type == "read":
        out["sign"] = step.sign
    elif step.type in ("pick", "listen"):
        out["board"] = [b.model_dump() for b in step.board]
        if step.type == "pick":
            out["count"] = step.want.count  # how many to take is said in the line; the app lets one take up to it
        else:
            # Suzu's word as an opaque audio name (audio/monde/ecoute/<key>.m4a) and, for when that file is not
            # there, the word written in kana: never its slug, which would name the object.
            out["sound"] = content.listen_key(quest_id, step.id, step.word)
            out["whisper"] = (readings or {}).get(step.word, "")
    elif step.type == "give":
        out["count"] = step.count
    elif step.type == "build":
        rnd = random.Random(step.id)
        model = [t.t for t in step.build[0] if not content.is_punct(t.t)]
        tiles = model + list(step.distractors)
        rnd.shuffle(tiles)
        out["tiles"] = tiles
    elif step.type == "go":
        out["zone"] = step.zone
        if step.place:
            out["place"] = step.place
    elif step.type == "place":
        out.update(objs=list(step.objs), rel=step.rel, ref=step.ref)
    return out


def _item(obj: content.Item, lang: str) -> dict:
    out = {"id": obj.id, "word": obj.word, "seg": _seg(obj.seg, lang), "fr": pick(obj.fr, obj.en, lang),
           "art": obj.art, "place": obj.place, "size": list(obj.size), "stack": obj.stack}
    for k in ("rotates", "top", "holds", "under", "small"):
        if getattr(obj, k):
            out[k] = True
    return out


def content_out(db: Session, user: User, now: datetime, lang: str) -> dict:
    """GET /api/monde/content: zones, inhabitants, objects, signs and quests in the request's language, with the
    drawings' metadata. The same for every learner (no name in it: `{name}` is filled in by the browser)."""
    _guard(db, user, now)
    world = content.content()
    # The words the screen names by slug: Suzu's word of a `listen` (written out when it has no audio: never a
    # broken button) and the quests' words (Kon's "when you know りんご").
    # The quests' words (Kon's "when you know りんご"); a `listen` step's word comes apart, as its kana only.
    wanted = {w for q in world.quests.values() for w in q.known_words()}
    heard = {s.word for q in world.quests.values() for s in q.steps if s.type == "listen"}
    vocab, readings = {}, {}
    for i in db.scalars(select(Item).where(Item.slug.in_(wanted | heard))):
        if i.slug in wanted:
            vocab[i.slug] = {"jp": i.jp, "reading": i.reading}
        if i.slug in heard:
            readings[i.slug] = i.reading
    quests = {}
    for q in world.quests.values():
        steps = [_step(s, lang, q.id, readings) for s in q.steps]
        quests[q.id] = {"id": q.id, "kind": q.kind, "title_jp": q.title_jp, "title_fr": pick(q.title_fr, q.title_en, lang),
                        "giver": q.giver, "zone": q.zone, "steps": steps}
    return {
        "version": world.version,
        "art": world.art,
        "zones": {z.id: _zone(z, lang) for z in world.zones.values()},
        "npcs": {n.id: {"id": n.id, **_named(n, lang), "art": n.art,
                        "idle": [{"when": i.when.model_dump(exclude_none=True), "line": _line(i.line, lang)} for i in n.idle]}
                 for n in world.npcs.values()},
        "items": {o.id: _item(o, lang) for o in world.items.values()},
        "signs": {s.id: {"id": s.id, "arrows": [{"id": a.id, "dir": a.dir, "seg": _seg(a.seg, lang),
                                                  "fr": pick(a.fr, a.en, lang)} for a in s.arrows]}
                  for s in world.signs.values()},
        "quests": quests,
        "vocab": vocab,
        # Where the secrets hide, never when nor what they say (POST /api/monde/secrets/{id} tells, once true).
        "secrets": [{"id": x.id, "zone": x.zone, **{k: getattr(x, k) for k in ("prop", "npc", "place") if getattr(x, k)},
                     "radius": x.radius, "taps": x.taps, **({"emote": x.emote} if x.emote else {})}
                    for x in world.secrets.values()],
    }


# ---------------------------------------------------------------- actions

def save_position(db: Session, user: User, now: datetime, zone_id: str, x: int, y: int, facing: str) -> dict:
    """Where the avatar stopped. A walkable tile of the zone the learner is in, or the landing tile of one of its
    exits (the learner just took it); at most one move a second."""
    _guard(db, user, now)
    world = content.content()
    row = _player(db, user, now)
    zone = world.zones.get(zone_id)
    if zone is None:
        raise Invalid("Unknown zone")
    if zone_id != row.zone:
        here = world.zones.get(row.zone)
        ctx = Ctx(db, user, row, now)
        # Only onto the landing tile of an exit of the zone one is in: never anywhere in the other zone.
        if here is None or not any(e.to.zone == zone_id and (e.to.x, e.to.y) == (x, y) and ctx.holds(e.requires)
                                   for e in here.exits):
            raise Invalid("No way from here to that tile of that zone")
    if not zone.walkable(x, y):
        raise Invalid("Not a walkable tile")
    if zone.areas and under_mist(Ctx(db, user, row, now), zone, x, y):
        raise Invalid("Under the mist: more retained words lift it")
    # A move within a second of the last write is refused (the same tile again, a "still here", never is).
    if (row.zone, row.x, row.y) != (zone_id, x, y) and zone_id == row.zone and \
            now - srs.as_utc(row.updated_at) < POSITION_EVERY:
        raise TooSoon()
    row.zone, row.x, row.y, row.facing = zone_id, x, y, facing
    row.seen_at = row.updated_at = now
    db.commit()
    return {"zone": row.zone, "x": row.x, "y": row.y, "facing": row.facing}


def _norm(text: str) -> str:
    """For `build`: width folded, katakana as hiragana, no punctuation nor spaces."""
    text = unicodedata.normalize("NFKC", text or "")
    text = "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)
    return "".join(c for c in text if c not in content.PUNCT and not c.isspace())


def build_matches(text: str, answers: list[list[content.Token]]) -> bool:
    """The sentence put together is one of the accepted answers, each token in its writing, reading or an
    alternative (the browser judges the same way, lib/scenes.js)."""
    target = _norm(text)
    if not target:
        return False
    for answer in answers:
        options = [[f for f in {_norm(t.t), _norm(t.r or ""), *(_norm(a) for a in t.alt)} if f]
                   for t in answer if not content.is_punct(t.t)]
        reach = {0}
        for forms in options:
            reach = {p + len(f) for p in reach for f in forms if target.startswith(f, p)}
            if not reach:
                break
        if len(target) in reach:
            return True
    return False


def _counts(answer) -> dict[str, int]:
    if not isinstance(answer, dict) or not answer:
        raise Invalid("Expected {object: count}")
    out = {}
    for k, v in answer.items():
        if not isinstance(k, str) or not isinstance(v, int) or isinstance(v, bool) or not 0 <= v <= 12:
            raise Invalid("Expected {object: count}")
        if v:
            out[k] = v
    if not out:
        raise Invalid("Nothing chosen")
    return out


def _take(db: Session, user: User, obj: str, n: int) -> None:
    ids = db.scalars(select(WorldItem.id).where(WorldItem.user_id == user.id, WorldItem.item_id == obj,
                                                WorldItem.room.is_(None)).order_by(WorldItem.id.desc()).limit(n)).all()
    if len(ids) < n:
        ids += db.scalars(select(WorldItem.id).where(WorldItem.user_id == user.id, WorldItem.item_id == obj,
                                                     WorldItem.id.not_in(ids or [0]))
                          .order_by(WorldItem.id.desc()).limit(n - len(ids))).all()
    db.execute(delete(WorldItem).where(WorldItem.id.in_(ids)))


def _grant(db: Session, user: User, obj: str, n: int, source: str, now: datetime) -> None:
    for _ in range(n):
        db.add(WorldItem(user_id=user.id, item_id=obj, source=source[:80], acquired_at=now))


def _judge(ctx: Ctx, step: content.Step, answer, lang: str, already: bool) -> tuple[bool, list, object, str | None]:
    """(ok, reply lines, the right answer to show once found or after two misses, the kind of miss)."""
    world = content.content()
    if step.type == "talk":
        return True, [], None, None
    if step.type == "choose":
        option = next((o for o in step.options if o.id == answer), None)
        if option is None:
            raise Invalid("Unknown option")
        ok = option.ok or (option.ok_if is not None and ctx.holds(option.ok_if))
        reply = option.reply if ok or option.ok_if is None else (option.reply_ko or option.reply)
        right = next((o.id for o in step.options if o.ok or (o.ok_if and ctx.holds(o.ok_if))), None)
        return ok, _lines(reply, lang), right, None if ok else "option"
    if step.type == "read":
        sign = world.signs[step.sign]
        if answer not in {a.id for a in sign.arrows}:
            raise Invalid("Unknown arrow")
        found = next((a for a in step.answers if a.id == answer), None)
        ok = bool(found and found.ok)
        right = next(a.id for a in step.answers if a.ok)
        return ok, _lines(found.reply if found else [], lang), right, None if ok else "arrow"
    if step.type == "listen":
        if answer not in {b.obj for b in step.board}:
            raise Invalid("Not on the board")
        ok = answer == step.want.obj
        wrong = step.wrong.obj if isinstance(step.wrong, content.Wrong) else None
        return ok, _lines(step.after if ok else wrong, lang), step.want.obj, None if ok else "obj"
    if step.type == "pick":
        chosen = _counts(answer)
        board = {b.obj: b.n for b in step.board}
        if any(k not in board or v > board[k] for k, v in chosen.items()):
            raise Invalid("Not on the stall")
        want = {step.want.obj: step.want.count}
        ok = chosen == want
        kind = None if ok else ("obj" if set(chosen) != {step.want.obj} else "count")
        wrong = getattr(step.wrong, kind, None) if kind and isinstance(step.wrong, content.Wrong) else None
        return ok, _lines(step.after if ok else wrong, lang), want, kind
    if step.type == "give":
        chosen = _counts(answer)
        if not already:
            have = ctx.inventory()
            if any(have.get(k, 0) < v for k, v in chosen.items()):
                raise Invalid("Not in your bag")
        want = {step.obj: step.count}
        ok = chosen == want
        kind = None if ok else ("obj" if set(chosen) != {step.obj} else "count")
        wrong = getattr(step.wrong, kind, None) if kind and isinstance(step.wrong, content.Wrong) else None
        return ok, _lines(step.after if ok else wrong, lang), want, kind
    if step.type == "build":
        if not isinstance(answer, str) or not answer.strip():
            raise Invalid("Expected the sentence")
        ok = build_matches(answer, step.build)
        model = "".join(t.t for t in step.build[0])
        return ok, _lines(step.after if ok else step.wrong, lang), model, None if ok else "sentence"
    if step.type == "go":
        # Where the learner last stood (PUT /api/monde/position): in the zone, and near the place when it names one.
        ok = ctx.row.zone == step.zone
        kind = None if ok else "elsewhere"
        if ok and step.place:
            place = world.zones[step.zone].place(step.place)
            ok = max(abs(ctx.row.x - place.x), abs(ctx.row.y - place.y)) <= GO_RADIUS
            kind = None if ok else "far"
        return ok, _lines(step.after if ok else [], lang), None, kind
    if step.type == "place":
        return _judge_place(ctx, step, answer, lang)
    raise Invalid("Unknown step type")


def _take_position(ctx: Ctx, answer) -> None:
    """A `go` step's answer may be where the app stands, {zone, x, y} (so an arrival judged a moment after it was
    reached never depends on a position saved first, nor on the one-move-a-second rule). Taken, and saved, only when
    it is a walkable tile of the zone one is in, reachable from the last saved position in the time since; anything
    else is ignored and the step is judged from the last saved position (the rule an older app relies on)."""
    if not isinstance(answer, dict):
        return
    zone_id, x, y = answer.get("zone"), answer.get("x"), answer.get("y")
    if not all(isinstance(v, int) and not isinstance(v, bool) for v in (x, y)) or zone_id != ctx.row.zone:
        return
    zone = content.content().zones.get(zone_id)
    if zone is None or not zone.walkable(x, y) or under_mist(ctx, zone, x, y):
        return
    elapsed = max(0.0, (ctx.now - srs.as_utc(ctx.row.updated_at)).total_seconds())
    if abs(x - ctx.row.x) + abs(y - ctx.row.y) > GO_REACH_PER_S * elapsed + GO_REACH_SLACK:
        return
    ctx.row.x, ctx.row.y = x, y
    ctx.row.seen_at = ctx.row.updated_at = ctx.now


def _judge_place(ctx: Ctx, step: content.Step, answer, lang: str):
    """A `place` step: {layout: [{id, x, y, rot}], piece: id}, the whole room as the learner laid it out and the piece
    they put. The layout must be valid (422 otherwise), the piece one of `objs`, and it must stand where `rel` says
    from one `ref` of the room. Right: the layout is stored. A miss shows where (the chalk arrow)."""
    if not isinstance(answer, dict) or not isinstance(answer.get("piece"), int):
        raise Invalid("Expected {layout, piece}")
    zone = content.content().zones[ROOM]
    try:
        pieces = _pieces(ctx.db, ctx.user, answer.get("layout"))
        layout = house.check(zone, pieces, npcs=house_npcs(ctx))
    except house.LayoutError as e:
        raise Invalid(f"Layout refused: {e.code}" + (f" (piece {e.piece})" if e.piece is not None else "")) from e
    target = layout.pieces.get(answer["piece"])
    refs = [p for p in layout.pieces.values() if p.item.id == step.ref]
    chalk = house.hint(step.rel, refs[0]) if refs else None
    if target is None or target.item.id not in step.objs:
        return False, _lines(step.wrong, lang), chalk, "obj"
    if not refs:
        return False, _lines(step.wrong, lang), None, "ref"
    ok = any(house.relation(step.rel, target, r, layout) for r in refs)
    if ok:
        _store_layout(ctx.db, ctx.user, pieces)
        events.add_event(ctx.db, ctx.user, "monde_place", ctx.now, feature=FEATURE, props={"n": len(pieces)})
    return ok, _lines(step.after if ok else step.wrong, lang), chalk, None if ok else "rel"


def answer_step(db: Session, user: User, now: datetime, quest_id: str, step_id: str, answer, lang: str) -> dict:
    """One step of a quest, judged here. A step already done answers as it did, with no second gift; a step after
    the current one, or a quest not open yet, is refused. The last step finishes the quest: its rewards go to the
    inventory and the flags, and its new words are offered for the reviews."""
    _guard(db, user, now)
    world = content.content()
    quest = world.quests.get(quest_id)
    step = quest.step(step_id) if quest else None
    if step is None:
        raise NotFound()
    _throttle(db, user, now, "step")
    row = _player(db, user, now, lock=True)
    ctx = Ctx(db, user, row, now)
    if quest.kind == "daily":
        daily_picks(ctx)
    status = quest_status(ctx, quest)
    if status["status"] == "hidden":
        raise NotYet("This quest is not open yet")
    progress = dict(row.progress or {})
    quests = dict(progress.get("quests") or {})
    mine = dict(quests.get(quest.id) or {})
    done = list(mine.get("steps") or [])
    tries = dict(mine.get("tries") or {})
    current = next((s.id for s in quest.steps if s.id not in done), None)
    if step.id not in done and step.id != current:
        raise NotYet("An earlier step comes first")
    already = step.id in done
    if step.type == "go" and not already:
        _take_position(ctx, answer)
    if already and step.type in ("pick", "give", "go", "place"):
        ok, reply, right, kind = True, _lines(step.after, lang), None, None
    else:
        ok, reply, right, kind = _judge(ctx, step, answer, lang, already)
    if not already and step.type != "talk":
        tries[step.id] = tries.get(step.id, 0) + (0 if ok else 1)
    # The right answer once found or after two misses; for `place`, the chalk arrow after any miss (Gen-san draws
    # it: 「ふむ… つくえの まえだ。」), since the line already says where.
    shown = right if (ok or tries.get(step.id, 0) >= SHOW_ANSWER_AFTER) and step.type not in ("talk", "go") else None
    if step.type == "place" and not ok:
        shown = right
    granted: list[dict] = []
    if ok and not already:
        done.append(step.id)
        mine.setdefault("started_at", now.isoformat())
        if step.type == "pick":
            _grant(db, user, step.want.obj, step.want.count, f"pick:{quest.id}/{step.id}", now)
            granted.append({"item": step.want.obj, "n": step.want.count})
        if step.type == "give":
            _take(db, user, step.obj, step.count)
        gifts = list(step.gives)
        if step.type == "choose":
            gifts += next((o.gives for o in step.options if o.id == answer), [])
        for g in gifts:
            if g.at is not None and quest.zone == ROOM:
                for _ in range(g.n):
                    _auto_place(db, user, g.item, g.at, now, f"step:{quest.id}/{step.id}")
            else:
                _grant(db, user, g.item, g.n, f"step:{quest.id}/{step.id}", now)
            granted.append({"item": g.item, "n": g.n, **({"placed": True} if g.at is not None else {})})
    finished = all(s.id in done for s in quest.steps)
    rewards: list[dict] = []
    if finished and not mine.get("done_at"):
        mine["done_at"] = now.isoformat()
        flags = list(progress.get("flags") or [])
        memories = list(progress.get("memories") or [])
        # A request of the day comes back on other days: its objects are given the first time only (no hoard).
        again = quest.kind == "daily" and quest.id in (progress.get("daily_rewarded") or [])
        if quest.kind == "daily":
            progress["daily_last"] = {**(progress.get("daily_last") or {}), quest.id: days.today(now).isoformat()}
            if not again:
                progress["daily_rewarded"] = sorted({*(progress.get("daily_rewarded") or []), quest.id})
        for r in quest.rewards:
            if r.item and again:
                continue
            if r.item:
                _grant(db, user, r.item, r.n, f"quest:{quest.id}", now)
                rewards.append({"item": r.item, "n": r.n})
            elif r.flag:
                if r.flag not in flags:
                    flags.append(r.flag)
                rewards.append({"flag": r.flag})
            else:
                kind_, value = next((k, getattr(r, k)) for k in ("story", "letter", "secret") if getattr(r, k))
                memories.append({kind_: value})
                rewards.append({kind_: value})
        progress["flags"] = flags
        progress["memories"] = memories
        events.add_event(db, user, "monde_quest_done", now, feature=FEATURE, props={"quest": quest.id})
    mine.update(steps=done, tries=tries)
    quests[quest.id] = mine
    progress["quests"] = quests
    row.progress = progress  # a new dict, so the JSON column is written
    row.seen_at = now
    events.add_event(db, user, "monde_step", now, feature=FEATURE,
                     props={"quest": quest.id, "step": step.id, "type": step.type, "ok": ok, **({"miss": kind} if kind else {})})
    db.flush()
    ctx._inventory = None
    after = quest_status(ctx, quest)
    offer = []
    if finished and quest.new_words:
        offer = [w for w in _met_words(db, user, ctx, lang) if w["slug"] in quest.new_words and not w["in_reviews"]]
    out = {"ok": ok, "reply": reply, "answer": shown, "miss": kind, "next": after["step"], "done": after["done"],
           "granted": granted, "rewards": rewards, "inventory": _inventory_out(ctx), "offer": offer,
           "flags": sorted(ctx.flags())}
    if granted or step.type == "place":
        out["house"] = house_out(db, user)
    db.commit()
    return out


def add_words(db: Session, user: User, slugs: list[str], now: datetime) -> dict:
    """The `monde` pack's new words the learner met (in a quest done) and asked for, as meaning cards spread like a
    story's words: three a day from tomorrow, after the words already waiting. Never a daily new word otherwise."""
    _guard(db, user, now)
    pack = pack_by_slug(PACK)
    if pack is None:
        raise Invalid("No monde pack")
    row = _player(db, user, now, lock=True)  # two taps at once never give a word two cards
    ctx = Ctx(db, user, row, now)
    met = {w for q in content.content().quests.values() if ctx.done(q) for w in q.new_words}
    order = {s: n for n, s in enumerate(pack.slugs())}
    wanted = [s for s in dict.fromkeys(slugs) if s in order and s in met]
    items = sorted(_missing_items(db, user, wanted), key=lambda i: order[i.slug])
    if items:
        waiting = db.scalar(select(func.count(Card.id)).where(
            Card.user_id == user.id, Card.kind == srs.MEANING, Card.introduced_at > now)) or 0
        for n, item in enumerate(items):
            db.add(srs.new_card(user.id, item.id, story_word_due(now, waiting + n), kind=srs.MEANING))
        events.add_event(db, user, "monde_words", now, feature=FEATURE, props={"n": len(items)})
        db.commit()
    return {"added": len(items), "words": _met_words(db, user, ctx, "fr")}


def debug_give(db: Session, user: User, now: datetime, item_id: str) -> dict:
    """The dev server's `--monde-debug` only: an object in the inventory, to try a quest or the house."""
    if not DEBUG:
        raise NotFound()
    _guard(db, user, now)
    if item_id not in content.content().items:
        raise Invalid("Unknown object")
    _grant(db, user, item_id, 1, "debug", now)
    db.commit()
    row = _player(db, user, now)
    return {"inventory": _inventory_out(Ctx(db, user, row, now))}

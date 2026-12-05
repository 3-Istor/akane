"""Le monde d'Akane (Labo flag `monde`): the shrine and the village, the avatar walking in them, the inhabitants and
their quests, the objects that are words. Open only once the day's session is done. No currency, no points, no
FSRS: nothing here touches the reviews (the one bridge, `add_words`, gives the `monde` pack's new words a meaning
card from tomorrow, like the survival kit, only when the learner asks). Design:
docs/superpowers/specs/2026-12-05-monde.md (sections 1, 3, 4, 7, 12, 13).

Every step is judged here, never in the browser: talk (always right), choose (an option `ok`, or `ok_if` the hour
of Paris), pick (the right objects in the right number from a stall), give (from the inventory), read (the right
arrow of a sign), listen (the object Suzu named), build (the sentence put together, with the tokens of the scenes),
go (the player is in the step's zone). A miss never blocks: the inhabitant reacts, the right answer is shown after
two misses (lib/choice.js's rule), one tries again.

Presence of others (PR 4) will read world_players by (zone, seen_at); what another learner may ever see is
{public_name, avatar, zone, x, y, facing, emote, emote_at}, never `progress` nor `world_items`.
"""
import random
import unicodedata
from datetime import datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.content import monde as content
from app.content.packs import pack_by_slug
from app.models import Card, Item, Profile, User, WorldItem, WorldPlayer
from app.services import cosmetics, days, events, retained, srs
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
        if when.daypart_in and daypart(self.now) not in when.daypart_in:
            return False
        if when.season_in and season(self.now) not in when.season_in:
            return False
        if when.date_between:
            today = self.now.astimezone(days.PARIS).strftime("%m-%d")
            start, end = when.date_between
            inside = start <= today <= end if start <= end else (today >= start or today <= end)
            if not inside:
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


def quest_status(ctx: Ctx, quest: content.Quest) -> dict:
    """{status: done | active | open | hidden, step, done, steps_done, soon?}. A quest is offered (`open`) when its
    conditions hold, at least 90 % of its words have a meaning card (the pilot's starters apart: all glossed) and,
    for the main thread, no other main quest was finished in the last 7 days. Begun, it stays open."""
    mine = ctx.quest(quest.id)
    steps = set(mine.get("steps") or [])
    current = next((s.id for s in quest.steps if s.id not in steps), None)
    out = {"step": current, "done": current is None, "steps_done": [s.id for s in quest.steps if s.id in steps]}
    if current is None:
        return {**out, "status": "done"}
    if steps or mine.get("started_at"):
        return {**out, "status": "active"}
    if DEBUG:
        return {**out, "status": "open"}
    if not ctx.holds(quest.requires):
        return {**out, "status": "hidden", "why": "requires"}
    if not quest.starter:
        words = quest.known_words()
        known = ctx.card_states(set(words))
        if words and len(known) < COVERAGE * len(words):
            unknown = [w for w in words if w not in known]
            return {**out, "status": "hidden", "why": "words", "soon": unknown[0]}
        if quest.kind == "main":
            world = content.content()
            for other in world.quests.values():
                at = ctx.quest(other.id).get("done_at")
                if other.kind == "main" and not other.starter and at and \
                        ctx.now - datetime.fromisoformat(at) < MAIN_EVERY:
                    return {**out, "status": "hidden", "why": "week"}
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
    row = _player(db, user, now)
    row.seen_at = now
    profile = db.get(Profile, user.id)
    ctx = Ctx(db, user, row, now)
    events.add_event(db, user, "monde_open", now, feature=FEATURE, props={"zone": row.zone})
    quests = {q.id: quest_status(ctx, q) for q in world.quests.values()}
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
        "debug": DEBUG,
    }
    db.commit()
    return out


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
        props.append(item)
    return {
        "id": zone.id, **_named(zone, lang), "legend": zone.legend, "ground": zone.ground, "props": props,
        "npcs": [n.model_dump() for n in zone.npcs],
        "places": [{"id": pl.id, "x": pl.x, "y": pl.y, **_named(pl, lang)} for pl in zone.places],
        "exits": [{"x": e.x, "y": e.y, "to": e.to.model_dump()} for e in zone.exits],
        "spawn": zone.spawn.model_dump(), "ambience": zone.ambience.model_dump(),
        "walkable": sorted(content.WALKABLE),
    }


def _step(step: content.Step, lang: str) -> dict:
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
    elif step.type == "read":
        out["sign"] = step.sign
    elif step.type in ("pick", "listen"):
        out["board"] = [b.model_dump() for b in step.board]
        if step.type == "pick":
            out["count"] = step.want.count  # how many to take is said in the line; the app lets one take up to it
        else:
            out["word"] = step.word  # its audio (or its reading) only: the object named stays a secret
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
    return out


def _item(obj: content.Item, lang: str) -> dict:
    return {"id": obj.id, "word": obj.word, "seg": _seg(obj.seg, lang), "fr": pick(obj.fr, obj.en, lang),
            "art": obj.art, "place": obj.place, "size": list(obj.size), "stack": obj.stack}


def content_out(db: Session, user: User, now: datetime, lang: str) -> dict:
    """GET /api/monde/content: zones, inhabitants, objects, signs and quests in the request's language, with the
    drawings' metadata. The same for every learner (no name in it: `{name}` is filled in by the browser)."""
    _guard(db, user, now)
    world = content.content()
    # The words the screen names by slug: Suzu's word of a `listen` (written out when it has no audio: never a
    # broken button) and the quests' words (Kon's "when you know りんご").
    wanted = {s.word for q in world.quests.values() for s in q.steps if s.type == "listen"}
    wanted |= {w for q in world.quests.values() for w in q.known_words()}
    vocab = {i.slug: {"jp": i.jp, "reading": i.reading} for i in db.scalars(select(Item).where(Item.slug.in_(wanted)))}
    quests = {}
    for q in world.quests.values():
        steps = [_step(s, lang) for s in q.steps]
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
        ok = ctx.row.zone == step.zone
        return ok, _lines(step.after if ok else [], lang), None, None if ok else "elsewhere"
    raise Invalid("Unknown step type")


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
    row = _player(db, user, now, lock=True)
    ctx = Ctx(db, user, row, now)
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
    if already and step.type in ("pick", "give", "go"):
        ok, reply, right, kind = True, _lines(step.after, lang), None, None
    else:
        ok, reply, right, kind = _judge(ctx, step, answer, lang, already)
    if not already and step.type != "talk":
        tries[step.id] = tries.get(step.id, 0) + (0 if ok else 1)
    shown = right if (ok or tries.get(step.id, 0) >= SHOW_ANSWER_AFTER) and step.type not in ("talk", "go") else None
    granted: list[dict] = []
    if ok and not already:
        done.append(step.id)
        mine.setdefault("started_at", now.isoformat())
        if step.type == "pick":
            _grant(db, user, step.want.obj, step.want.count, f"pick:{quest.id}/{step.id}", now)
            granted.append({"item": step.want.obj, "n": step.want.count})
        if step.type == "give":
            _take(db, user, step.obj, step.count)
        for g in step.gives:
            _grant(db, user, g.item, g.n, f"step:{quest.id}/{step.id}", now)
            granted.append({"item": g.item, "n": g.n})
    finished = all(s.id in done for s in quest.steps)
    rewards: list[dict] = []
    if finished and not mine.get("done_at"):
        mine["done_at"] = now.isoformat()
        flags = list(progress.get("flags") or [])
        memories = list(progress.get("memories") or [])
        for r in quest.rewards:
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

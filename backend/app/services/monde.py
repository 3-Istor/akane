"""Le monde d'Akane (Labo flag `monde`), PR 1 "Premiers pas": the shrine zone, the learner's avatar walking in it,
Kon and the start of the prologue. Open only once the day's session is done. No currency, no points, no FSRS:
nothing here touches the reviews. Design: docs/superpowers/specs/2026-12-05-monde.md (sections 1, 3, 4, 12, 13).

Presence of others (PR 4) will read world_players by (zone, seen_at); what another learner may ever see is
{public_name, avatar, zone, x, y, facing, emote, emote_at}, never `progress`.
"""
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.content import monde as content
from app.models import Profile, User, WorldPlayer
from app.services import cosmetics, days, events, srs
from app.services.language import pick, segments
from app.services.session import completed_on
from app.services.village import public_name

FEATURE = "monde"
POSITION_EVERY = timedelta(seconds=1)  # the app sends at most one position every 2 s; a little slack here
SHOW_ANSWER_AFTER = 2  # wrong tries before the right option is shown (lib/choice.js's rule)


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
    """A step after the current one."""


def is_on(user: User) -> bool:
    return events.flags_of(user)[FEATURE]


def unlocked(db: Session, user: User, now: datetime) -> bool:
    return completed_on(db, user, days.today(now))


def _guard(db: Session, user: User, now: datetime) -> None:
    if not is_on(user):
        raise SwitchedOff()
    if not unlocked(db, user, now):
        raise Locked()


def _player(db: Session, user: User, now: datetime) -> WorldPlayer:
    row = db.get(WorldPlayer, user.id)
    if row is None:
        world = content.content()
        zone = world.zones["sanctuaire"]
        row = WorldPlayer(user_id=user.id, zone=zone.id, x=zone.spawn.x, y=zone.spawn.y, facing=zone.spawn.facing,
                          progress={"quests": {}}, seen_at=now, updated_at=now)
        db.add(row)
        db.flush()
    return row


def _quest_state(row: WorldPlayer, quest: content.Quest) -> dict:
    mine = ((row.progress or {}).get("quests") or {}).get(quest.id) or {}
    done = set(mine.get("steps") or [])
    current = next((s.id for s in quest.steps if s.id not in done), None)
    return {"step": current, "done": current is None, "steps_done": [s.id for s in quest.steps if s.id in done]}


def _avatar(profile: Profile | None) -> dict:
    data = dict(cosmetics.DEFAULTS)
    if profile is not None:
        data.update(character=profile.character, bandana=profile.bandana, accessory=profile.accessory)
    entry = cosmetics.find("bandana", data["bandana"]) or cosmetics.find("bandana", "vermillon")
    return {"character": data["character"], "bandana": data["bandana"], "hex": entry["hex"], "accessory": data["accessory"]}


def state(db: Session, user: User, now: datetime) -> dict:
    """GET /api/monde: `locked` until the day's session is done, then the zone, where the avatar stands, its look,
    and the quests' progress. Opening the world is an event (`monde_open`)."""
    if not is_on(user):
        raise SwitchedOff()
    if not unlocked(db, user, now):
        return {"locked": True}
    world = content.content()
    row = _player(db, user, now)
    row.seen_at = now
    profile = db.get(Profile, user.id)
    events.add_event(db, user, "monde_open", now, feature=FEATURE, props={"zone": row.zone})
    db.commit()
    return {
        "locked": False,
        "version": world.version,
        "zone": row.zone,
        "player": {"x": row.x, "y": row.y, "facing": row.facing, "name": public_name(user, profile),
                   "avatar": _avatar(profile)},
        "quests": {q.id: _quest_state(row, q) for q in world.quests.values()},
    }


# ---------------------------------------------------------------- content, localized

def _line(line: content.Line, lang: str) -> dict:
    out = {"who": line.who, "seg": segments([s.model_dump(exclude_none=True) for s in line.seg], lang),
           "fr": pick(line.fr, line.en, lang)}
    if line.pose:
        out["pose"] = line.pose
    return out


def _named(obj, lang: str) -> dict:
    return {"name_jp": obj.name_jp, "name_fr": pick(obj.name_fr, obj.name_en, lang)}


def _zone(zone: content.Zone, lang: str) -> dict:
    props = []
    for p in zone.props:
        item = {"id": p.id, "art": p.art, "x": p.x, "y": p.y, "flip": p.flip, "solid": [list(t) for t in p.solid_tiles()]}
        if p.name_jp:
            item.update(_named(p, lang))
        props.append(item)
    return {
        "id": zone.id, **_named(zone, lang), "legend": zone.legend, "ground": zone.ground, "props": props,
        "npcs": [n.model_dump() for n in zone.npcs],
        "places": [{"id": pl.id, "x": pl.x, "y": pl.y, **_named(pl, lang)} for pl in zone.places],
        "spawn": zone.spawn.model_dump(), "ambience": zone.ambience.model_dump(),
        "walkable": sorted(content.WALKABLE),
    }


def _step(step: content.Step, lang: str) -> dict:
    out = {"id": step.id, "type": step.type, "npc": step.npc}
    if step.type == "talk":
        out["lines"] = [_line(x, lang) for x in step.lines]
    else:
        out["prompt"] = [_line(x, lang) for x in step.prompt]
        # Never `ok` nor the replies: the server judges (POST .../steps/{step}).
        out["options"] = [{"id": o.id, "seg": segments([s.model_dump(exclude_none=True) for s in o.seg], lang),
                           "fr": pick(o.fr, o.en, lang)} for o in step.options]
    return out


def content_out(db: Session, user: User, now: datetime, lang: str) -> dict:
    """GET /api/monde/content: the zones, inhabitants and quests in the request's language, with the drawings'
    metadata. The same for every learner (no name in it: `{name}` is filled in by the browser)."""
    _guard(db, user, now)
    world = content.content()
    return {
        "version": world.version,
        "art": world.art,
        "zones": {z.id: _zone(z, lang) for z in world.zones.values()},
        "npcs": {n.id: {"id": n.id, **_named(n, lang), "art": n.art,
                        "idle": [{"when": i.when.model_dump(exclude_none=True), "line": _line(i.line, lang)} for i in n.idle]}
                 for n in world.npcs.values()},
        "quests": {q.id: {"id": q.id, "title_jp": q.title_jp, "title_fr": pick(q.title_fr, q.title_en, lang),
                          "giver": q.giver, "zone": q.zone, "steps": [_step(s, lang) for s in q.steps]}
                   for q in world.quests.values()},
    }


# ---------------------------------------------------------------- actions

def save_position(db: Session, user: User, now: datetime, zone_id: str, x: int, y: int, facing: str) -> dict:
    """Where the avatar stopped. Only a walkable tile of the zone the learner is in; at most one write a second."""
    _guard(db, user, now)
    world = content.content()
    row = _player(db, user, now)
    zone = world.zones.get(zone_id)
    if zone is None or zone_id != row.zone:
        raise Invalid("Unknown zone")
    if not zone.walkable(x, y):
        raise Invalid("Not a walkable tile")
    # A move within a second of the last write is refused (the same tile again, a "still here", never is).
    if (row.x, row.y) != (x, y) and now - srs.as_utc(row.updated_at) < POSITION_EVERY:
        raise TooSoon()
    row.x, row.y, row.facing = x, y, facing
    row.seen_at = row.updated_at = now
    db.commit()
    return {"zone": row.zone, "x": row.x, "y": row.y, "facing": row.facing}


def answer_step(db: Session, user: User, now: datetime, quest_id: str, step_id: str, answer: str | None,
                lang: str) -> dict:
    """One step of a quest. `talk` always passes; `choose` is judged here, never in the browser. A step already done
    answers as it did (idempotent); a step after the current one is refused."""
    _guard(db, user, now)
    world = content.content()
    quest = world.quests.get(quest_id)
    step = quest.step(step_id) if quest else None
    if step is None:
        raise NotFound()
    row = _player(db, user, now)
    progress = dict(row.progress or {})
    quests = dict(progress.get("quests") or {})
    mine = dict(quests.get(quest.id) or {})
    done = list(mine.get("steps") or [])
    tries = dict(mine.get("tries") or {})
    current = next((s.id for s in quest.steps if s.id not in done), None)
    if step.id not in done and step.id != current:
        raise NotYet()
    reply: list[dict] = []
    right = None
    if step.type == "talk":
        ok = True
    else:
        option = next((o for o in step.options if o.id == answer), None)
        if option is None:
            raise Invalid("Unknown option")
        ok = option.ok
        reply = [_line(x, lang) for x in option.reply]
        if step.id not in done:
            tries[step.id] = tries.get(step.id, 0) + 1
        if ok or tries.get(step.id, 0) >= SHOW_ANSWER_AFTER:
            right = next(o.id for o in step.options if o.ok and (o.id == answer or not ok))
    if ok and step.id not in done:
        done.append(step.id)
    mine.update(steps=done, tries=tries)
    quests[quest.id] = mine
    progress["quests"] = quests
    row.progress = progress  # a new dict, so the JSON column is written
    row.seen_at = now
    events.add_event(db, user, "monde_step", now, feature=FEATURE,
                     props={"quest": quest.id, "step": step.id, "type": step.type, "ok": ok})
    db.commit()
    state_now = _quest_state(row, quest)
    return {"ok": ok, "reply": reply, "answer": right, "next": state_now["step"], "done": state_now["done"]}

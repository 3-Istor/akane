"""Le monde, les voisins (PR 4 of docs/superpowers/specs/2026-12-05-monde.md, section 5): the other learners walking
in the same zone, their fixed emotes, "Voyager discrètement" and the read-only visit of a house its owner opened.

What another learner may ever see of you, and nothing else: your public name (the village's rule: nickname, else the
account's first name, never anything with an "@"), your avatar (character, bandana, accessory), where you stand in
an outdoor zone (x, y, facing), your last emote for a few seconds, whether your house is open, and, if it is, the
pieces placed in it. Never your quests, your bag, your words, your mistakes, nor where you were more than 90 s ago.
A room (your house) is never shared: everyone's house is the zone `maison`, so no presence is ever given there.

`GET /api/monde/presence` is polled every 4 s by each player in the world: one indexed query on world_players
(zone, seen_at), joined to the users and profiles for the names and avatars, nothing written.
"""
from datetime import datetime, timedelta
from types import SimpleNamespace

from sqlalchemy import exists, select
from sqlalchemy.orm import Session, aliased

from app.content import monde as content
from app.models import Profile, User, WorldItem, WorldPlayer
from app.services import events
from app.services import monde as world
from app.services.village import public_name

WINDOW = timedelta(seconds=90)  # a traveller not seen for longer has gone home
EMOTE_SHOWN = timedelta(seconds=8)  # an emote is given out this long (polls come every 4 s, the bubble lasts 3 s)
EMOTES = ("wave", "bow", "heart", "laugh", "surprise", "sleepy")
LIMIT = 40  # travellers given at most (the most recently seen)


def _face(name: str | None, nickname: str | None, character: str | None, bandana: str | None,
          accessory: str | None) -> tuple[str | None, dict]:
    """The public name and the avatar from the plain columns of one row (no ORM object loaded)."""
    profile = None if character is None else SimpleNamespace(nickname=nickname, character=character, bandana=bandana,
                                                             accessory=accessory)
    who = public_name(SimpleNamespace(display_name=name), profile)
    return who, world._avatar(profile)


def travellers(db: Session, user: User, now: datetime, zone_id: str) -> dict:
    """The other learners seen in this zone in the last 90 s and not travelling discreetly: [{id, name, avatar, x,
    y, facing, emote, emote_at, house}]. The caller sees them even when hidden. A room shares nobody, and nobody is
    given for a zone the caller is not in (as last saved: the app saves the exit's tile before it draws the next
    zone), so no one watches a place from afar; that check rides in the same statement."""
    world._guard(db, user, now)
    zone = content.content().zones.get(zone_id)
    if zone is None:
        raise world.Invalid("Unknown zone")
    out = {"zone": zone_id, "window": int(WINDOW.total_seconds()), "travellers": []}
    if zone.room is not None:
        return out
    caller = aliased(WorldPlayer)
    here = exists(select(caller.user_id).where(caller.user_id == user.id, caller.zone == zone_id))
    rows = db.execute(
        select(WorldPlayer.user_id, WorldPlayer.x, WorldPlayer.y, WorldPlayer.facing, WorldPlayer.emote,
               WorldPlayer.emote_at, WorldPlayer.house_public, User.display_name, Profile.nickname,
               Profile.character, Profile.bandana, Profile.accessory)
        .join(User, User.id == WorldPlayer.user_id)
        .outerjoin(Profile, Profile.user_id == WorldPlayer.user_id)
        .where(WorldPlayer.zone == zone_id, WorldPlayer.seen_at >= now - WINDOW,
               WorldPlayer.hidden.is_(False), WorldPlayer.user_id != user.id, here)
        .order_by(WorldPlayer.seen_at.desc())
        .limit(LIMIT)
    ).all()
    fresh = now - EMOTE_SHOWN
    for uid, x, y, facing, emote, emote_at, house, name, nickname, character, bandana, accessory in rows:
        who, avatar = _face(name, nickname, character, bandana, accessory)
        shown = emote in EMOTES and emote_at is not None and _utc(emote_at) >= fresh
        out["travellers"].append({
            "id": uid, "name": who, "avatar": avatar, "x": x, "y": y, "facing": facing,
            "emote": emote if shown else None, "emote_at": _utc(emote_at).isoformat() if shown else None,
            "house": bool(house),
        })
    return out


def _utc(at: datetime) -> datetime:
    from app.services.srs import as_utc

    return as_utc(at)


def emote(db: Session, user: User, now: datetime, kind: str) -> dict:
    """One of the six fixed emotes, over the avatar's head for others for a few seconds. At most RATE["emote"] a
    minute (world_actions, counted in the database like the steps)."""
    world._guard(db, user, now)
    if kind not in EMOTES:
        raise world.Invalid("Unknown emote")
    world._throttle(db, user, now, "emote")
    row = world._player(db, user, now, lock=True)
    row.emote, row.emote_at, row.seen_at = kind, now, now
    events.add_event(db, user, "monde_emote", now, feature=world.FEATURE, props={"emote": kind})
    db.commit()
    return {"emote": kind, "emote_at": now.isoformat()}


def settings(db: Session, user: User) -> dict:
    """"Voyager discrètement" and "Ouvrir ma maison" ({hidden, house_public}, both off until chosen). Read and written
    whether or not today's session is done (Réglages), only while the world's switch is on."""
    if not world.is_on(user):
        raise world.SwitchedOff()
    row = db.get(WorldPlayer, user.id)
    return {"hidden": bool(row and row.hidden), "house_public": bool(row and row.house_public)}


def save_settings(db: Session, user: User, now: datetime, hidden: bool | None, house_public: bool | None) -> dict:
    if not world.is_on(user):
        raise world.SwitchedOff()
    new = db.get(WorldPlayer, user.id) is None
    row = world._player(db, user, now, lock=True)
    if new:  # chosen from Réglages before any visit: not "seen" in the world for that
        row.seen_at = now - 2 * WINDOW
    if hidden is not None:
        row.hidden = hidden
    if house_public is not None:
        row.house_public = house_public
    db.commit()
    return {"hidden": row.hidden, "house_public": row.house_public}


def house_visit(db: Session, user: User, now: datetime, owner_id: int) -> dict:
    """The house of a learner who opened it (house_public), read only: who lives there (public name and avatar) and
    the pieces placed in the room, [{id, item, x, y, rot}] (ids are only their order). Never the bag, quests, words
    or anything else. 404 alike for a closed house, an unknown learner, or one whose world is switched off."""
    world._guard(db, user, now)
    found = db.execute(
        select(WorldPlayer.house_public, User, Profile.nickname, Profile.character, Profile.bandana,
               Profile.accessory)
        .join(User, User.id == WorldPlayer.user_id)
        .outerjoin(Profile, Profile.user_id == WorldPlayer.user_id)
        .where(WorldPlayer.user_id == owner_id)
    ).first()
    if found is None:
        raise world.NotFound()
    open_, owner, nickname, character, bandana, accessory = found
    if not (open_ or owner.id == user.id) or not world.is_on(owner):
        raise world.NotFound()
    who, avatar = _face(owner.display_name, nickname, character, bandana, accessory)
    items = content.content().items
    rows = db.execute(
        select(WorldItem.item_id, WorldItem.x, WorldItem.y, WorldItem.rot)
        .where(WorldItem.user_id == owner_id, WorldItem.room == world.ROOM, WorldItem.x.is_not(None),
               WorldItem.y.is_not(None))
        .order_by(WorldItem.id)
    ).all()
    pieces = [{"id": n + 1, "item": item_id, "x": x, "y": y, "rot": rot or 0}
              for n, (item_id, x, y, rot) in enumerate(rows)
              if item_id in items and items[item_id].place != "none"]
    if owner.id != user.id:
        events.add_event(db, user, "monde_visit", now, feature=world.FEATURE, props={"pieces": len(pieces)})
        db.commit()
    return {"owner": {"id": owner.id, "name": who, "avatar": avatar}, "room": world.ROOM, "pieces": pieces}

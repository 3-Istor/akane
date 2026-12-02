"""The village (村): who learns here, what they did lately, and reactions to it.

Activity is computed from tables that already exist (achievements, story_reads,
day_logs), never stored twice. What others may see of a learner: public name,
avatar, arrival date, counts of sessions, stories read and words retained, seals
earned and companions met. Never their mistakes, reviews, retention or lookups.
"""
import re
from datetime import datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Achievement, DayLog, Profile, Reaction, Story, StoryRead, User
from app.schemas.village import (
    ActivityOut, AvatarOut, EarnedSealOut, LearnerOut, PersonOut, ReactionCount, SealOut, StoryBrief,
    VillageOut, VillagerOut,
)
from app.services import achievements, cosmetics, language, srs, stickers
from app.services import session as learning
from app.services.text import one_line

ACTIVITY_DAYS = 30
ACTIVITY_MAX = 40
CARD_ACTIVITY_MAX = 10
RECENT_SEALS = 3
KINDS = {"achievement": Achievement, "story": StoryRead, "session": DayLog}
# Companions in the order the app shows them, and the story themes that make you meet them.
COMPANIONS = [("kon", ())] + [
    (who, achievements.STORYTELLERS[who][-1]) for who in ("ken", "yuki", "obaachan", "gensan")
]


class NotFound(Exception):
    pass


class Forbidden(Exception):
    pass


class Invalid(Exception):
    pass


class RateLimited(Exception):
    pass


# ---------------------------------------------------------------- people


def public_name(user: User, profile: Profile | None) -> str | None:
    """The chosen nickname, else the account's first name; never something that looks like an
    e-mail address (None: the browser shows a neutral name)."""
    nickname = one_line(profile.nickname if profile is not None else None)
    if nickname and "@" not in nickname:
        return nickname
    name = one_line(user.display_name)
    return name if name and "@" not in name else None


def avatar_of(profile: Profile | None) -> AvatarOut:
    if profile is None:
        return AvatarOut(**cosmetics.DEFAULTS)
    return AvatarOut(character=profile.character, bandana=profile.bandana, accessory=profile.accessory,
                     background=profile.background)


def people(db: Session, ids: set[int] | None = None) -> dict[int, PersonOut]:
    """Public faces of these users (every user when ids is None)."""
    q = select(User, Profile).outerjoin(Profile, Profile.user_id == User.id)
    if ids is not None:
        if not ids:
            return {}
        q = q.where(User.id.in_(ids))
    return {u.id: PersonOut(id=u.id, name=public_name(u, p), avatar=avatar_of(p)) for u, p in db.execute(q)}


def _seal(key: str, lang: str) -> SealOut:
    return SealOut(key=key, kanji=achievements.BY_KEY[key]["kanji"], title_fr=achievements.title_of(key, lang))


# ---------------------------------------------------------------- activity


def _activity(db: Session, since: datetime | None, user_id: int | None, limit: int, lang: str) -> list[ActivityOut]:
    def scoped(q, model, at):
        if user_id is not None:
            q = q.where(model.user_id == user_id)
        if since is not None:
            q = q.where(at >= since)
        return q.order_by(at.desc()).limit(limit)

    out: list[ActivityOut] = []
    for a in db.scalars(scoped(select(Achievement), Achievement, Achievement.unlocked_at)):
        if a.key in achievements.BY_KEY:
            out.append(ActivityOut(id=f"achievement:{a.id}", kind="achievement", user_id=a.user_id,
                                   at=srs.as_utc(a.unlocked_at), achievement=_seal(a.key, lang)))
    for r, s in db.execute(scoped(select(StoryRead, Story).join(Story, Story.id == StoryRead.story_id),
                                  StoryRead, StoryRead.finished_at)):
        out.append(ActivityOut(id=f"story:{r.id}", kind="story", user_id=r.user_id, at=srs.as_utc(r.finished_at),
                               story=StoryBrief(slug=s.slug, title_jp=s.title_jp,
                                                title_fr=language.pick(s.title_fr, s.title_en, lang))))
    for d in db.scalars(scoped(select(DayLog), DayLog, DayLog.completed_at)):
        out.append(ActivityOut(id=f"session:{d.id}", kind="session", user_id=d.user_id,
                               at=srs.as_utc(d.completed_at)))
    out.sort(key=lambda x: (x.at, x.id), reverse=True)
    return out[:limit]


def _reactions(db: Session, viewer: User, targets: list[str]) -> dict[str, list[ReactionCount]]:
    if not targets:
        return {}
    counts: dict[str, dict[str, list[int]]] = {}
    for target, reaction, uid in db.execute(
        select(Reaction.target, Reaction.reaction, Reaction.user_id).where(Reaction.target.in_(targets))
    ):
        counts.setdefault(target, {}).setdefault(reaction, []).append(uid)
    order = {r: i for i, r in enumerate(stickers.REACTIONS)}
    return {
        t: [ReactionCount(reaction=r, count=len(uids), mine=viewer.id in uids)
            for r, uids in sorted(by.items(), key=lambda kv: order.get(kv[0], len(order)))]
        for t, by in counts.items()
    }


def _with_reactions(db: Session, viewer: User, items: list[ActivityOut]) -> list[ActivityOut]:
    found = _reactions(db, viewer, [a.id for a in items])
    for a in items:
        a.reactions = found.get(a.id, [])
    return items


# ---------------------------------------------------------------- pages


def village(db: Session, viewer: User, now: datetime, lang: str) -> VillageOut:
    faces = people(db)
    users = {u.id: u for u in db.scalars(select(User))}
    seals: dict[int, list[tuple[datetime, str]]] = {}
    for uid, key, at in db.execute(select(Achievement.user_id, Achievement.key, Achievement.unlocked_at)):
        if key in achievements.BY_KEY:
            seals.setdefault(uid, []).append((srs.as_utc(at), key))
    last: dict[int, datetime] = {}
    for q in (
        select(DayLog.user_id, func.max(DayLog.completed_at)).group_by(DayLog.user_id),
        select(StoryRead.user_id, func.max(StoryRead.finished_at)).group_by(StoryRead.user_id),
        select(Achievement.user_id, func.max(Achievement.unlocked_at)).group_by(Achievement.user_id),
    ):
        for uid, at in db.execute(q):
            if at is not None:
                last[uid] = max(last.get(uid, srs.as_utc(at)), srs.as_utc(at))

    learners = []
    for uid, face in faces.items():
        mine = sorted(seals.get(uid, []), reverse=True)
        learners.append(LearnerOut(
            **face.model_dump(), me=uid == viewer.id, since=srs.as_utc(users[uid].created_at), seals=len(mine),
            recent_seals=[_seal(k, lang) for _, k in mine[:RECENT_SEALS]], last_active=last.get(uid),
        ))
    # Most recently active first, newcomers last by arrival: never by any count.
    learners.sort(key=lambda x: (x.last_active is not None, x.last_active or x.since, x.id), reverse=True)
    activity = _activity(db, now - timedelta(days=ACTIVITY_DAYS), None, ACTIVITY_MAX, lang)
    return VillageOut(me=viewer.id, learners=learners, activity=_with_reactions(db, viewer, activity))


def villager(db: Session, viewer: User, user_id: int, lang: str) -> VillagerOut:
    user = db.get(User, user_id)
    if user is None:
        raise NotFound(user_id)
    profile = db.get(Profile, user_id)
    earned = sorted(achievements.unlocked_at(db, user).items(), key=lambda kv: kv[1], reverse=True)
    themes = set(db.scalars(
        select(Story.theme).join(StoryRead, StoryRead.story_id == Story.id).where(StoryRead.user_id == user_id)
    ))
    return VillagerOut(
        id=user.id,
        name=public_name(user, profile),
        me=user.id == viewer.id,
        avatar=avatar_of(profile),
        since=srs.as_utc(user.created_at),
        sessions=db.scalar(select(func.count(DayLog.id)).where(DayLog.user_id == user_id)) or 0,
        stories_read=db.scalar(select(func.count(StoryRead.id)).where(StoryRead.user_id == user_id)) or 0,
        words_retained=learning.solid_count(db, user),
        achievements=[EarnedSealOut(**_seal(k, lang).model_dump(), unlocked_at=at)
                      for k, at in earned if k in achievements.BY_KEY],
        companions=[who for who, th in COMPANIONS if who == "kon" or themes & set(th)],
        activity=_with_reactions(db, viewer, _activity(db, None, user_id, CARD_ACTIVITY_MAX, lang)),
    )


# ---------------------------------------------------------------- reactions


def _owner(db: Session, target: str) -> int:
    kind, _, raw = target.partition(":")
    if kind not in KINDS or not re.fullmatch(r"[0-9]{1,9}", raw):
        raise Invalid(f"Unknown target: {target}")
    row = db.get(KINDS[kind], int(raw))
    if row is None:
        raise NotFound(target)
    return row.user_id


def toggle_reaction(db: Session, viewer: User, target: str, reaction: str, now: datetime) -> list[ReactionCount]:
    """Adds the reaction, or takes it back when it is already there. Raises Invalid for an unknown
    reaction or target, or for one's own activity; NotFound when the activity does not exist."""
    if reaction not in stickers.REACTIONS:
        raise Invalid(f"Unknown reaction: {reaction}")
    if _owner(db, target) == viewer.id:
        raise Invalid("Not on your own activity")
    existing = db.scalar(select(Reaction).where(
        Reaction.user_id == viewer.id, Reaction.target == target, Reaction.reaction == reaction))
    if existing is not None:
        db.execute(delete(Reaction).where(Reaction.id == existing.id))
        db.commit()
    else:
        db.add(Reaction(user_id=viewer.id, target=target, reaction=reaction, created_at=now))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()  # a double tap: it is there already
    return _reactions(db, viewer, [target]).get(target, [])

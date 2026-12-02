"""The idea box (意見箱): ideas and feedback, +1 from the others, a status set by an admin."""
from datetime import datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Idea, IdeaVote, User
from app.schemas.village import IDEA_MAX, IdeaIn, IdeaOut
from app.services import srs
from app.services.place import clean
from app.services.village import Forbidden, Invalid, NotFound, RateLimited, people

PER_DAY = 10


def _outs(db: Session, rows: list[Idea], viewer: User, admin: bool) -> list[IdeaOut]:
    ids = [i.id for i in rows]
    votes: dict[int, set[int]] = {}
    if ids:
        for idea_id, uid in db.execute(select(IdeaVote.idea_id, IdeaVote.user_id).where(IdeaVote.idea_id.in_(ids))):
            votes.setdefault(idea_id, set()).add(uid)
    faces = people(db, {i.user_id for i in rows})
    out = []
    for i in rows:
        mine = i.user_id == viewer.id
        voters = votes.get(i.id, set())
        out.append(IdeaOut(
            id=i.id, author=faces[i.user_id], body=i.body, category=i.category, mood=i.mood,
            screen=i.screen if mine or admin else None, status=i.status, votes=len(voters),
            voted=viewer.id in voters, mine=mine, can_delete=mine or admin, created_at=srs.as_utc(i.created_at),
        ))
    return out


def _one(db: Session, viewer: User, idea: Idea, admin: bool) -> IdeaOut:
    return _outs(db, [idea], viewer, admin)[0]


def _get(db: Session, idea_id: int) -> Idea:
    idea = db.get(Idea, idea_id)
    if idea is None:
        raise NotFound(idea_id)
    return idea


def list_ideas(db: Session, viewer: User, admin: bool) -> list[IdeaOut]:
    rows = list(db.scalars(select(Idea).order_by(Idea.created_at.desc(), Idea.id.desc())))
    return _outs(db, rows, viewer, admin)


def post(db: Session, user: User, body: IdeaIn, now: datetime, admin: bool) -> IdeaOut:
    text = clean(body.body)
    if not text:
        raise Invalid("Empty idea")
    if len(text) > IDEA_MAX:
        raise Invalid(f"An idea holds {IDEA_MAX} characters at most")
    n = db.scalar(select(func.count(Idea.id)).where(Idea.user_id == user.id, Idea.created_at > now - timedelta(days=1)))
    if n >= PER_DAY:
        raise RateLimited(86400)
    idea = Idea(user_id=user.id, body=text, category=body.category, mood=body.mood, screen=body.screen,
                created_at=now)
    db.add(idea)
    db.commit()
    return _one(db, user, idea, admin)


def vote(db: Session, user: User, idea_id: int, on: bool, now: datetime, admin: bool) -> IdeaOut:
    idea = _get(db, idea_id)
    if on:
        if idea.user_id == user.id:
            raise Invalid("Not on your own idea")
        if db.scalar(select(IdeaVote.id).where(IdeaVote.idea_id == idea_id, IdeaVote.user_id == user.id)) is None:
            db.add(IdeaVote(idea_id=idea_id, user_id=user.id, created_at=now))
            try:
                db.commit()
            except IntegrityError:
                db.rollback()  # a double tap: one vote it stays
    else:
        db.execute(delete(IdeaVote).where(IdeaVote.idea_id == idea_id, IdeaVote.user_id == user.id))
        db.commit()
    return _one(db, user, idea, admin)


def set_status(db: Session, user: User, idea_id: int, status: str, now: datetime) -> IdeaOut:
    """Admins only: the caller checks."""
    idea = _get(db, idea_id)
    idea.status, idea.status_at = status, now
    db.commit()
    return _one(db, user, idea, True)


def remove(db: Session, user: User, idea_id: int, admin: bool) -> None:
    idea = _get(db, idea_id)
    if idea.user_id != user.id and not admin:
        raise Forbidden(idea_id)
    db.execute(delete(IdeaVote).where(IdeaVote.idea_id == idea_id))
    db.delete(idea)
    db.commit()

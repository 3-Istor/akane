"""Mots retenus: the one definition, used by every screen (Home, Progress, Mon bilan, the Labo, the village).

A WORD is retained when its meaning card is solid (verified, stability of SOLID_DAYS or more). Reading cards are a
separate count, "lectures retenues". "En route": cards of that kind reviewed at least once for real (a ReviewLog, so
placement guesses do not count) and not solid yet."""
from dataclasses import dataclass

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import Card, ReviewLog, User
from app.services import srs


@dataclass(frozen=True)
class Retained:
    words: int  # meaning cards solid: "mots retenus"
    readings: int  # reading cards solid: "lectures retenues"
    words_on_way: int  # meaning cards reviewed, not solid: "en route"
    readings_on_way: int
    cards: int  # every card of the learner, new ones included


def _solid():
    return Card.verified.is_(True) & (func.coalesce(Card.stability, 0) >= srs.SOLID_DAYS)


def counts(db: Session, user: User | int) -> Retained:
    """One query for the learner's retained words and readings and those on their way."""
    uid = user if isinstance(user, int) else user.id
    reviewed = select(ReviewLog.id).where(ReviewLog.card_id == Card.id).exists()
    solid = _solid()

    def n(kind: str, cond):
        return func.sum(case(((Card.kind == kind) & cond, 1), else_=0))

    row = db.execute(
        select(
            n(srs.MEANING, solid), n(srs.READING, solid),
            n(srs.MEANING, ~solid & reviewed), n(srs.READING, ~solid & reviewed), func.count(Card.id),
        ).where(Card.user_id == uid)
    ).one()
    return Retained(*(int(v or 0) for v in row))


def words(db: Session, user: User | int) -> int:
    """Retained words only (the number Home shows), without the "en route" part."""
    uid = user if isinstance(user, int) else user.id
    return db.scalar(
        select(func.count(Card.id)).where(Card.user_id == uid, Card.kind == srs.MEANING, _solid())
    ) or 0


def words_by_user(db: Session) -> dict[int, int]:
    """Retained words of every learner (the Labo's dashboard)."""
    return dict(db.execute(
        select(Card.user_id, func.count(Card.id)).where(Card.kind == srs.MEANING, _solid()).group_by(Card.user_id)
    ).all())


def readings_by_user(db: Session) -> dict[int, int]:
    return dict(db.execute(
        select(Card.user_id, func.count(Card.id)).where(Card.kind == srs.READING, _solid()).group_by(Card.user_id)
    ).all())

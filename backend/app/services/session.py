from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Card, DayLog, Item, ReviewLog, Story, StoryRead, User
from app.schemas.learning import CardOut, ItemOut, ReviewOut, SessionOut, StoryBrief, WeekOut
from app.services import days, srs

DUE_LIMIT = 200
WEEK_GOAL = 5


def card_out(card: Card, item: Item, now: datetime) -> CardOut:
    return CardOut(
        card_id=card.id,
        is_new=card.last_review is None,
        item=ItemOut.model_validate(item, from_attributes=True),
        intervals={str(k): v for k, v in srs.preview_intervals(card, now).items()},
    )


def introduced_today(db: Session, user: User, now: datetime) -> int:
    today = days.today(now)
    rows = db.scalars(select(Card.introduced_at).where(Card.user_id == user.id))
    return sum(1 for at in rows if days.today(srs.as_utc(at)) == today)


def _next_story(db: Session, user: User) -> StoryBrief | None:
    finished = select(StoryRead.story_id).where(StoryRead.user_id == user.id)
    story = db.scalars(
        select(Story).where(Story.id.not_in(finished)).order_by(Story.sort_order).limit(1)
    ).first()
    return StoryBrief.model_validate(story, from_attributes=True) if story else None


def completed_on(db: Session, user: User, day) -> bool:
    return db.scalar(select(DayLog.id).where(DayLog.user_id == user.id, DayLog.day == day)) is not None


def _due_cards(db: Session, user: User, now: datetime) -> list[CardOut]:
    rows = db.execute(
        select(Card, Item)
        .join(Item, Item.id == Card.item_id)
        .where(Card.user_id == user.id, Card.due <= now)
        .order_by(Card.due, Card.id)
        .limit(DUE_LIMIT)
    ).all()
    return [card_out(c, i, now) for c, i in rows]


def start_session_without_new(db: Session, user: User, now: datetime) -> SessionOut:
    return SessionOut(
        due=_due_cards(db, user, now),
        new=[],
        story=_next_story(db, user),
        completed_today=completed_on(db, user, days.today(now)),
    )


def start_session(db: Session, user: User, now: datetime) -> SessionOut:
    due = _due_cards(db, user, now)

    quota = max(0, user.new_per_day - introduced_today(db, user, now))
    new: list[CardOut] = []
    if quota:
        has_card = select(Card.item_id).where(Card.user_id == user.id)
        items = db.scalars(
            select(Item).where(Item.id.not_in(has_card)).order_by(Item.freq_rank).limit(quota)
        ).all()
        pairs = [(srs.new_card(user.id, item.id, now), item) for item in items]
        db.add_all([c for c, _ in pairs])
        try:
            db.commit()
            new = [card_out(c, i, now) for c, i in pairs]
        except IntegrityError:
            # A concurrent request introduced the same items: keep its cards.
            db.rollback()
            return start_session_without_new(db, user, now)

    return SessionOut(
        due=due,
        new=new,
        story=_next_story(db, user),
        completed_today=completed_on(db, user, days.today(now)),
    )


def solid_count(db: Session, user: User) -> int:
    return db.scalar(
        select(func.count(Card.id)).where(
            Card.user_id == user.id,
            Card.verified.is_(True),
            Card.stability >= srs.SOLID_DAYS,
        )
    ) or 0


def review(db: Session, user: User, card_id: int, rating: int, duration_ms: int | None,
           now: datetime) -> ReviewOut | None:
    card = db.scalar(select(Card).where(Card.id == card_id, Card.user_id == user.id))
    if card is None:
        return None
    was_solid = srs.is_solid(card)
    state_before = card.state
    log = srs.apply_review(card, rating, now)
    log.state_before = state_before
    log.duration_ms = duration_ms
    db.add(log)
    db.commit()
    return ReviewOut(
        card_id=card.id,
        due=srs.as_utc(card.due),
        became_solid=(not was_solid) and srs.is_solid(card),
        solid_count=solid_count(db, user),
    )


def week_out(db: Session, user: User, now: datetime) -> WeekOut:
    monday, sunday = days.week_bounds(days.today(now))
    logged = set(
        db.scalars(
            select(DayLog.day).where(DayLog.user_id == user.id, DayLog.day >= monday, DayLog.day <= sunday)
        )
    )
    flags = [(monday.fromordinal(monday.toordinal() + i)) in logged for i in range(7)]
    return WeekOut(days=flags, done=sum(flags), goal=WEEK_GOAL)


def complete_session(db: Session, user: User, now: datetime) -> WeekOut:
    today = days.today(now)
    if not completed_on(db, user, today):
        db.add(DayLog(user_id=user.id, day=today, completed_at=now))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()  # concurrent completion: already recorded
    return week_out(db, user, now)

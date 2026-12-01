"""Repeated wrong readings and confusions between words, from typed answers."""
from datetime import datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import AnswerLog, Card, Item, User
from app.schemas.learning import Confusion, PitfallItem, PitfallsOut, RepeatedError
from app.services import kana, srs

WINDOW_DAYS = 60
MIN_COUNT = 2


def _item(item: Item) -> PitfallItem:
    return PitfallItem.model_validate(item, from_attributes=True)


def pitfalls(db: Session, user: User, now: datetime) -> PitfallsOut:
    base = (
        AnswerLog.user_id == user.id,
        AnswerLog.verdict == kana.WRONG,  # "close" answers never count
        AnswerLog.created_at >= now - timedelta(days=WINDOW_DAYS),
    )
    count = func.count(AnswerLog.id)
    last = func.max(AnswerLog.created_at)

    repeated_rows = db.execute(
        select(AnswerLog.item_id, AnswerLog.normalized, count, last)
        .where(*base, AnswerLog.normalized != "")
        .group_by(AnswerLog.item_id, AnswerLog.normalized)
        .having(count >= MIN_COUNT)
    ).all()
    confusion_rows = db.execute(
        select(AnswerLog.item_id, AnswerLog.confused_with_item_id, count, last)
        .where(*base, AnswerLog.confused_with_item_id.is_not(None))
        .group_by(AnswerLog.item_id, AnswerLog.confused_with_item_id)
        .having(count >= MIN_COUNT)
    ).all()

    ids = {r[0] for r in repeated_rows} | {r[0] for r in confusion_rows} | {r[1] for r in confusion_rows}
    items = {i.id: i for i in db.scalars(select(Item).where(Item.id.in_(ids)))} if ids else {}

    def order(rows):
        return sorted(rows, key=lambda r: (-r[2], -srs.as_utc(r[3]).timestamp()))

    return PitfallsOut(
        repeated=[
            RepeatedError(item=_item(items[i]), typed=typed, count=n, last_at=srs.as_utc(at))
            for i, typed, n, at in order(repeated_rows)
        ],
        confusions=[
            Confusion(item=_item(items[i]), confused_with=_item(items[o]), count=n, last_at=srs.as_utc(at))
            for i, o, n, at in order(confusion_rows)
        ],
    )


def review_now(db: Session, user: User, item_slugs: list[str], now: datetime) -> int:
    """Make the user's reading cards of these words due now; returns how many."""
    if not item_slugs:
        return 0
    item_ids = select(Item.id).where(Item.slug.in_(set(item_slugs)))
    result = db.execute(
        update(Card)
        .where(Card.user_id == user.id, Card.kind == srs.READING, Card.item_id.in_(item_ids))
        .values(due=now)
        .execution_options(synchronize_session=False)
    )
    db.commit()
    return result.rowcount or 0

"""Repeated wrong readings and confusions between words, from typed answers."""
from datetime import datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import AnswerLog, Card, Item, User
from app.schemas.learning import Confusion, PitfallItem, PitfallsOut, RepeatedError
from app.services import kana, srs
from app.services.language import FR, item_fields

WINDOW_DAYS = 60
MIN_COUNT = 2


def _item(item: Item, lang: str = FR) -> PitfallItem:
    return PitfallItem(**item_fields(item, lang))


def _base(user: User, since: datetime | None, item_ids: set[int] | None = None) -> tuple:
    where = (
        AnswerLog.user_id == user.id,
        AnswerLog.verdict == kana.WRONG,  # "close" answers never count
    )
    if since is not None:
        where = (*where, AnswerLog.created_at >= since)
    if item_ids is not None:
        where = (*where, AnswerLog.item_id.in_(item_ids))
    return where


def _repeated_rows(db: Session, base: tuple) -> list:
    """(item_id, normalized, count, last) of identical wrong answers given MIN_COUNT times or more."""
    count = func.count(AnswerLog.id)
    return db.execute(
        select(AnswerLog.item_id, AnswerLog.normalized, count, func.max(AnswerLog.created_at))
        .where(*base, AnswerLog.normalized != "")
        .group_by(AnswerLog.item_id, AnswerLog.normalized)
        .having(count >= MIN_COUNT)
    ).all()


def _confusion_rows(db: Session, base: tuple) -> list:
    """(item_id, confused_with_item_id, count, last) of confusions seen MIN_COUNT times or more."""
    count = func.count(AnswerLog.id)
    # (A typed for B) and (B typed for A) are one pair: counts add up, the
    # direction seen most often (then most recently) is the one shown.
    pairs: dict[frozenset, list] = {}
    for i, o, n, at in db.execute(
        select(AnswerLog.item_id, AnswerLog.confused_with_item_id, count, func.max(AnswerLog.created_at))
        .where(*base, AnswerLog.confused_with_item_id.is_not(None))
        .group_by(AnswerLog.item_id, AnswerLog.confused_with_item_id)
    ).all():
        key = frozenset((i, o))
        cur = pairs.get(key)
        if cur is None:
            pairs[key] = [i, o, n, at, n]
            continue
        cur[2] += n
        if (n, srs.as_utc(at)) > (cur[4], srs.as_utc(cur[3])):
            cur[0], cur[1], cur[4] = i, o, n
        cur[3] = max(srs.as_utc(cur[3]), srs.as_utc(at))
    return [tuple(p[:4]) for p in pairs.values() if p[2] >= MIN_COUNT]


def pitfall_item_ids(
    db: Session, user: User, since: datetime | None, item_ids: set[int] | None = None
) -> set[int]:
    """Items that are pitfalls by the rules of `pitfalls` over answers given
    since `since` (all answers when None): repeated errors, and both words of
    a confusion. With `item_ids`, only answers to those items are read."""
    base = _base(user, since, item_ids)
    ids = {r[0] for r in _repeated_rows(db, base)}
    for i, o, _, _ in _confusion_rows(db, base):
        ids |= {i, o}
    return ids


def pitfalls(db: Session, user: User, now: datetime, lang: str = FR) -> PitfallsOut:
    base = _base(user, now - timedelta(days=WINDOW_DAYS))
    repeated_rows = _repeated_rows(db, base)
    confusion_rows = _confusion_rows(db, base)

    ids = {r[0] for r in repeated_rows} | {r[0] for r in confusion_rows} | {r[1] for r in confusion_rows}
    items = {i.id: i for i in db.scalars(select(Item).where(Item.id.in_(ids)))} if ids else {}

    def order(rows):
        return sorted(rows, key=lambda r: (-r[2], -srs.as_utc(r[3]).timestamp()))

    return PitfallsOut(
        repeated=[
            RepeatedError(item=_item(items[i], lang), typed=typed, count=n, last_at=srs.as_utc(at))
            for i, typed, n, at in order(repeated_rows)
        ],
        confusions=[
            Confusion(item=_item(items[i], lang), confused_with=_item(items[o], lang), count=n, last_at=srs.as_utc(at))
            for i, o, n, at in order(confusion_rows)
        ],
    )


def review_now(db: Session, user: User, item_slugs: list[str], now: datetime, meaning: bool = False) -> int:
    """Make the user's reading cards of these words due now (and their meaning cards with `meaning`, for Mes erreurs);
    returns how many."""
    if not item_slugs:
        return 0
    item_ids = select(Item.id).where(Item.slug.in_(set(item_slugs)))
    kinds = [srs.READING, srs.MEANING] if meaning else [srs.READING]
    result = db.execute(
        update(Card)
        .where(Card.user_id == user.id, Card.kind.in_(kinds), Card.item_id.in_(item_ids))
        .values(due=now)
        .execution_options(synchronize_session=False)
    )
    db.commit()
    return result.rowcount or 0

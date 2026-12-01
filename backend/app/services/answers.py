from datetime import datetime

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.content.schema import has_kanji
from app.models import AnswerLog, Card, Item, User
from app.services import kana


def kanji_of(text: str) -> set[str]:
    return {c for c in text if has_kanji(c)}


def confused_with(db: Session, item: Item, normalized: str) -> int | None:
    """Another item read exactly `normalized` that shares a kanji with `item`
    or is written the same; the most frequent one when several match."""
    if not normalized:
        return None
    related = [Item.jp == item.jp] + [Item.jp.contains(k) for k in sorted(kanji_of(item.jp))]
    candidates = db.scalars(
        select(Item).where(Item.id != item.id, or_(*related)).order_by(Item.freq_rank, Item.id)
    )
    for other in candidates:
        if kana.normalize(other.reading) == normalized:
            return other.id
    return None


def record_answer(db: Session, user: User, card: Card, typed: str, now: datetime) -> str:
    """Judge a typed reading, add an AnswerLog (committed with the review) and
    return the verdict."""
    item = db.get(Item, card.item_id)
    normalized = kana.normalize(typed)
    verdict = kana.verdict(normalized, item.reading)
    db.add(
        AnswerLog(
            user_id=user.id,
            card_id=card.id,
            item_id=item.id,
            kind=card.kind,
            typed=typed[: kana.MAX_LEN],
            normalized=normalized,
            verdict=verdict,
            confused_with_item_id=confused_with(db, item, normalized) if verdict == kana.WRONG else None,
            created_at=now,
        )
    )
    return verdict

from datetime import datetime

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.content.schema import has_kanji
from app.models import AnswerLog, Card, Item, User
from app.services import events, kana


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


class NotAReadingCard(Exception):
    """A typed answer was checked on a meaning card."""


def check(db: Session, user: User, card_id: int, typed: str) -> tuple[str, str | None] | None:
    """Verdict and hint code for a typed reading, writing nothing. None when the
    card is not the user's. Raises NotAReadingCard."""
    card = db.scalar(select(Card).where(Card.id == card_id, Card.user_id == user.id))
    if card is None:
        return None
    if card.kind != "reading":
        raise NotAReadingCard(card.id)
    item = db.get(Item, card.item_id)
    normalized = kana.normalize(typed)
    verdict = kana.verdict(normalized, item.reading)
    return verdict, None if verdict == kana.CORRECT else kana.diagnose(normalized, item.reading)


def record_answer(db: Session, user: User, card: Card, typed: str, now: datetime,
                  confident: bool | None = None, first_typed: str | None = None) -> str:
    """Judge a typed reading, add an AnswerLog (committed with the review) and
    return the verdict. A confident wrong answer is a golden error; a first try
    before a hint adds a hint_shown event."""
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
            confident=confident,
            first_typed=first_typed[: kana.MAX_LEN] if first_typed else None,
            created_at=now,
        )
    )
    if confident is True and verdict == kana.WRONG:
        events.add_event(db, user, "golden_error", now, feature="golden")
    if first_typed and kana.verdict(kana.normalize(first_typed), item.reading) != kana.CORRECT:
        code = kana.diagnose(kana.normalize(first_typed), item.reading)
        events.add_event(db, user, "hint_shown", now, feature="hint", props={"code": code})
    return verdict

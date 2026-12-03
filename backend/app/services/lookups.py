from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Item, LookupLog, Story, User
from app.schemas.learning import LookupIn


class UnknownItem(Exception):
    pass


class UnknownStory(Exception):
    pass


def record_lookup(db: Session, user: User, body: LookupIn, now: datetime) -> None:
    """Raises UnknownItem (422) or UnknownStory (404). Without item_slug, the item is
    taken from the story segment's `s` when story_slug and segment_index point at one."""
    item_id = None
    if body.item_slug is not None:
        item_id = db.scalar(select(Item.id).where(Item.slug == body.item_slug))
        if item_id is None:
            raise UnknownItem(body.item_slug)
    story = None
    if body.story_slug is not None:
        story = db.scalar(select(Story).where(Story.slug == body.story_slug))
        if story is None:
            raise UnknownStory(body.story_slug)
        idx = body.segment_index
        if item_id is None and idx is not None and idx < len(story.segments):
            seg = story.segments[idx]
            slug = seg.get("s") if isinstance(seg, dict) else None
            if slug:
                item_id = db.scalar(select(Item.id).where(Item.slug == slug))
    db.add(
        LookupLog(
            user_id=user.id,
            kind=body.kind,
            item_id=item_id,
            story_id=story.id if story else None,
            segment_index=body.segment_index,
            created_at=now,
        )
    )
    db.commit()


# Mon bilan, the turn of the screw: a word looked up this often in stories lately, and not yet retained, comes first.
PRESS_MIN = 3
PRESS_DAYS = 14


def pressing_item_ids(db: Session, user: User, now: datetime) -> list[int]:
    """Items looked up PRESS_MIN times or more in stories in the last PRESS_DAYS days whose meaning card is not
    solid (or that have none yet), most looked up first."""
    from datetime import timedelta

    from sqlalchemy import func

    from app.models import Card
    from app.services import srs

    count = func.count(LookupLog.id)
    rows = db.execute(
        select(LookupLog.item_id, count)
        .where(LookupLog.user_id == user.id, LookupLog.story_id.is_not(None), LookupLog.item_id.is_not(None),
               LookupLog.created_at >= now - timedelta(days=PRESS_DAYS))
        .group_by(LookupLog.item_id)
        .having(count >= PRESS_MIN)
        .order_by(count.desc(), LookupLog.item_id)
    ).all()
    ids = [r[0] for r in rows]
    if not ids:
        return []
    solid = set(db.scalars(select(Card.item_id).where(
        Card.user_id == user.id, Card.kind == srs.MEANING, Card.item_id.in_(ids), Card.verified.is_(True),
        Card.stability >= srs.SOLID_DAYS,
    )))
    return [i for i in ids if i not in solid]


def pressing_first(db: Session, user: User, now: datetime, cards: list) -> list:
    """Due cards (CardOut) of the pressing words first, most looked up first; never a card that is not due."""
    ids = pressing_item_ids(db, user, now)
    if not ids:
        return cards
    slugs = dict(db.execute(select(Item.id, Item.slug).where(Item.id.in_(ids))).all())
    rank = {slugs[i]: n for n, i in enumerate(ids) if i in slugs}
    first = sorted((c for c in cards if c.item.slug in rank), key=lambda c: rank[c.item.slug])
    return first + [c for c in cards if c.item.slug not in rank]

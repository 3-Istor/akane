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

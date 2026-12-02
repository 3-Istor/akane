"""La place (広場): one shared chat, plain text and home-made stickers, read by polling.

Nothing is kept in memory: the rate limit counts rows, and a poll says which
messages are new (ids after the last one seen) and which were deleted since the
previous poll (its cursor), so any pod can answer and nights asleep change nothing.
"""
import re
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Message, User
from app.schemas.village import MESSAGE_MAX, MessageOut, PlaceOut, PersonOut
from app.services import srs, stickers
from app.services.village import Forbidden, Invalid, NotFound, RateLimited, people

PAGE = 50  # the latest messages a first load shows
POLL_MAX = 100
# Per user: at most 6 messages a minute and 200 a day.
LIMITS = [(timedelta(minutes=1), 6), (timedelta(days=1), 200)]

# Control characters other than the line feed and the tab; also the bidi overrides.
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f‪-‮⁦-⁩]")


def clean(text: str) -> str:
    """Plain text as it is stored: no control characters, at most one blank line in a row, trimmed."""
    text = _CONTROL.sub("", (text or "").replace("\r\n", "\n").replace("\r", "\n"))
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _out(m: Message, author: PersonOut, viewer: User, admin: bool) -> MessageOut:
    mine = m.user_id == viewer.id
    return MessageOut(id=m.id, author=author, body=m.body, sticker=m.sticker, created_at=srs.as_utc(m.created_at),
                      mine=mine, can_delete=mine or admin)


def _outs(db: Session, rows: list[Message], viewer: User, admin: bool) -> list[MessageOut]:
    faces = people(db, {m.user_id for m in rows})
    return [_out(m, faces[m.user_id], viewer, admin) for m in rows]


def read(db: Session, viewer: User, admin: bool, now: datetime, after: int = 0,
         since: datetime | None = None) -> PlaceOut:
    live = select(Message).where(Message.deleted_at.is_(None))
    if after:
        rows = list(db.scalars(live.where(Message.id > after).order_by(Message.id).limit(POLL_MAX)))
    else:
        rows = list(reversed(db.scalars(live.order_by(Message.id.desc()).limit(PAGE)).all()))
    deleted = []
    if since is not None:
        deleted = list(db.scalars(select(Message.id).where(Message.deleted_at >= since).order_by(Message.id)))
    return PlaceOut(messages=_outs(db, rows, viewer, admin), deleted=deleted, cursor=now)


def post(db: Session, user: User, body: str, sticker: str | None, now: datetime, admin: bool) -> MessageOut:
    text = clean(body)
    if len(text) > MESSAGE_MAX:
        raise Invalid(f"A message holds {MESSAGE_MAX} characters at most")
    if sticker is not None and not stickers.is_sticker(sticker):
        raise Invalid(f"Unknown sticker: {sticker}")
    if not text and sticker is None:
        raise Invalid("Empty message")
    for window, most in LIMITS:
        n = db.scalar(select(func.count(Message.id)).where(Message.user_id == user.id,
                                                           Message.created_at > now - window))
        if n >= most:
            raise RateLimited(int(window.total_seconds()))
    m = Message(user_id=user.id, body=text, sticker=sticker, created_at=now)
    db.add(m)
    db.commit()
    return _outs(db, [m], user, admin)[0]


def remove(db: Session, user: User, message_id: int, now: datetime, admin: bool) -> None:
    """One's own message, or any message for an admin. The text goes for good."""
    m = db.get(Message, message_id)
    if m is None or m.deleted_at is not None:
        raise NotFound(message_id)
    if m.user_id != user.id and not admin:
        raise Forbidden(message_id)
    m.body, m.sticker, m.deleted_at, m.deleted_by = "", None, now, user.id
    db.commit()

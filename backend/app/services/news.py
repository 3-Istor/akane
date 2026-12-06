"""Les nouveautés (#/nouveautes): the entries of backend/content/news.json in the learner's language, which of them the
learner has not seen yet, and "seen" for all of them once the screen is opened. Kept on the account
(`users.news_seen`, the ids seen), so a count read on the phone is gone on the computer too.

An entry dated on or before the day the account was made never counts as new: a newcomer is not greeted with the whole
history. Design: docs/superpowers/specs/2026-12-06-nouveautes-design.md.
"""
from __future__ import annotations

from datetime import timezone

from sqlalchemy.orm import Session

from app.content import news as news_content
from app.models import User
from app.services.days import today
from app.services.language import pick


def _created_day(user: User):
    created = user.created_at
    if created is None:
        return None
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    return today(created)


def unseen_ids(user: User, content: news_content.NewsContent | None = None) -> set[str]:
    content = content or news_content.content()
    seen = set(user.news_seen or [])
    since = _created_day(user)
    return {e.id for e in content.entries if e.id not in seen and (since is None or e.date > since)}


def unseen_count(user: User) -> int:
    """For GET /api/me (and so the `me` of GET /api/home): the file is in memory, the ids on the user's row."""
    try:
        return len(unseen_ids(user))
    except Exception:  # a broken file never breaks /me: the content sync stops such a release anyway
        return 0


def listing(user: User, lang: str) -> dict:
    content = news_content.content()
    new = unseen_ids(user, content)
    entries = [
        {
            "id": e.id,
            "date": e.date.isoformat(),
            "version": e.version,
            "kind": e.kind,
            "title_fr": pick(e.title_fr, e.title_en, lang),
            "text_fr": pick(e.text_fr, e.text_en, lang),
            "link": e.link,
            "labo": e.labo,
            "action": e.action,
            "new": e.id in new,
        }
        for e in content.entries
    ]
    return {"entries": entries, "unseen": len(new)}


# Ids seen that this file does not hold (a newer release's, read on a pod still on the old version during a rollout):
# kept so they do not come back as new, at most this many, so the list stays bounded by the file plus a few.
KEEP_UNKNOWN = 20


def mark_seen(db: Session, user: User) -> int:
    """Every entry of the file is seen. The list holds the file's ids, plus at most KEEP_UNKNOWN ids it does not hold
    (newest kept); nothing is written when nothing changes. -> the count left: 0."""
    ids = news_content.content().ids
    known = set(ids)
    unknown = [i for i in (user.news_seen or []) if isinstance(i, str) and i not in known]
    seen = ids + unknown[:KEEP_UNKNOWN]
    if user.news_seen != seen:
        user.news_seen = seen
        db.commit()
    return 0

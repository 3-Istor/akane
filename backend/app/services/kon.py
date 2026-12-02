"""Kon apprend aussi (Labo flag `kon_learns`): once a day, Kon "makes" one of the learner's own recent
typed-reading mistakes and the learner corrects him. A light retrieval: no FSRS rating, one event.
Design: docs/superpowers/specs/2026-12-02-kon-veillee-survie-design.md."""
import random
import re
from datetime import datetime, time, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AnswerLog, Event, Item, User
from app.services import days, events, kana, srs
from app.services.language import FR, pick

WINDOW_DAYS = 30  # mistakes older than this are left alone
REST_DAYS = 7  # a word corrected with Kon waits this long before he gets it wrong again
FEATURE = "kon_learns"
_ORDER = {"golden": 0, "confusion": 1, "typo": 2}
_LATIN = re.compile(r"[a-z]")
_VOICED = "かきくけこさしすせそたちつてとはひふへほ"
_LONG = {"う", "い"}


def _day_start(now: datetime) -> datetime:
    return datetime.combine(days.today(now), time(0), tzinfo=days.PARIS).astimezone(timezone.utc)


def _lessons_since(db: Session, user: User, since: datetime) -> list[Event]:
    return list(
        db.scalars(select(Event).where(Event.user_id == user.id, Event.name == "kon_lesson", Event.created_at >= since))
    )


def lesson_today(db: Session, user: User, now: datetime) -> bool:
    return bool(_lessons_since(db, user, _day_start(now)))


def kind_of(log: AnswerLog) -> str:
    if log.confident is True and log.verdict == kana.WRONG:
        return "golden"
    if log.confused_with_item_id is not None:
        return "confusion"
    return "typo"


def variants(reading: str) -> list[str]:
    """Near misses of a reading, in a fixed order: dakuten moved, small っ added or dropped, a long vowel dropped."""
    out = []
    for i, c in enumerate(reading):
        if c in _VOICED:
            out.append(reading[:i] + chr(ord(c) + 1) + reading[i + 1:])
        elif chr(ord(c) - 1) in _VOICED:
            out.append(reading[:i] + chr(ord(c) - 1) + reading[i + 1:])
    if "っ" in reading:
        out.append(reading.replace("っ", "", 1))
    elif len(reading) >= 3:
        out.append(reading[:1] + "っ" + reading[1:])
    for i in range(1, len(reading)):
        if reading[i] in _LONG:
            out.append(reading[:i] + reading[i + 1:])
    return out


def choices(log: AnswerLog, right: str) -> list[str]:
    picked = [right, log.normalized]
    for v in variants(right):
        if v not in picked:
            picked.append(v)
            break
    random.Random(log.id).shuffle(picked)
    return picked


def _candidates(db: Session, user: User, now: datetime) -> list[tuple[AnswerLog, Item]]:
    since = now - timedelta(days=WINDOW_DAYS)
    today = days.today(now)
    resting = {
        (e.props or {}).get("item") for e in _lessons_since(db, user, now - timedelta(days=REST_DAYS))
    }
    rows = db.execute(
        select(AnswerLog, Item)
        .join(Item, Item.id == AnswerLog.item_id)
        .where(
            AnswerLog.user_id == user.id,
            AnswerLog.verdict.in_((kana.WRONG, kana.CLOSE)),
            AnswerLog.created_at >= since,
        )
        .order_by(AnswerLog.created_at.desc(), AnswerLog.id.desc())
    ).all()
    out = []
    for log, item in rows:
        right = kana.normalize(item.reading)
        if days.today(srs.as_utc(log.created_at)) >= today or item.slug in resting:
            continue
        if not log.normalized or _LATIN.search(log.normalized) or log.normalized == right:
            continue
        out.append((log, item))
    return out


def _right_since(db: Session, user: User, item_ids: set[int]) -> dict[int, datetime]:
    """Latest correct answer per item."""
    if not item_ids:
        return {}
    latest: dict[int, datetime] = {}
    for item_id, at in db.execute(
        select(AnswerLog.item_id, AnswerLog.created_at).where(
            AnswerLog.user_id == user.id, AnswerLog.item_id.in_(item_ids), AnswerLog.verdict == kana.CORRECT
        )
    ):
        at = srs.as_utc(at)
        if item_id not in latest or at > latest[item_id]:
            latest[item_id] = at
    return latest


def pick_mistake(db: Session, user: User, now: datetime, lang: str = FR) -> dict | None:
    if not events.flags_of(user)[FEATURE] or lesson_today(db, user, now):
        return None
    candidates = _candidates(db, user, now)
    if not candidates:
        return None
    right_at = _right_since(db, user, {item.id for _, item in candidates})

    def rank(pair):
        log, item = pair
        known = right_at.get(item.id) is not None and right_at[item.id] > srs.as_utc(log.created_at)
        return (_ORDER[kind_of(log)], not known, -srs.as_utc(log.created_at).timestamp(), -log.id)

    log, item = min(candidates, key=rank)
    other = db.get(Item, log.confused_with_item_id) if log.confused_with_item_id else None
    return {
        "answer_id": log.id,
        "kind": kind_of(log),
        "word": {"slug": item.slug, "jp": item.jp, "meaning_fr": pick(item.meaning_fr, item.meaning_en, lang)},
        "kon_reading": log.normalized,
        "choices": choices(log, kana.normalize(item.reading)),
        "confused_with": (
            {"jp": other.jp, "meaning_fr": pick(other.meaning_fr, other.meaning_en, lang)} if other else None
        ),
    }


def correct(db: Session, user: User, answer_id: int, typed: str, via: str, now: datetime) -> dict | None:
    """Judge the learner's correction of Kon. None when the answer is not the learner's.
    The day's first correction is kept as a `kon_lesson` event; no card changes."""
    log = db.scalar(select(AnswerLog).where(AnswerLog.id == answer_id, AnswerLog.user_id == user.id))
    if log is None:
        return None
    item = db.get(Item, log.item_id)
    verdict = kana.verdict(kana.normalize(typed), item.reading)
    if not lesson_today(db, user, now):
        events.add_event(db, user, "kon_lesson", now, feature=FEATURE,
                         props={"kind": kind_of(log), "verdict": verdict, "via": via, "item": item.slug})
        db.commit()
    return {"verdict": verdict, "reading": item.reading, "kon_reading": log.normalized}

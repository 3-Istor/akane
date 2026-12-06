"""Le cap JLPT: adaptive tests, overview and drills over the bank (app/content/jlpt.py).

The test state is rebuilt from the stored answers at each step; the math lives in
services/jlpt_cat.py. Choices: docs/superpowers/specs/2026-12-02-jlpt-design.md.
"""
import random
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.content.jlpt import (
    LEVELS,
    LISTENING,
    LISTENING_DB,
    SECTIONS,
    JlptItem,
    ListeningScript,
    bank,
    bank_by_id,
    listening,
    listening_by_id,
)
from app.models import Card, Item, JlptAttempt, JlptResponse, User
from app.services import jlpt_cat as cat
from app.services import srs
from app.services.events import add_event
from app.services.language import FR, pick
from app.services.placement import story_word_due

RETEST_AFTER = timedelta(days=14)
STALE_AFTER = timedelta(days=1)  # an unfinished test older than this is left behind
DRILL_SIZE = 8
DRILL_FORGET = timedelta(days=7)  # items right in a drill this recently are not drilled again


def _aware(dt: datetime | None) -> datetime | None:
    """SQLite gives naive datetimes back; they were stored in UTC."""
    if dt is not None and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def item_out(item: JlptItem | ListeningScript) -> dict:
    if isinstance(item, ListeningScript):
        # The script is never sent before the answer: the learner hears it (/audio/jlpt/<id>.m4a).
        return {
            "id": item.id,
            "level": item.level,
            "section": LISTENING,
            "type": item.type,
            "question": item.question,
            "options": [o.t for o in item.options],
        }
    return {
        "id": item.id,
        "level": item.level,
        "section": item.section,
        "type": item.type,
        "stem": item.stem,
        "target": item.target,
        "passage": item.passage,
        "question": item.question,
        "options": [o.t for o in item.options],
    }


def _explanation(item: JlptItem | ListeningScript, lang: str) -> str:
    return pick(item.explanation_fr, item.explanation_en, lang)


# ------------------------------------------------------------------ tests

def _own_attempt(db: Session, user: User, attempt_id: int) -> JlptAttempt:
    attempt = db.get(JlptAttempt, attempt_id)
    if attempt is None or attempt.user_id != user.id:
        raise HTTPException(status_code=404, detail="Test not found")
    return attempt


def _responses(db: Session, attempt: JlptAttempt) -> list[JlptResponse]:
    return list(
        db.scalars(select(JlptResponse).where(JlptResponse.attempt_id == attempt.id).order_by(JlptResponse.id))
    )


def _state(attempt: JlptAttempt, responses: list[JlptResponse]) -> cat.TestState:
    state = cat.TestState(seed=attempt.seed, avoid=frozenset(attempt.avoid or ()))
    state.items = [(r.item_id, r.section, r.b, r.correct) for r in responses]
    return state


def open_attempt(db: Session, user: User, now: datetime) -> JlptAttempt | None:
    """The test under way, if any (not stale)."""
    return _open(db, user, now)


def _finished(db: Session, user: User) -> list[JlptAttempt]:
    return list(
        db.scalars(
            select(JlptAttempt)
            .where(JlptAttempt.user_id == user.id, JlptAttempt.finished_at.is_not(None))
            .order_by(JlptAttempt.finished_at, JlptAttempt.id)
        )
    )


def _open(db: Session, user: User, now: datetime) -> JlptAttempt | None:
    attempt = db.scalar(
        select(JlptAttempt)
        .where(JlptAttempt.user_id == user.id, JlptAttempt.finished_at.is_(None))
        .order_by(JlptAttempt.started_at.desc(), JlptAttempt.id.desc())
    )
    if attempt is None or now - _aware(attempt.started_at) > STALE_AFTER:
        return None
    return attempt


def result_of(responses: list[JlptResponse]) -> dict:
    pairs = [(r.b, r.correct) for r in responses]
    sections = {s: cat.section_summary([(r.b, r.correct) for r in responses if r.section == s]) for s in SECTIONS}
    sections["listening"] = None
    return {"overall": cat.summarize(pairs), "sections": sections}


def test_out(db: Session, attempt: JlptAttempt, lang: str = FR) -> dict:
    responses = _responses(db, attempt)
    out = {
        "id": attempt.id,
        "started_at": attempt.started_at,
        "finished_at": attempt.finished_at,
        "answered": len(responses),
        "min_items": cat.MIN_ITEMS,
        "max_items": cat.MAX_ITEMS,
        "item": None,
    }
    if attempt.finished_at is None:
        item = bank_by_id().get(attempt.pending_item or "")
        out["item"] = item_out(item) if item else None
        return out
    out["result"] = attempt.result
    by_id = bank_by_id()
    out["answers"] = [
        {
            "item": item_out(by_id[r.item_id]),
            "choice": r.choice,
            "answer": by_id[r.item_id].answer,
            "correct": r.correct,
            "explanation_fr": _explanation(by_id[r.item_id], lang),
        }
        for r in responses
        if r.item_id in by_id
    ]
    return out


def start_test(db: Session, user: User, now: datetime, lang: str = FR) -> dict:
    """Resume the test in progress, or start one."""
    attempt = _open(db, user, now)
    if attempt is None:
        done = _finished(db, user)
        avoid = [r.item_id for r in _responses(db, done[-1])] if done else []
        attempt = JlptAttempt(user_id=user.id, seed=secrets.randbelow(2**31), avoid=avoid, started_at=now)
        first = cat.next_item(bank(), cat.TestState(seed=attempt.seed, avoid=frozenset(avoid)))
        attempt.pending_item = first.id
        db.add(attempt)
        add_event(db, user, "jlpt_test", now, props={"step": "start"})
        db.commit()
    return test_out(db, attempt, lang)


def get_test(db: Session, user: User, attempt_id: int, lang: str = FR) -> dict:
    return test_out(db, _own_attempt(db, user, attempt_id), lang)


def answer_test(
    db: Session, user: User, attempt_id: int, item_id: str, choice: int | None, now: datetime, lang: str = FR
) -> dict:
    """Record the answer to the current question and move on. Idempotent: an item of this test already answered (a
    double tap, a retry after a lost response) is answered with the test as it stands, the first answer kept."""
    # The test's row is locked (PostgreSQL) so two taps are handled one after the other; the unique index on
    # (attempt_id, item_id) backs it up.
    attempt = db.scalars(select(JlptAttempt).where(JlptAttempt.id == attempt_id).with_for_update()).first()
    if attempt is None or attempt.user_id != user.id:
        raise HTTPException(status_code=404, detail="Test not found")
    if _answered(db, attempt, item_id):
        return test_out(db, attempt, lang)
    if attempt.finished_at is not None:
        raise HTTPException(status_code=409, detail="This test is finished")
    if item_id != attempt.pending_item:
        raise HTTPException(status_code=409, detail="This is not the current question")
    item = bank_by_id().get(item_id)
    if item is None:
        raise HTTPException(status_code=409, detail="This question is no longer in the bank")
    db.add(
        JlptResponse(
            user_id=user.id, attempt_id=attempt.id, mode="test", item_id=item.id, level=item.level,
            section=item.section, b=item.b, choice=choice, correct=choice == item.answer, created_at=now,
        )
    )
    try:
        db.flush()
    except IntegrityError:
        # The other tap got there first (without the row lock, as on SQLite): its answer stands.
        db.rollback()
        return test_out(db, _own_attempt(db, user, attempt_id), lang)
    responses = _responses(db, attempt)
    state = _state(attempt, responses)
    items = bank()
    following = None if cat.should_stop(state.responses, cat.askable_items(items, state)) else cat.next_item(items, state)
    if following is None:
        result = result_of(responses)
        attempt.finished_at = now
        attempt.pending_item = None
        attempt.theta = result["overall"]["theta"]
        attempt.se = result["overall"]["se"]
        attempt.result = result
        add_event(db, user, "jlpt_test", now, props={"step": "done", "n": len(responses)})
    else:
        attempt.pending_item = following.id
    db.commit()
    return test_out(db, attempt, lang)


def _answered(db: Session, attempt: JlptAttempt, item_id: str) -> bool:
    return db.scalar(
        select(JlptResponse.id).where(JlptResponse.attempt_id == attempt.id, JlptResponse.item_id == item_id).limit(1)
    ) is not None


# ------------------------------------------------------------------ overview

def weakest_section(result: dict | None) -> str | None:
    if not result:
        return None
    measured = [(est["theta"], s) for s, est in result.get("sections", {}).items() if est and s in SECTIONS]
    return min(measured)[1] if measured else None


def overview(db: Session, user: User, now: datetime) -> dict:
    done = _finished(db, user)
    history = [{"id": a.id, "finished_at": a.finished_at, "overall": a.result["overall"]} for a in done if a.result]
    last = done[-1] if done else None
    open_ = _open(db, user, now)
    counts = {level: sum(1 for i in bank() if i.level == level) for level in LEVELS}
    return {
        "last": history[-1] if history else None,
        "last_result": last.result if last else None,
        "history": history,
        "in_progress": {"id": open_.id, "answered": len(_responses(db, open_))} if open_ else None,
        "next_test_at": _aware(last.finished_at) + RETEST_AFTER if last else None,
        "weakest": weakest_section(last.result if last else None),
        "bank": counts,
    }


# ------------------------------------------------------------------ drills

def _section_theta(db: Session, user: User, section: str) -> float:
    done = _finished(db, user)
    if not done or not done[-1].result:
        return cat.PRIOR_MEAN
    result = done[-1].result
    est = result["sections"].get(section) or result["overall"]
    return est["theta"]


def drill(db: Session, user: User, section: str | None, now: datetime, audio: set[str] | None = None) -> dict:
    """audio: for listening, the item ids whose audio the app has (its jlpt index); None: every item."""
    if section is None:
        done = _finished(db, user)
        section = weakest_section(done[-1].result if done else None) or "vocab"
    target = cat.drill_target(_section_theta(db, user, section))
    recent = set(
        db.scalars(
            select(JlptResponse.item_id).where(
                JlptResponse.user_id == user.id,
                JlptResponse.mode == "drill",
                JlptResponse.correct.is_(True),
                JlptResponse.created_at >= now - DRILL_FORGET,
            )
        )
    )
    waiting = set(
        db.scalars(
            select(JlptAttempt.pending_item).where(
                JlptAttempt.user_id == user.id, JlptAttempt.finished_at.is_(None)
            )
        )
    )
    if section == LISTENING:
        pool = [i for i in listening() if audio is None or i.id in audio]
    else:
        pool = [i for i in bank() if i.section == section and i.id not in waiting]
    fresh = [i for i in pool if i.id not in recent]
    rng = random.Random()
    # Closest to the target first, a little shuffled so that two drills differ.
    ranked = sorted(fresh, key=lambda i: abs(i.b - target) + rng.uniform(0, 0.3))
    chosen = ranked[:DRILL_SIZE]
    if len(chosen) < DRILL_SIZE:
        chosen += sorted((i for i in pool if i.id in recent), key=lambda i: abs(i.b - target))[: DRILL_SIZE - len(chosen)]
    chosen.sort(key=lambda i: i.b)
    add_event(db, user, "jlpt_drill", now, props={"section": section})
    db.commit()
    return {"section": section, "items": [item_out(i) for i in chosen]}


def _word(db: Session, item: JlptItem) -> Item | None:
    return db.scalar(select(Item).where(Item.slug == item.word)) if item.word else None


def _has_meaning_card(db: Session, user: User, word: Item) -> bool:
    return (
        db.scalar(
            select(Card.id).where(Card.user_id == user.id, Card.item_id == word.id, Card.kind == srs.MEANING)
        )
        is not None
    )


def drill_answer(db: Session, user: User, item_id: str, choice: int | None, now: datetime, lang: str = FR) -> dict:
    item = bank_by_id().get(item_id) or listening_by_id().get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Unknown item")
    # A drill answer reveals the key: never for the question a test of this learner is waiting on.
    pending = db.scalar(
        select(JlptAttempt.id).where(
            JlptAttempt.user_id == user.id,
            JlptAttempt.finished_at.is_(None),
            JlptAttempt.pending_item == item.id,
        )
    )
    if pending is not None:
        raise HTTPException(status_code=409, detail="This question is waiting in your test")
    if choice is not None and choice >= len(item.options):
        raise HTTPException(status_code=422, detail="No such option")
    correct = choice == item.answer
    heard = isinstance(item, ListeningScript)
    db.add(
        JlptResponse(
            user_id=user.id, attempt_id=None, mode="drill", item_id=item.id, level=item.level,
            section=LISTENING_DB if heard else item.section, b=item.b, choice=choice, correct=correct, created_at=now,
        )
    )
    db.commit()
    word = None if heard else _word(db, item)
    return {
        "script": list(item.script) if heard else None,
        "correct": correct,
        "answer": item.answer,
        "explanation_fr": _explanation(item, lang),
        "word": (
            {"slug": word.slug, "jp": word.jp, "reading": word.reading,
             "meaning_fr": pick(word.meaning_fr, word.meaning_en, lang)}
            if word else None
        ),
        "can_add": bool(word) and not correct and not _has_meaning_card(db, user, word),
    }


def add_word(db: Session, user: User, item_id: str, now: datetime) -> dict:
    """The word an item tests joins the reviews, like a word kept at the end of a story."""
    item = bank_by_id().get(item_id)
    word = _word(db, item) if item else None
    if word is None:
        raise HTTPException(status_code=404, detail="No Akane word for this item")
    if _has_meaning_card(db, user, word):
        return {"added": False}
    db.add(srs.new_card(user.id, word.id, story_word_due(now, 0), kind=srs.MEANING))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()  # a concurrent request added it
        return {"added": False}
    return {"added": True}

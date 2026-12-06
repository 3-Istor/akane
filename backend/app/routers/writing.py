from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.writing import (AttemptIn, ExpressionsOut, KanjiPathOut, MissesOut, ReviewIn, ReviewOut, SentencesOut,
                                 SlotCloseIn, TodayOut, WordsOut)
from app.security import current_user
from app.services import writing as service
from app.services import writing_path as path
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api/writing", tags=["writing"])


@router.get("/sentences", response_model=SentencesOut)
def get_sentences(
    story: str | None = None,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(get_lang),
    now: datetime = Depends(get_now),
):
    service.require_flag(user)
    return service.sentences(db, user, lang, story, now)


@router.get("/words", response_model=WordsOut)
def get_words(
    kanji: str | None = None,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(get_lang),
    now: datetime = Depends(get_now),
):
    service.require_flag(user)
    return service.words(db, user, lang, service.parse_kanji(kanji), now)


@router.post("/attempts", response_model=MissesOut)
def post_attempt(
    body: AttemptIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(get_lang),
    now: datetime = Depends(get_now),
):
    service.require_flag(user)
    service.record(db, user, body, now)
    return service.misses(db, user, lang)


@router.post("/reviews", response_model=ReviewOut)
def post_review(
    body: ReviewIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    """Écrire, pas à pas: the learner's own rating of a written item after its last step (FSRS, its own card)."""
    service.require_flag(user)
    return service.review(db, user, body, now)


@router.get("/misses", response_model=MissesOut)
def get_misses(user: User = Depends(current_user), db: Session = Depends(get_db), lang: str = Depends(get_lang)):
    service.require_flag(user)
    return service.misses(db, user, lang)


# Écrire, le parcours (docs/superpowers/specs/2026-12-06-ecrire-parcours-design.md).


@router.get("/today", response_model=TodayOut)
def get_today(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(get_lang),
    now: datetime = Depends(get_now),
):
    """The day's writing slot: the handwriting cards due, then a few new items of the path (kanji, an expression, a
    sentence), with the learner's budget in minutes (the session offers it; Pratiquer replays it)."""
    service.require_flag(user)
    return path.today(db, user, lang, now)


@router.post("/today/close", status_code=204)
def post_today_close(
    body: SlotCloseIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    """The session's slot is over for this Paris day (put off, "Pas ici", stopped, written to the end, budget spent):
    no device offers it again today in the session. Kept as a server event `writing_slot_close`."""
    service.require_flag(user)
    path.close_slot(db, user, body.action, now)


@router.get("/kanji", response_model=KanjiPathOut)
def get_kanji(
    char: str | None = None,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(get_lang),
    now: datetime = Depends(get_now),
):
    """Kanji un par un: the kanji due, then the next ones of the path (simple to complex); `char`: that kanji alone."""
    service.require_flag(user)
    return path.kanji_path(db, user, lang, now, char)


@router.get("/expressions", response_model=ExpressionsOut)
def get_expressions(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(get_lang),
    now: datetime = Depends(get_now),
):
    """Everyday expressions and onomatopoeia: those due, then new ones, then the others."""
    service.require_flag(user)
    return path.expressions(db, user, lang, now)

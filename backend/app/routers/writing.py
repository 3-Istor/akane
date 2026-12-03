from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.writing import AttemptIn, MissesOut, ReviewIn, ReviewOut, SentencesOut, WordsOut
from app.security import current_user
from app.services import writing as service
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

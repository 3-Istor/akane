from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.jlpt import (
    AddWordIn,
    AddWordOut,
    AnswerIn,
    DrillAnswerOut,
    DrillOut,
    DrillSection,
    OverviewOut,
    TestOut,
)
from app.security import current_user
from app.services import jlpt as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api/jlpt", tags=["jlpt"])


@router.get("", response_model=OverviewOut)
def get_overview(user: User = Depends(current_user), db: Session = Depends(get_db), now: datetime = Depends(get_now)):
    return service.overview(db, user, now)


@router.post("/tests", response_model=TestOut)
def start_test(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    return service.start_test(db, user, now, lang)


@router.get("/tests/{attempt_id}", response_model=TestOut)
def get_test(
    attempt_id: int, user: User = Depends(current_user), db: Session = Depends(get_db), lang: str = Depends(get_lang)
):
    return service.get_test(db, user, attempt_id, lang)


@router.post("/tests/{attempt_id}/answer", response_model=TestOut)
def answer_test(
    attempt_id: int,
    body: AnswerIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    return service.answer_test(db, user, attempt_id, body.item_id, body.choice, now, lang)


@router.get("/drill", response_model=DrillOut)
def get_drill(
    section: DrillSection | None = Query(default=None),
    audio: str | None = Query(default=None, max_length=2000),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    """audio (listening only): comma-separated ids of the items whose audio the app found; others are left out."""
    have = {a for a in audio.split(",") if a} if audio is not None else None
    return service.drill(db, user, section, now, have)


@router.post("/drill/answer", response_model=DrillAnswerOut)
def drill_answer(
    body: AnswerIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    return service.drill_answer(db, user, body.item_id, body.choice, now, lang)


@router.post("/drill/add-word", response_model=AddWordOut)
def add_word(
    body: AddWordIn, user: User = Depends(current_user), db: Session = Depends(get_db), now: datetime = Depends(get_now)
):
    return service.add_word(db, user, body.item_id, now)

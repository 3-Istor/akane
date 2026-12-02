from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.kon import KonLessonIn, KonLessonOut, KonMistakeOut
from app.security import current_user
from app.services import kon as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api/kon", tags=["kon"])


@router.get("/mistake", response_model=KonMistakeOut)
def get_mistake(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    """One of the learner's own recent mistakes for Kon to make, or null (none, done today, or switched off)."""
    return KonMistakeOut(mistake=service.pick_mistake(db, user, now, lang))


@router.post("/lessons", response_model=KonLessonOut)
def post_lesson(
    body: KonLessonIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    out = service.correct(db, user, body.answer_id, body.typed, body.via, now)
    if out is None:
        raise HTTPException(status_code=404, detail="Answer not found")
    return out

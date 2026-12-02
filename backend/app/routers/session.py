from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.learning import ReviewIn, ReviewOut, SessionOut, WeekOut
from app.security import current_user
from app.services import session as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api", tags=["session"])


@router.post("/session/start", response_model=SessionOut)
def start(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    return service.start_session(db, user, now, lang)


@router.post("/reviews", response_model=ReviewOut)
def post_review(
    body: ReviewIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    try:
        out = service.review(db, user, body.card_id, body.rating, body.duration_ms, now, body.typed, lang)
    except service.TypedOnMeaningCard:
        raise HTTPException(status_code=422, detail="Typed answers are for reading cards only")
    if out is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return out


@router.post("/session/complete", response_model=WeekOut)
def complete(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    return service.complete_session(db, user, now, lang)

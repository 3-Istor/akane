from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.learning import PitfallsOut, ReviewNowIn, ReviewNowOut
from app.security import current_user
from app.services import pitfalls as service
from app.services.clock import get_now

router = APIRouter(prefix="/api/pitfalls", tags=["pitfalls"])


@router.get("", response_model=PitfallsOut)
def get_pitfalls(user: User = Depends(current_user), db: Session = Depends(get_db), now: datetime = Depends(get_now)):
    return service.pitfalls(db, user, now)


@router.post("/review-now", response_model=ReviewNowOut)
def review_now(
    body: ReviewNowIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    return ReviewNowOut(updated=service.review_now(db, user, body.item_slugs, now))

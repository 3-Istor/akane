from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.learning import PlacementIn, PlacementOut, PlacementResult
from app.security import current_user
from app.services import achievements
from app.services import placement as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api/placement", tags=["placement"])


@router.get("", response_model=PlacementOut)
def get_placement(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return PlacementOut(items=service.placement_items(db, user))


@router.post("", response_model=PlacementResult)
def post_placement(
    body: PlacementIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    known, recognized = service.submit_placement(db, user, body.known, now, body.recognized)
    unlocked = achievements.unlock(db, user, now, achievements.ON_PLACEMENT, lang=lang)
    return PlacementResult(known_count=known, recognized_count=recognized, unlocked=unlocked)

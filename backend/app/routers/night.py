from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.night import NightPlanStatus
from app.security import current_user
from app.services import night as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api", tags=["night"])


@router.get("/night-plan", response_model=NightPlanStatus)
def get_night_plan(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    """Whether Kon prepares this learner's session at night, and today's plan if there is one."""
    return service.status(db, user, now, lang)

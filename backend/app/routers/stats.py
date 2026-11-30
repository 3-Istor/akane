from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.learning import StatsOut
from app.security import current_user
from app.services import stats as service
from app.services.clock import get_now

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("", response_model=StatsOut)
def get_stats(user: User = Depends(current_user), db: Session = Depends(get_db), now: datetime = Depends(get_now)):
    return service.stats(db, user, now)

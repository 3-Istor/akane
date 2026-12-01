from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.profile import AchievementOut, ProfileIn, ProfileOut
from app.security import current_user
from app.services import achievements
from app.services import profile as service
from app.services.clock import get_now

router = APIRouter(prefix="/api", tags=["profile"])


@router.get("/profile", response_model=ProfileOut)
def get_profile(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return service.get_profile(db, user)


@router.put("/profile", response_model=ProfileOut)
def put_profile(
    body: ProfileIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    try:
        return service.save_profile(db, user, body, now)
    except service.CosmeticRefused as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.get("/achievements", response_model=list[AchievementOut])
def list_achievements(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return achievements.list_achievements(db, user)

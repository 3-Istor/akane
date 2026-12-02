from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.profile import AchievementsOut, ProfileIn, ProfileOut
from app.security import current_user
from app.services import achievements
from app.services import profile as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api", tags=["profile"])


@router.get("/profile", response_model=ProfileOut)
def get_profile(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    # Catch up on past progress so cosmetics are already unlocked when the profile opens, and
    # say what fell so the browser can show it once.
    unlocked = achievements.unlock(db, user, now, achievements.ON_CATCH_UP, lang=lang)
    out = service.get_profile(db, user, lang)
    out.unlocked = unlocked
    return out


@router.put("/profile", response_model=ProfileOut)
def put_profile(
    body: ProfileIn,
    request: Request,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    # Same catch-up as GET: a cosmetic earned by past progress can be chosen at once.
    achievements.unlock(db, user, now, achievements.ON_CATCH_UP)
    try:
        return service.save_profile(db, user, body, now, request.headers.get("accept-language"))
    except service.CosmeticRefused as e:
        raise HTTPException(status_code=422, detail=str(e))
    except service.ProfileConflict:
        raise HTTPException(status_code=409, detail="Conflict, retry")


@router.get("/achievements", response_model=AchievementsOut)
def list_achievements(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    # Catch up on past progress (moments need a session completion, so never here).
    unlocked = achievements.unlock(db, user, now, achievements.ON_CATCH_UP, lang=lang)
    return AchievementsOut(achievements=achievements.list_achievements(db, user, lang), unlocked=unlocked)

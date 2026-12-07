from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.feature_usage import FeaturesOut
from app.schemas.learning import LevelIn, LevelOfferIn, MeOut, SettingsIn
from app.security import current_user
from app.services import feature_usage, kana_path, users
from app.services.clock import get_now

router = APIRouter(prefix="/api/me", tags=["me"])


def _me(user: User, db: Session | None = None) -> MeOut:
    return users.me_out(user, db)


@router.get("", response_model=MeOut)
def get_me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _me(user, db)


@router.put("/level", response_model=MeOut)
def put_level(body: LevelIn, user: User = Depends(current_user), db: Session = Depends(get_db),
              now: datetime = Depends(get_now)):
    """"Où en es-tu ?": answered once, by a new account or one that accepted the offer (409 otherwise)."""
    try:
        kana_path.set_level(db, user, body.level, now)
    except kana_path.LevelRefused:
        raise HTTPException(status_code=409, detail="The level was already given")
    return _me(user, db)


@router.post("/level-offer", response_model=MeOut)
def post_level_offer(body: LevelOfferIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The gentle offer to an existing account with little history: accept (the onboarding and a placement redo,
    keeping every card) or dismiss (never shown again). 409 when it is not offered."""
    try:
        kana_path.answer_offer(db, user, body.action)
    except kana_path.LevelRefused:
        raise HTTPException(status_code=409, detail="No level offer for this account")
    return _me(user, db)


@router.patch("/settings", response_model=MeOut)
def update_settings(body: SettingsIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if body.new_per_day is not None:
        user.new_per_day = body.new_per_day
    if body.reading_per_day is not None:
        user.reading_per_day = body.reading_per_day
    if body.flags is not None:
        user.flags = {**(user.flags or {}), **body.flags}
    if body.sound_effects is not None:
        user.sound_effects = body.sound_effects
    if body.session_due_cap is not None:
        user.session_due_cap = body.session_due_cap
    if body.writing_minutes is not None:
        user.writing_minutes = body.writing_minutes
    db.commit()
    return _me(user, db)


@router.get("/features", response_model=FeaturesOut)
def get_features(
    days: int = Query(30, ge=1, le=feature_usage.WINDOW_MAX),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    """Mes fonctions: the caller's own features, most used first, never used last (from their own data only)."""
    return feature_usage.summary(db, user, now, days)

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.learning import MeOut, SettingsIn
from app.security import current_user
from app.services import users

router = APIRouter(prefix="/api/me", tags=["me"])


def _me(user: User) -> MeOut:
    return users.me_out(user)


@router.get("", response_model=MeOut)
def get_me(user: User = Depends(current_user)):
    return _me(user)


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
    return _me(user)

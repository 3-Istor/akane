from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.learning import MeOut, SettingsIn
from app.security import current_user
from app.services import events

router = APIRouter(prefix="/api/me", tags=["me"])


def _me(user: User) -> MeOut:
    return MeOut(
        display_name=user.display_name,
        new_per_day=user.new_per_day,
        reading_per_day=user.reading_per_day,
        placement_done=user.placement_done,
        language=user.language,
        is_admin=events.is_admin(user),
        ai_plan=bool(user.ai_plan),
        flags=events.flags_of(user),
        sound_effects=user.sound_effects is not False,
        session_due_cap=user.session_due_cap if user.session_due_cap is not None else 60,
    )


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
    db.commit()
    return _me(user)

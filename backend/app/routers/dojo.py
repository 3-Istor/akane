from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.dojo import DojoOut, ProgressOut, RoundIn
from app.security import current_user
from app.services import dojo as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api/dojo", tags=["dojo"])


@router.get("", response_model=DojoOut)
def get_dojo(user: User = Depends(current_user), lang: str = Depends(get_lang)):
    return service.catalogue(lang)


@router.get("/progress", response_model=ProgressOut)
def get_progress(user: User = Depends(current_user), db: Session = Depends(get_db), now: datetime = Depends(get_now)):
    return service.progress(db, user, now)


@router.post("/rounds", response_model=ProgressOut)
def post_round(
    body: RoundIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    service.require_flag(user)
    service.record(db, user, body.trials, now)
    return service.progress(db, user, now)

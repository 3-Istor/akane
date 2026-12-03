from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.twins import TwinListOut, TwinResultOut, TwinRoundIn, TwinRoundOut, TwinTodayOut
from app.security import current_user
from app.services import twins as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api/twins", tags=["twins"])


def _switched_on(user: User) -> None:
    if not service.is_on(user):
        raise HTTPException(status_code=403, detail="Les jumeaux are switched off in the Labo")


@router.get("/today", response_model=TwinTodayOut)
def get_today(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    """The session's twin round, or null (switched off, played today, or no group ready and due)."""
    return TwinTodayOut(round=service.today(db, user, now, lang))


@router.get("", response_model=TwinListOut)
def list_groups(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    _switched_on(user)
    return service.list_groups(db, user, now, lang)


@router.post("/rounds", response_model=TwinResultOut)
def post_round(
    body: TwinRoundIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    _switched_on(user)
    try:
        return service.record(db, user, body.key, body.source, [a.model_dump() for a in body.answers], now)
    except service.NotFound:
        raise HTTPException(status_code=404, detail="Group not found")
    except service.NotReady:
        raise HTTPException(status_code=409, detail="Every word of the group must be known first")
    except service.Invalid:
        raise HTTPException(status_code=422, detail="Answers must stay within the group")


@router.get("/{key}", response_model=TwinRoundOut)
def get_practice(
    key: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    """A practice round on any ready group of the learner."""
    _switched_on(user)
    try:
        return service.practice(db, user, key, now, lang)
    except service.NotFound:
        raise HTTPException(status_code=404, detail="Group not found")
    except service.NotReady:
        raise HTTPException(status_code=409, detail="Every word of the group must be known first")

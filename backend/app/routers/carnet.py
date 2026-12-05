from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.carnet import CarnetOut, DisagreeIn, DisagreeOut, ExtraAnswerIn, ExtraAnswerOut, ExtraOut
from app.security import current_user
from app.services import carnet, kon_extra
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api", tags=["carnet"])


@router.get("/carnet", response_model=CarnetOut)
def get_carnet(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    """Le carnet de Kon: what the night agent noticed (numbers counted by the server), today's plan, yesterday's
    outcome, what Kon cannot know, 14 days of history. 403 when the switch kon_notebook is off."""
    try:
        return carnet.view(db, user, now, lang)
    except carnet.SwitchedOff:
        raise HTTPException(status_code=403, detail="Le carnet de Kon is switched off in the Labo")


@router.post("/carnet/disagree", response_model=DisagreeOut)
def post_disagree(
    body: DisagreeIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    """"Ça ne me parle pas" on one finding (kept once, for the weekly review of the instructions)."""
    try:
        return carnet.disagree(db, user, body.day, body.index, now)
    except carnet.SwitchedOff:
        raise HTTPException(status_code=403, detail="Le carnet de Kon is switched off in the Labo")
    except carnet.UnknownFinding:
        raise HTTPException(status_code=404, detail="No such finding in your last 14 days")


@router.get("/kon-extra", response_model=ExtraOut)
def get_extra(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    """Le petit plus de Kon: 8 to 12 items on the plan's words once the day's session is done, or why not.
    403 when the switch kon_extra (or night_plan) is off."""
    try:
        return kon_extra.build(db, user, now, lang)
    except kon_extra.SwitchedOff:
        raise HTTPException(status_code=403, detail="Le petit plus de Kon is switched off in the Labo")


@router.post("/kon-extra/answers", response_model=ExtraAnswerOut)
def post_extra_answer(
    body: ExtraAnswerIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    """Judge one answer, kept as an event: no review, no card moved."""
    try:
        return kon_extra.answer(db, user, body.key, body.answer, now, lang)
    except kon_extra.SwitchedOff:
        raise HTTPException(status_code=403, detail="Le petit plus de Kon is switched off in the Labo")
    except kon_extra.UnknownItem:
        raise HTTPException(status_code=404, detail="Not an item of today's petit plus")
    except kon_extra.TooMany:
        raise HTTPException(status_code=429, detail="Enough for today")

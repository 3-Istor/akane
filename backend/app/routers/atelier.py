from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.atelier import (
    AtelierCheckIn, AtelierCheckOut, AtelierLaterIn, AtelierStoryIn, AtelierStoryOut, AtelierOut, AtelierResultOut, AtelierRound, AtelierRoundIn,
    AtelierTodayOut,
)
from app.security import current_user
from app.services import atelier as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api/atelier", tags=["atelier"])


def _switched_on(user: User) -> None:
    if not service.is_on(user):
        raise HTTPException(status_code=403, detail="L'atelier des composants is switched off in the Labo")


@router.get("/today", response_model=AtelierTodayOut, response_model_by_alias=True)
def get_today(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    """The session's lesson or review round, or null (switched off, played or put off today, nothing left)."""
    return AtelierTodayOut(round=service.today(db, user, now, lang))


@router.get("", response_model=AtelierOut, response_model_by_alias=True)
def get_overview(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    _switched_on(user)
    return service.overview(db, user, now, lang)


@router.post("/check", response_model=AtelierCheckOut)
def post_check(
    body: AtelierCheckIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(get_lang),
):
    """One answer judged, nothing saved: right or not, the right option and why."""
    _switched_on(user)
    try:
        return service.check(db, user, body.component, body.seed, body.kind, body.id, body.choice, lang)
    except service.NotFound:
        raise HTTPException(status_code=404, detail="Component not in the workshop")
    except service.Invalid:
        raise HTTPException(status_code=422, detail="Unknown question or option")


@router.post("/rounds", response_model=AtelierResultOut)
def post_round(
    body: AtelierRoundIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    _switched_on(user)
    try:
        return service.record(db, user, body.component, body.seed, body.kind, body.source,
                              [a.model_dump() for a in body.answers], now, lang)
    except service.NotFound:
        raise HTTPException(status_code=404, detail="Component not in the workshop")
    except service.Invalid:
        raise HTTPException(status_code=422, detail="Every question once, with one of its options")


@router.post("/later", status_code=204)
def post_later(
    body: AtelierLaterIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    """"Pas aujourd'hui" in the session: the workshop waits until tomorrow there."""
    _switched_on(user)
    try:
        service.later(db, user, body.component, now)
    except service.NotFound:
        raise HTTPException(status_code=404, detail="Component not in the workshop")


@router.put("/stories/{kanji}", response_model=AtelierStoryOut)
def put_story(
    kanji: str,
    body: AtelierStoryIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    """The learner's own story for a kanji, shown instead of Akane's; an empty text removes it. Private."""
    _switched_on(user)
    try:
        return AtelierStoryOut(kanji=kanji, own_story=service.save_story(db, user, kanji, body.text, now))
    except service.NotFound:
        raise HTTPException(status_code=404, detail="Not a kanji of the workshop")
    except service.Invalid:
        raise HTTPException(status_code=422, detail="200 characters at most")


@router.get("/{component}", response_model=AtelierRound, response_model_by_alias=True)
def get_round(
    component: str,
    kind: str | None = Query(default=None, pattern="^(lesson|review)$"),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    """A lesson (never learned, or ?kind=lesson to see it again) or a review round, on demand."""
    _switched_on(user)
    try:
        if kind is None:
            kind = "review" if service.is_learned(db, user, component) else "lesson"
        return service.build_round(db, user, component, kind, now, lang)
    except service.NotFound:
        raise HTTPException(status_code=404, detail="Component not in the workshop")

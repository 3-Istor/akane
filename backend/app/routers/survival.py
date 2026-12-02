from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.survival import AddWordsIn, AddWordsOut, LogEntry, LogIn, LogOut, SurvivalOut
from app.security import current_user
from app.services import survival as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api/survival", tags=["survival"])


@router.get("", response_model=SurvivalOut)
def get_pack(user: User = Depends(current_user), db: Session = Depends(get_db), lang: str = Depends(get_lang)):
    return service.overview(db, user, lang)


@router.post("/words", response_model=AddWordsOut)
def post_words(
    body: AddWordsIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    """Add pack words to the reviews, three a day from tomorrow; words of no pack are ignored."""
    try:
        return AddWordsOut(added=service.add_words(db, user, body.slugs, now))
    except service.SwitchedOff:
        raise HTTPException(status_code=409, detail="Survival is switched off in the Labo")


@router.get("/log", response_model=LogOut)
def get_log(user: User = Depends(current_user), db: Session = Depends(get_db), lang: str = Depends(get_lang)):
    """The learner's own expedition log (private: never anyone else's)."""
    return LogOut(entries=service.log(db, user, lang))


@router.post("/log", response_model=LogEntry, status_code=201)
def post_log(
    body: LogIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    try:
        return service.add_entry(db, user, body.words, body.note, now, lang)
    except service.SwitchedOff:
        raise HTTPException(status_code=409, detail="Survival is switched off in the Labo")


@router.delete("/log/{entry_id}", status_code=204)
def delete_log(entry_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not service.delete_entry(db, user, entry_id):
        raise HTTPException(status_code=404, detail="Entry not found")
    return Response(status_code=204)

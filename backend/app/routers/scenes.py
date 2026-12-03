from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.scenes import ClaudeOut, RatingIn, RatingOut, SceneOut, ScenesOut
from app.security import current_user
from app.services import scenes as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api/scenes", tags=["scenes"])


@router.get("", response_model=ScenesOut)
def get_scenes(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    return service.overview(db, user, now, lang)


@router.get("/{slug}", response_model=SceneOut)
def get_scene(slug: str, user: User = Depends(current_user), db: Session = Depends(get_db),
              lang: str = Depends(get_lang)):
    try:
        return service.detail(db, user, slug, lang)
    except service.NotFound:
        raise HTTPException(status_code=404, detail="Scene not found")


@router.post("/{slug}/ratings", response_model=RatingOut)
def post_rating(
    slug: str,
    body: RatingIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    """The learner's own rating of a task: no FSRS change, the last one per task is kept."""
    try:
        return service.rate(db, user, slug, body.task, body.rating, body.correct, body.mode, now)
    except service.SwitchedOff:
        raise HTTPException(status_code=409, detail="Speaking is switched off in the Labo")
    except service.NotFound:
        raise HTTPException(status_code=404, detail="Scene or task not found")


@router.get("/{slug}/claude", response_model=ClaudeOut)
def get_claude(slug: str, user: User = Depends(current_user), db: Session = Depends(get_db),
               lang: str = Depends(get_lang)):
    """The role-play text and the links that open it in the learner's own Claude: the app calls no AI."""
    try:
        return service.prompt_for(db, user, slug, lang)
    except service.NotFound:
        raise HTTPException(status_code=404, detail="Scene not found")

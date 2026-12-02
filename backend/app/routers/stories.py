from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.learning import FinishIn, FinishOut, StoryFull, StoryListItem
from app.security import current_user
from app.services import placement as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api/stories", tags=["stories"])


@router.get("", response_model=list[StoryListItem])
def list_stories(user: User = Depends(current_user), db: Session = Depends(get_db), lang: str = Depends(get_lang)):
    return service.list_stories(db, user, lang)


@router.get("/{slug}", response_model=StoryFull)
def get_story(
    slug: str, user: User = Depends(current_user), db: Session = Depends(get_db), lang: str = Depends(get_lang)
):
    story = service.get_story(db, user, slug, lang)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    return story


@router.post("/{slug}/finish", response_model=FinishOut)
def finish(
    slug: str,
    body: FinishIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    out = service.finish_story(db, user, slug, body.add_words, now, body.word_slugs, lang)
    if out is None:
        raise HTTPException(status_code=404, detail="Story not found")
    return out

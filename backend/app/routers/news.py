from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.news import NewsOut, NewsSeenOut
from app.security import current_user
from app.services import news as service
from app.services.language import get_lang

router = APIRouter(prefix="/api/news", tags=["news"])


@router.get("", response_model=NewsOut)
def get_news(user: User = Depends(current_user), lang: str = Depends(get_lang)):
    """Les nouveautés, newest first, each with `new` when this learner has not seen it yet."""
    return service.listing(user, lang)


@router.post("/seen", response_model=NewsSeenOut)
def mark_seen(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The screen was opened: every entry is seen, on every device."""
    return {"unseen": service.mark_seen(db, user)}

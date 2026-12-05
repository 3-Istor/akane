from datetime import datetime

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.home import HomeOut
from app.security import current_user
from app.services import home as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api", tags=["home"])


@router.get("/home", response_model=HomeOut)
def get_home(
    response: Response,
    placement_later: bool = False,
    dojo_audio: bool = False,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    """Everything Home shows on its first load. `placement_later`: the learner put the placement test off on this
    device (the session starts anyway); `dojo_audio`: the app last found the ear dojo's voices, which only the
    browser can see. Like POST /api/session/start, it creates today's new cards once."""
    response.headers["Cache-Control"] = "no-store"
    return service.home(db, user, now, lang, placement_later=placement_later, dojo_audio=dojo_audio)

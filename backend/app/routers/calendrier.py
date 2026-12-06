from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException

from app.models import User
from app.schemas.calendrier import CalendarOut, SheetOut
from app.security import current_user
from app.services import calendrier as service
from app.services import days
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api", tags=["calendar"])


@router.get("/calendar", response_model=CalendarOut | None)
def get_calendar(user: User = Depends(current_user), now: datetime = Depends(get_now), lang: str = Depends(get_lang)):
    """The sekki, kō and event of the Paris day, as GET /api/home carries them; null outside the stored years."""
    return service.today(user, now, lang)


@router.get("/calendar/{key}", response_model=SheetOut)
def get_sheet(key: str, user: User = Depends(current_user), now: datetime = Depends(get_now),
              lang: str = Depends(get_lang)):
    """The "?" sheet of an event (`shogatsu`, `tsukimi`...) or of the almanac (`almanac`: the sekki and kō)."""
    out = service.sheet(key, days.today(now), lang)
    if out is None:
        raise HTTPException(status_code=404, detail="Unknown calendar entry")
    return out

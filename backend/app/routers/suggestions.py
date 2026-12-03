from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.suggestions import SuggestionsOut
from app.security import current_user
from app.services import suggestions as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api/suggestions", tags=["suggestions"])


@router.get("", response_model=SuggestionsOut)
def get_suggestions(
    dojo_audio: bool = False,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    """Et maintenant ?: at most three suggestions once the day's session is done. `dojo_audio`: the app found the
    ear dojo's voices (/audio/dojo/index.json), which only the browser can see."""
    return service.suggest(db, user, now, lang, dojo_audio=dojo_audio)


@router.post("/{suggestion}/dismiss", status_code=204)
def dismiss(
    suggestion: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    """"Pas aujourd'hui": the suggestion stays away today and tomorrow."""
    try:
        service.dismiss(db, user, suggestion, now)
    except service.UnknownSuggestion:
        raise HTTPException(status_code=404, detail="No such suggestion")
    return Response(status_code=204)

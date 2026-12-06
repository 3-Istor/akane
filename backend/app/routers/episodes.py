"""Les épisodes (Labo flag `episodes`): 403 when switched off; a new episode is begun once the day's session is done
and in its turn (409 otherwise), a begun one is replayed whenever. Design:
docs/superpowers/specs/2026-12-06-episodes-design.md."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.episodes import ChoiceIn
from app.security import current_user
from app.services import episodes as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api/episodes", tags=["episodes"])


def _http(error: Exception) -> HTTPException:
    if isinstance(error, service.SwitchedOff):
        return HTTPException(status_code=403, detail="The episodes are switched off in the Labo")
    if isinstance(error, service.NotFound):
        return HTTPException(status_code=404, detail="Not found")
    if isinstance(error, service.NotYet):
        return HTTPException(status_code=409, detail=f"Not yet: {error}")
    if isinstance(error, ValueError):
        return HTTPException(status_code=422, detail=str(error))
    raise error


ERRORS = (service.SwitchedOff, service.NotFound, service.NotYet, ValueError)


@router.get("")
def list_episodes(user: User = Depends(current_user), db: Session = Depends(get_db), now: datetime = Depends(get_now),
                  lang: str = Depends(get_lang)):
    try:
        return service.listing(db, user, now, lang)
    except ERRORS as e:
        raise _http(e)


@router.get("/{episode_id}")
def get_episode(episode_id: str, user: User = Depends(current_user), db: Session = Depends(get_db),
                now: datetime = Depends(get_now), lang: str = Depends(get_lang)):
    try:
        return service.episode(db, user, now, episode_id, lang)
    except ERRORS as e:
        raise _http(e)


@router.post("/{episode_id}/start")
def start(episode_id: str, user: User = Depends(current_user), db: Session = Depends(get_db),
          now: datetime = Depends(get_now)):
    try:
        return service.start(db, user, now, episode_id)
    except ERRORS as e:
        raise _http(e)


@router.post("/{episode_id}/choices/{beat_id}")
def choose(episode_id: str, beat_id: str, body: ChoiceIn, user: User = Depends(current_user),
           db: Session = Depends(get_db), now: datetime = Depends(get_now), lang: str = Depends(get_lang)):
    try:
        return service.choose(db, user, now, episode_id, beat_id, body.answer, body.attempt, lang)
    except ERRORS as e:
        raise _http(e)


@router.post("/{episode_id}/finish")
def finish(episode_id: str, user: User = Depends(current_user), db: Session = Depends(get_db),
           now: datetime = Depends(get_now)):
    try:
        return service.finish(db, user, now, episode_id)
    except ERRORS as e:
        raise _http(e)

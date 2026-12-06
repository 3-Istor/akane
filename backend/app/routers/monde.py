"""Le monde d'Akane (Labo flag `monde`): 403 when switched off, 409 for every action until the day's session is
done (GET /api/monde then answers `locked: true`). Design: docs/superpowers/specs/2026-12-05-monde.md."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.monde import (DebugItemIn, EmoteIn, HouseIn, PositionIn, PositionOut, SecretIn, StepIn, StepOut,
                               WordsIn, WorldSettingsIn, WorldSettingsOut)
from app.security import current_user
from app.services import monde as service
from app.services import monde_secrets, presence
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api/monde", tags=["monde"])


def _http(error: Exception) -> HTTPException:
    if isinstance(error, service.SwitchedOff):
        return HTTPException(status_code=403, detail="The world is switched off in the Labo")
    if isinstance(error, service.Locked):
        return HTTPException(status_code=409, detail="The village opens once today's session is done")
    if isinstance(error, service.NotFound):
        return HTTPException(status_code=404, detail="Not found")
    if isinstance(error, service.NotYet):
        return HTTPException(status_code=409, detail=str(error) or "An earlier step comes first")
    if isinstance(error, service.TooSoon):
        return HTTPException(status_code=429, detail="Positions are saved at most once a second")
    if isinstance(error, service.TooMany):
        return HTTPException(status_code=429, detail="Too many in a minute: wait a moment")
    if isinstance(error, service.Invalid):
        return HTTPException(status_code=422, detail=str(error))
    raise error


ERRORS = (service.SwitchedOff, service.Locked, service.NotFound, service.NotYet, service.TooSoon, service.TooMany,
          service.Invalid)


@router.get("")
def get_state(user: User = Depends(current_user), db: Session = Depends(get_db), now: datetime = Depends(get_now),
              lang: str = Depends(get_lang)):
    try:
        return service.state(db, user, now, lang)
    except ERRORS as e:
        raise _http(e)


@router.get("/content")
def get_content(user: User = Depends(current_user), db: Session = Depends(get_db), now: datetime = Depends(get_now),
                lang: str = Depends(get_lang)):
    try:
        return service.content_out(db, user, now, lang)
    except ERRORS as e:
        raise _http(e)


@router.put("/position", response_model=PositionOut)
def put_position(body: PositionIn, user: User = Depends(current_user), db: Session = Depends(get_db),
                 now: datetime = Depends(get_now)):
    try:
        return service.save_position(db, user, now, body.zone, body.x, body.y, body.facing)
    except ERRORS as e:
        raise _http(e)


@router.post("/quests/{quest_id}/steps/{step_id}", response_model=StepOut)
def post_step(quest_id: str, step_id: str, body: StepIn, user: User = Depends(current_user),
              db: Session = Depends(get_db), now: datetime = Depends(get_now), lang: str = Depends(get_lang)):
    try:
        return service.answer_step(db, user, now, quest_id, step_id, body.answer, lang)
    except ERRORS as e:
        raise _http(e)


@router.put("/house")
def put_house(body: HouseIn, user: User = Depends(current_user), db: Session = Depends(get_db),
              now: datetime = Depends(get_now)):
    try:
        return service.save_house(db, user, now, [p.model_dump() for p in body.pieces])
    except ERRORS as e:
        raise _http(e)


@router.get("/presence")
def get_presence(zone: str, user: User = Depends(current_user), db: Session = Depends(get_db),
                 now: datetime = Depends(get_now)):
    """The other travellers seen in this zone in the last 90 s (polled every 4 s while the world is on screen)."""
    try:
        return presence.travellers(db, user, now, zone)
    except ERRORS as e:
        raise _http(e)


@router.post("/emote")
def post_emote(body: EmoteIn, user: User = Depends(current_user), db: Session = Depends(get_db),
               now: datetime = Depends(get_now)):
    try:
        return presence.emote(db, user, now, body.emote)
    except ERRORS as e:
        raise _http(e)


@router.get("/settings", response_model=WorldSettingsOut)
def get_settings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        return presence.settings(db, user)
    except ERRORS as e:
        raise _http(e)


@router.patch("/settings", response_model=WorldSettingsOut)
def patch_settings(body: WorldSettingsIn, user: User = Depends(current_user), db: Session = Depends(get_db),
                   now: datetime = Depends(get_now)):
    try:
        return presence.save_settings(db, user, now, body.hidden, body.house_public)
    except ERRORS as e:
        raise _http(e)


@router.get("/houses/{owner_id}")
def get_house(owner_id: int, user: User = Depends(current_user), db: Session = Depends(get_db),
              now: datetime = Depends(get_now)):
    """A house its owner opened, read only (404 alike when closed or unknown)."""
    try:
        return presence.house_visit(db, user, now, owner_id)
    except ERRORS as e:
        raise _http(e)


@router.post("/secrets/{secret_id}")
def post_secret(secret_id: str, body: SecretIn, user: User = Depends(current_user), db: Session = Depends(get_db),
                now: datetime = Depends(get_now), lang: str = Depends(get_lang)):
    """A secret touched: {found: false} when it is not there now (Paris time, where one stands, the mist), else what
    it says and teaches; the first time, it joins Mes découvertes."""
    try:
        return monde_secrets.find(db, user, now, secret_id, body.model_dump(), lang)
    except ERRORS as e:
        raise _http(e)


@router.post("/words")
def post_words(body: WordsIn, user: User = Depends(current_user), db: Session = Depends(get_db),
               now: datetime = Depends(get_now)):
    try:
        return service.add_words(db, user, body.slugs, now)
    except ERRORS as e:
        raise _http(e)


@router.post("/debug/items")
def post_debug_item(body: DebugItemIn, user: User = Depends(current_user), db: Session = Depends(get_db),
                    now: datetime = Depends(get_now)):
    try:
        return service.debug_give(db, user, now, body.item)
    except ERRORS as e:
        raise _http(e)

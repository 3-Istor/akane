"""The village, la place and the idea box. Every route needs a signed-in user; admin-only
actions check ADMIN_USER_IDS (services/events.is_admin)."""
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.village import (
    IdeaIn, IdeaOut, IdeasOut, IdeaStatusIn, MessageIn, MessageOut, PlaceOut, ReactionIn, ReactionsOut, VillageOut,
    VillagerOut,
)
from app.security import current_user
from app.services import ideas, place
from app.services import village as service
from app.services.clock import get_now
from app.services.events import is_admin
from app.services.language import get_lang

router = APIRouter(prefix="/api", tags=["village"])

# Ids fit a PostgreSQL integer: a larger one is a 422, not a database error.
ID_MAX = 2**31 - 1
Id = Annotated[int, Path(ge=1, le=ID_MAX)]


def _http(error: Exception) -> HTTPException:
    if isinstance(error, service.NotFound):
        return HTTPException(status_code=404, detail="Not found")
    if isinstance(error, service.Forbidden):
        return HTTPException(status_code=403, detail="Not yours")
    if isinstance(error, service.RateLimited):
        return HTTPException(status_code=429, detail="Too many, wait a little")
    return HTTPException(status_code=422, detail=str(error))


ERRORS = (service.NotFound, service.Forbidden, service.RateLimited, service.Invalid)


# ---------------------------------------------------------------- village


@router.get("/village", response_model=VillageOut)
def get_village(user: User = Depends(current_user), db: Session = Depends(get_db),
                now: datetime = Depends(get_now), lang: str = Depends(get_lang)):
    return service.village(db, user, now, lang)


@router.get("/village/{user_id}", response_model=VillagerOut)
def get_villager(user_id: Id, user: User = Depends(current_user), db: Session = Depends(get_db),
                 lang: str = Depends(get_lang)):
    try:
        return service.villager(db, user, user_id, lang)
    except ERRORS as e:
        raise _http(e)


@router.post("/village/reactions", response_model=ReactionsOut)
def post_reaction(body: ReactionIn, user: User = Depends(current_user), db: Session = Depends(get_db),
                  now: datetime = Depends(get_now)):
    try:
        counts = service.toggle_reaction(db, user, body.target, body.reaction, now)
    except ERRORS as e:
        raise _http(e)
    return ReactionsOut(target=body.target, reactions=counts)


# ---------------------------------------------------------------- la place


@router.get("/place", response_model=PlaceOut)
def get_place(after: int = Query(0, ge=0, le=ID_MAX), since: datetime | None = None, user: User = Depends(current_user),
              db: Session = Depends(get_db), now: datetime = Depends(get_now)):
    return place.read(db, user, is_admin(user), now, after, since)


@router.post("/place", response_model=MessageOut, status_code=201)
def post_message(body: MessageIn, user: User = Depends(current_user), db: Session = Depends(get_db),
                 now: datetime = Depends(get_now)):
    try:
        return place.post(db, user, body.body, body.sticker, now, is_admin(user))
    except ERRORS as e:
        raise _http(e)


@router.delete("/place/{message_id}", status_code=204)
def delete_message(message_id: Id, user: User = Depends(current_user), db: Session = Depends(get_db),
                   now: datetime = Depends(get_now)):
    try:
        place.remove(db, user, message_id, now, is_admin(user))
    except ERRORS as e:
        raise _http(e)
    return Response(status_code=204)


# ---------------------------------------------------------------- idea box


@router.get("/ideas", response_model=IdeasOut)
def get_ideas(user: User = Depends(current_user), db: Session = Depends(get_db)):
    admin = is_admin(user)
    return IdeasOut(ideas=ideas.list_ideas(db, user, admin), is_admin=admin)


@router.post("/ideas", response_model=IdeaOut, status_code=201)
def post_idea(body: IdeaIn, user: User = Depends(current_user), db: Session = Depends(get_db),
              now: datetime = Depends(get_now)):
    try:
        return ideas.post(db, user, body, now, is_admin(user))
    except ERRORS as e:
        raise _http(e)


@router.put("/ideas/{idea_id}/vote", response_model=IdeaOut)
def put_vote(idea_id: Id, user: User = Depends(current_user), db: Session = Depends(get_db),
             now: datetime = Depends(get_now)):
    try:
        return ideas.vote(db, user, idea_id, True, now, is_admin(user))
    except ERRORS as e:
        raise _http(e)


@router.delete("/ideas/{idea_id}/vote", response_model=IdeaOut)
def delete_vote(idea_id: Id, user: User = Depends(current_user), db: Session = Depends(get_db),
                now: datetime = Depends(get_now)):
    try:
        return ideas.vote(db, user, idea_id, False, now, is_admin(user))
    except ERRORS as e:
        raise _http(e)


@router.patch("/ideas/{idea_id}", response_model=IdeaOut)
def patch_idea(idea_id: Id, body: IdeaStatusIn, user: User = Depends(current_user), db: Session = Depends(get_db),
               now: datetime = Depends(get_now)):
    if not is_admin(user):
        raise HTTPException(status_code=403, detail="Admin only")
    try:
        return ideas.set_status(db, user, idea_id, body.status, now)
    except ERRORS as e:
        raise _http(e)


@router.delete("/ideas/{idea_id}", status_code=204)
def delete_idea(idea_id: Id, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        ideas.remove(db, user, idea_id, is_admin(user))
    except ERRORS as e:
        raise _http(e)
    return Response(status_code=204)

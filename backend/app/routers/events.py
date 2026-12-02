from datetime import datetime

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.events import EventsIn
from app.security import current_user
from app.services import events as service
from app.services.clock import get_now

router = APIRouter(prefix="/api", tags=["events"])


@router.post("/events", status_code=204)
def post_events(
    body: EventsIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    service.record(db, user, [e.model_dump() for e in body.events], now)
    return Response(status_code=204)

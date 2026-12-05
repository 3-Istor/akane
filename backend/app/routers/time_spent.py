"""Temps passé: the app sends the active time it measured; the learner reads it back (only their own)."""
from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.time_spent import TimeDay, TimeIn, TimeRecorded
from app.security import current_user
from app.services import time_spent as service
from app.services.clock import get_now

router = APIRouter(prefix="/api/time", tags=["time"])


@router.post("", response_model=TimeRecorded)
def post_time(body: TimeIn, user: User = Depends(current_user), db: Session = Depends(get_db),
              now: datetime = Depends(get_now)):
    return service.record(db, user, [e.model_dump() for e in body.entries], now)


@router.get("/today", response_model=TimeDay)
def get_today(user: User = Depends(current_user), db: Session = Depends(get_db), now: datetime = Depends(get_now)):
    return service.today(db, user, now)

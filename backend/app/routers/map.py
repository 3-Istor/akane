"""Les quartiers du sanctuaire: the learner's own map. There is no user parameter: every view is the caller's."""
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.map import FocusIn
from app.security import current_user
from app.services import map as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api/map", tags=["map"])


@router.get("")
def get_map(user: User = Depends(current_user), db: Session = Depends(get_db), now: datetime = Depends(get_now),
            lang: str = Depends(get_lang)):
    return service.map_out(db, user, now, lang)


@router.put("/focus")
def put_focus(body: FocusIn, user: User = Depends(current_user), db: Session = Depends(get_db),
              now: datetime = Depends(get_now)):
    try:
        return {"focus": service.set_focus(db, user, body.district, body.kind, now, body.tier)}
    except service.UnknownDistrict:
        raise HTTPException(status_code=404, detail="District not found")


@router.delete("/focus")
def delete_focus(kind: Literal["discover", "revive"] | None = Query(None), user: User = Depends(current_user),
                 db: Session = Depends(get_db), now: datetime = Depends(get_now)):
    return {"focus": service.clear_focus(db, user, kind, now) or None}


@router.get("/{district}")
def get_district(district: str, user: User = Depends(current_user), db: Session = Depends(get_db),
                 now: datetime = Depends(get_now), lang: str = Depends(get_lang)):
    try:
        return service.district_out(db, user, district, now, lang)
    except service.UnknownDistrict:
        raise HTTPException(status_code=404, detail="District not found")

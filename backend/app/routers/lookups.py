from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.learning import LookupIn
from app.security import current_user
from app.services import lookups as service
from app.services.clock import get_now

router = APIRouter(prefix="/api/lookups", tags=["lookups"])


@router.post("", status_code=204)
def post_lookup(
    body: LookupIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    try:
        service.record_lookup(db, user, body, now)
    except service.UnknownItem:
        raise HTTPException(status_code=422, detail="Unknown item")
    except service.UnknownStory:
        raise HTTPException(status_code=404, detail="Story not found")
    return Response(status_code=204)

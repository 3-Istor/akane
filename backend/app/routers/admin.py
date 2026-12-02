from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.events import RETENTION_DAYS, UsageOut
from app.security import current_user
from app.services import events as service
from app.services.clock import get_now

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/usage", response_model=UsageOut)
def get_usage(
    days: int = Query(30, ge=1, le=RETENTION_DAYS),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    if not service.is_admin(user):
        raise HTTPException(status_code=403, detail="Admin only")
    return service.usage(db, now, days)

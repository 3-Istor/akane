from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.events import RETENTION_DAYS, UsageOut
from app.schemas.night import AdminNightIn, AdminNightOut, AdminNightUser
from app.security import current_user
from app.services import events as service
from app.services import night
from app.services import users as users_service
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


def _admin(user: User = Depends(current_user)) -> User:
    if not service.is_admin(user):
        raise HTTPException(status_code=403, detail="Admin only")
    return user


@router.get("/night", response_model=AdminNightOut)
def get_night(_: User = Depends(_admin), db: Session = Depends(get_db), now: datetime = Depends(get_now)):
    """La boucle de nuit: who is chosen, who opted out, and the estimated tokens of the stored runs."""
    return night.admin_overview(db, now)


@router.put("/night/{user_id}", response_model=AdminNightUser)
def put_night(
    user_id: int,
    body: AdminNightIn,
    _: User = Depends(_admin),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    if night.set_selected(db, user_id, body.ai_plan) is None:
        raise HTTPException(status_code=404, detail="User not found")
    return next(u for u in night.admin_overview(db, now)["users"] if u["id"] == user_id)


@router.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: int, admin: User = Depends(_admin), db: Session = Depends(get_db)):
    """Delete an account and everything it owns (an unused duplicate). Never one's own."""
    if user_id == admin.id:
        raise HTTPException(status_code=409, detail="An admin cannot delete their own account")
    if not users_service.delete_user(db, user_id):
        raise HTTPException(status_code=404, detail="User not found")
    return Response(status_code=204)

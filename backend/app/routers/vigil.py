from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.vigil import VigilOut
from app.security import current_user
from app.services import vigil as service
from app.services.clock import get_now
from app.services.language import get_lang

router = APIRouter(prefix="/api/vigil", tags=["vigil"])


@router.get("", response_model=VigilOut)
def get_vigil(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    return service.status(db, user, now, lang)


@router.post("", response_model=VigilOut)
def post_vigil(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    lang: str = Depends(get_lang),
):
    """Tonight's vigil was gone through (no rating); its words come first tomorrow morning."""
    try:
        return service.do_vigil(db, user, now, lang)
    except service.NoVigil as reason:
        raise HTTPException(status_code=409, detail=f"No vigil now: {reason}")


@router.post("/morning", status_code=204)
def post_morning(user: User = Depends(current_user), db: Session = Depends(get_db), now: datetime = Depends(get_now)):
    if not service.wake(db, user, now):
        raise HTTPException(status_code=404, detail="No vigil to wake up from")
    return Response(status_code=204)

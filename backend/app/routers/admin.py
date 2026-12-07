from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.events import RETENTION_DAYS, UsageOut
from app.schemas.feature_usage import AdminFeaturesOut, PerfOut
from app.schemas.night import AdminNightIn, AdminNightOut, AdminNightUser, NightEvalOut, NightTracesOut
from app.security import current_user
from app.services import events as service
from app.services import days, feature_usage, night, night_traces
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


@router.get("/features", response_model=AdminFeaturesOut)
def get_features(
    days: int = Query(30, ge=1, le=feature_usage.WINDOW_MAX),
    _: User = Depends(_admin),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    """Each learner's features by days used (Mes fonctions, for every account), names as the dashboard shows them."""
    return feature_usage.admin_summary(db, now, days)


@router.get("/perf", response_model=PerfOut)
def get_perf(
    days: int = Query(7, ge=1, le=feature_usage.WINDOW_MAX),
    _: User = Depends(_admin),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    """The field measures sent by the learners' devices (event `perf`): percentiles per metric and API path."""
    return feature_usage.perf(db, now, days)


@router.get("/night", response_model=AdminNightOut)
def get_night(_: User = Depends(_admin), db: Session = Depends(get_db), now: datetime = Depends(get_now)):
    """La boucle de nuit: who is chosen, who opted out, and the estimated tokens of the stored runs."""
    return night.admin_overview(db, now)


def _since(since: date | None, now: datetime) -> date | None:
    """Traces are kept 90 days: an older `since` is refused rather than silently cut."""
    if since is not None and since < days.today(now) - timedelta(days=night_traces.RETENTION_DAYS):
        raise HTTPException(status_code=422, detail=f"since is at most {night_traces.RETENTION_DAYS} days ago")
    return since


@router.get("/night/eval", response_model=NightEvalOut)
def get_night_eval(
    since: date | None = Query(None, description="First plan day (default: 28 days ago, at most 90)"),
    _: User = Depends(_admin),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    """La boucle de nuit, evaluation: the outcome of past plans by version of the agent's instructions."""
    return night_traces.evaluation(db, now, _since(since, now))


@router.get("/night/traces", response_model=NightTracesOut)
def get_night_traces(
    since: date | None = Query(None, description="First day (default: 7 days ago, at most 90)"),
    _: User = Depends(_admin),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    """La boucle de nuit, traces for an offline review: digest served, plan saved, version, model and outcome."""
    return night_traces.export(db, now, _since(since, now))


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

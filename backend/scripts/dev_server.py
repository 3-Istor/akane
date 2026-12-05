"""Local server for looking at the screens without the company SSO.

Never used by the deployed app: it replaces the sign-in with a fixed user and
works on its own SQLite file.

    cd backend
    SQLITE_PATH=/tmp/akane-dev.db .venv/bin/python scripts/dev_server.py --seed
    # then, in frontend/: npm run dev  ->  http://localhost:3001

--seed gives the user a few days of history (cards due, solid words, typed
mistakes) so every screen has something to show.
"""
import argparse
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
os.environ.setdefault("SQLITE_PATH", "/tmp/akane-dev.db")
os.environ.setdefault("DB_TYPE", "sqlite")

import uvicorn  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.database import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models import AnswerLog, Card, DayLog, Item, User  # noqa: E402
from app.security import current_claims  # noqa: E402
from app.services import srs  # noqa: E402
from app.services.users import get_or_create_user  # noqa: E402

DEV_CLAIMS = {"sub": "dev-brian", "given_name": "Brian"}


def migrate() -> None:
    env = dict(os.environ)
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, env=env, check=True)
    subprocess.run([sys.executable, "-m", "app.content.sync"], cwd=BACKEND, env=env, check=True)


def seed() -> None:
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        user = get_or_create_user(db, DEV_CLAIMS["sub"], DEV_CLAIMS["given_name"])
        if db.scalar(select(Card.id).where(Card.user_id == user.id)):
            return
        user.placement_done = True
        items = db.scalars(select(Item).order_by(Item.freq_rank).limit(60)).all()
        for n, item in enumerate(items):
            last = now - timedelta(days=1 + n % 6)
            card = srs.new_card(user.id, item.id, last, introduced_at=last - timedelta(days=10))
            card.state, card.step, card.difficulty, card.last_review = 2, None, 5.0, last
            card.stability = 30.0 if n < 18 else 4.0
            card.verified = n < 18
            card.due = now - timedelta(hours=1) if n % 4 == 0 else now + timedelta(days=3 + n % 9)
            db.add(card)
        for d in (1, 2, 4):
            db.add(DayLog(user_id=user.id, day=(now - timedelta(days=d)).date()))
        db.flush()
        reading = srs.new_card(user.id, items[5].id, now - timedelta(days=2), kind=srs.READING)
        reading.due = now - timedelta(minutes=5)
        db.add(reading)
        db.flush()
        for h in (30, 50):
            db.add(AnswerLog(user_id=user.id, card_id=reading.id, item_id=items[5].id, kind="reading",
                             typed="?", normalized="ちがう", verdict="wrong",
                             created_at=now - timedelta(hours=h)))
        db.commit()


def session_done(now: datetime | None) -> None:
    from app.services import days

    today = days.today(now or datetime.now(timezone.utc))
    with SessionLocal() as db:
        user = get_or_create_user(db, DEV_CLAIMS["sub"], DEV_CLAIMS["given_name"])
        if not db.scalar(select(DayLog.id).where(DayLog.user_id == user.id, DayLog.day == today)):
            db.add(DayLog(user_id=user.id, day=today))
            db.commit()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", action="store_true")
    parser.add_argument("--port", type=int, default=8000)
    # A fixed clock for the API, e.g. 2026-12-02T19:30:00+00:00 to see the evening vigil.
    parser.add_argument("--now", type=datetime.fromisoformat, default=None)
    # Today's session counted as done, so the world (#/monde) opens at once.
    parser.add_argument("--session-done", action="store_true")
    args = parser.parse_args()
    migrate()
    if args.seed:
        seed()
    if args.session_done:
        session_done(args.now)
    app.dependency_overrides[current_claims] = lambda: DEV_CLAIMS
    if args.now is not None:
        from app.services.clock import get_now

        fixed = args.now if args.now.tzinfo else args.now.replace(tzinfo=timezone.utc)
        app.dependency_overrides[get_now] = lambda: fixed
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()

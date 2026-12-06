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
# --second-user: a browser carrying the cookie akane_dev_user=aiko is Aiko, a second learner (two browser contexts
# then see each other walk in the world). Any other browser stays Brian.
SECOND_CLAIMS = {"sub": "dev-aiko", "given_name": "Aiko"}
SECOND_COOKIE = "akane_dev_user"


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
        # Brian: an account from before the levels (migration 0037 backfills "kana"), whose long history keeps the
        # gentle level offer away; the seed's few days of reviews would not, so it is answered here.
        user.kana_level = "kana"
        user.level_offer = "dismissed"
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


def session_done(now: datetime | None, claims: dict = DEV_CLAIMS) -> None:
    from app.services import days

    today = days.today(now or datetime.now(timezone.utc))
    with SessionLocal() as db:
        user = get_or_create_user(db, claims["sub"], claims["given_name"])
        if not db.scalar(select(DayLog.id).where(DayLog.user_id == user.id, DayLog.day == today)):
            db.add(DayLog(user_id=user.id, day=today))
            db.commit()


def second_user(now: datetime | None) -> None:
    """Aiko: placement done, a profile of her own (another character and bandana), today's session done."""
    from app.models import Profile

    with SessionLocal() as db:
        user = get_or_create_user(db, SECOND_CLAIMS["sub"], SECOND_CLAIMS["given_name"])
        user.placement_done = True
        if db.get(Profile, user.id) is None:
            db.add(Profile(user_id=user.id, nickname="Aiko", character="mike", bandana="sakura", accessory="sensu"))
        db.commit()
    session_done(now, SECOND_CLAIMS)


def night_plan(now: datetime | None) -> None:
    """Le carnet de Kon: the fixed user chosen for the night loop, a word that resists and a confusion (with one wrong
    reading given while sure), and the night plans of yesterday and today, with findings, saved through the same
    checks as the agent's save_plan."""
    from app.models import NightPlan, ReviewLog
    from app.schemas.night import FindingIn, PlanIn
    from app.services import days, night

    now = now or datetime.now(timezone.utc)
    today = days.today(now)
    with SessionLocal() as db:
        user = get_or_create_user(db, DEV_CLAIMS["sub"], DEV_CLAIMS["given_name"])
        user.ai_plan = True
        db.commit()
        cards = db.scalars(select(Card).where(Card.user_id == user.id, Card.kind == srs.MEANING)
                           .order_by(Card.id)).all()
        if len(cards) < 30:
            print("--night-plan needs --seed", file=sys.stderr)
            return
        leech, mixed, other, golden = cards[20], cards[22], cards[23], cards[25]
        items = {i.id: i for i in db.scalars(select(Item).where(Item.id.in_([c.item_id for c in cards])))}
        if not db.scalar(select(ReviewLog.id).where(ReviewLog.card_id == leech.id)):
            for k in range(6):
                at = now - timedelta(days=12 - k)
                db.add(ReviewLog(user_id=user.id, card_id=leech.id, rating=3 if k == 0 else 1, reviewed_at=at,
                                 stability_after=1.0, due_after=at + timedelta(days=1), state_before=2))
            for k, sure in enumerate((None, True, None)):
                db.add(AnswerLog(user_id=user.id, card_id=mixed.id, item_id=mixed.item_id, kind="reading",
                                 typed=items[other.item_id].reading, normalized=items[other.item_id].reading,
                                 verdict="wrong", confident=sure, confused_with_item_id=other.item_id,
                                 created_at=now - timedelta(days=2, hours=k)))
            db.add(AnswerLog(user_id=user.id, card_id=golden.id, item_id=golden.item_id, kind="reading",
                             typed="ちがう", normalized="ちがう", verdict="wrong", confident=True,
                             created_at=now - timedelta(days=1)))
            db.commit()

        def claim(fr: str, en: str, code: str, ids: list[int]) -> FindingIn:
            return FindingIn(code=code, item_ids=ids, claim_fr=fr, claim_en=en)

        jp = items[mixed.item_id].jp
        for day, at in ((today - timedelta(days=1), now - timedelta(days=1)), (today, now)):
            if db.scalar(select(NightPlan.id).where(NightPlan.user_id == user.id, NightPlan.day == day)):
                continue
            midnight = datetime.combine(day, datetime.min.time(), tzinfo=days.PARIS) + timedelta(minutes=20)
            findings = [
                claim("Ce mot résiste encore. Je l'ai mis en tête ce matin, avant tout le reste.",
                      "This word still resists. I put it first this morning, before anything else.",
                      "leech", [leech.item_id]),
                claim(f"{jp} et son voisin se mélangent. Je te les montre côte à côte dans le petit plus.",
                      f"{jp} and its neighbour get mixed up. The little extra shows them side by side.",
                      "confused", [mixed.item_id]),
            ]
            if day == today:
                findings.append(claim("Tu étais sûr·e de toi sur celui-ci : une relecture calme suffit.",
                                      "You were sure on this one: a calm second look is enough.",
                                      "golden", [golden.item_id]))
            plan = PlanIn(
                focus_item_ids=[leech.item_id, mixed.item_id, cards[0].item_id],
                blocks=["focus_reviews", "kon_learns"],
                message_fr="Bonjour ! Ce matin, on reprend d'abord les mots qui glissent, puis ta séance comme d'habitude.",
                message_en="Good morning! First the words that slip, then your usual session.",
                rationale="dev server", findings=findings)
            night.save_plan(db, user.id, plan, midnight.astimezone(timezone.utc))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", action="store_true")
    parser.add_argument("--port", type=int, default=8000)
    # A fixed clock for the API, e.g. 2026-12-02T19:30:00+00:00 to see the evening vigil.
    parser.add_argument("--now", type=datetime.fromisoformat, default=None)
    # Today's session counted as done, so the world (#/monde) opens at once.
    parser.add_argument("--session-done", action="store_true")
    # Le carnet de Kon: the fixed user chosen for the night loop, with yesterday's and today's plans and findings.
    parser.add_argument("--night-plan", action="store_true")
    # Le monde for an author: every quest open whatever its conditions, and #/monde?give=<object> puts an object in
    # the bag (POST /api/monde/debug/items). See docs/monde/guide-auteur.md.
    parser.add_argument("--monde-debug", action="store_true")
    # A second learner, Aiko, for the browsers that carry the cookie akane_dev_user=aiko (see SECOND_CLAIMS).
    parser.add_argument("--second-user", action="store_true")
    args = parser.parse_args()
    if args.monde_debug:
        from app.services import monde as monde_service

        monde_service.DEBUG = True
    migrate()
    if args.seed:
        seed()
    if args.session_done:
        session_done(args.now)
    if args.night_plan:
        night_plan(args.now)
    if args.second_user:
        second_user(args.now)
        from fastapi import Request

        def claims(request: Request) -> dict:
            return SECOND_CLAIMS if request.cookies.get(SECOND_COOKIE) == "aiko" else DEV_CLAIMS

        app.dependency_overrides[current_claims] = claims
    else:
        app.dependency_overrides[current_claims] = lambda: DEV_CLAIMS
    if args.now is not None:
        from app.services.clock import get_now

        fixed = args.now if args.now.tzinfo else args.now.replace(tzinfo=timezone.utc)
        app.dependency_overrides[get_now] = lambda: fixed
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()

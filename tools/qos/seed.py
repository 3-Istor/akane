"""The heavy dataset of the service levels (docs/qualite-de-service.md): about three months of daily use by one
learner, the base of every backend budget.

    cd backend && DB_TYPE=postgres DB_HOST=... .venv/bin/python ../tools/qos/seed.py

Migrates the database (Alembic, then the content sync), creates the dev user of scripts/dev_server.py with its
--seed history, then adds about 640 cards, 15,500 reviews, 4,000 typed answers, 2,500 lookups, 25,000 events and
67 days of sessions, all relative to now and drawn with a fixed seed, then runs ANALYZE so the planner has
statistics, as autovacuum gives production tables (a fresh CI database would otherwise be measured on guesses);
QOS_ANALYZE=0 skips it, to check that an endpoint does not need statistics. Does nothing when the user already has
that history. Same data as the performance audit of 2026-12-05 (its heavy_seed.py), so the numbers compare.
"""
import os
import random
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ.setdefault("OTEL_TRACES_EXPORTER", "none")  # no collector here
BACKEND = Path(__file__).resolve().parents[2] / "backend"
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(BACKEND / "scripts"))

from sqlalchemy import func, insert, select, text, update  # noqa: E402

HEAVY_REVIEWS = 10_000  # more review logs than this: already seeded


def seed_heavy(db, uid: int, now: datetime) -> None:
    from app.models import AnswerLog, Card, DayLog, Event, Item, LookupLog, ReviewLog, Story
    from app.services import srs

    rnd = random.Random(1)
    have = set(db.scalars(select(Card.item_id).where(Card.user_id == uid)))
    items = db.scalars(select(Item).where(Item.kind != "pack").order_by(Item.freq_rank).limit(450)).all()
    for n, it in enumerate(items):
        if it.id in have:
            continue
        intro = now - timedelta(days=rnd.randint(1, 90))
        for kind in [srs.MEANING] + ([srs.READING] if n % 2 == 0 else []):
            c = srs.new_card(uid, it.id, intro, kind=kind, introduced_at=intro)
            c.state, c.step, c.difficulty = 2, None, 5.0
            c.last_review = now - timedelta(days=rnd.randint(0, 10))
            c.stability = rnd.choice([2.0, 6.0, 12.0, 25.0, 40.0])
            c.verified = c.stability >= 21
            c.due = (now - timedelta(hours=rnd.randint(1, 30)) if rnd.random() < 0.08
                     else now + timedelta(days=rnd.randint(1, 30)))
            db.add(c)
    db.flush()
    cards = db.execute(select(Card.id, Card.item_id, Card.kind).where(Card.user_id == uid).order_by(Card.id)).all()
    logs = []
    for cid, _item, _kind in cards:
        for _ in range(rnd.randint(8, 40)):
            t = now - timedelta(days=rnd.uniform(0, 90))
            logs.append(dict(user_id=uid, card_id=cid, rating=rnd.choice([1, 3, 3, 3, 2, 4]), reviewed_at=t,
                             duration_ms=rnd.randint(1500, 12000), state_before=2, stability_after=5.0,
                             due_after=t + timedelta(days=3)))
    db.execute(insert(ReviewLog), logs)
    reading = [c for c in cards if c.kind != srs.MEANING]
    db.execute(insert(AnswerLog), [
        dict(user_id=uid, card_id=c.id, item_id=c.item_id, kind="reading", typed="x", normalized="ちがう",
             verdict=rnd.choice(["wrong", "right", "right", "slip"]), created_at=now - timedelta(days=rnd.uniform(0, 90)))
        for c in rnd.choices(reading, k=4000)])
    stories = db.scalars(select(Story.id)).all()
    db.execute(insert(LookupLog), [
        dict(user_id=uid, kind="word", item_id=rnd.choice(items).id, story_id=rnd.choice(stories),
             created_at=now - timedelta(days=rnd.uniform(0, 90)))
        for _ in range(2500)])
    names = ["screen_view", "session_done", "lab_open", "suggestion_shown", "story_open"]
    db.execute(insert(Event), [
        dict(user_id=uid, name=rnd.choice(names), feature=None, props={"screen": "home"},
             created_at=now - timedelta(days=rnd.uniform(0, 90)))
        for _ in range(25_000)])
    existing = set(db.scalars(select(DayLog.day).where(DayLog.user_id == uid)))
    for d in range(1, 90):
        day = (now - timedelta(days=d)).date()
        if day not in existing and rnd.random() < 0.75:
            db.add(DayLog(user_id=uid, day=day))
    db.commit()


NEIGHBOURS = 24  # other learners in the world, for GET /api/monde/presence and a house visit


def seed_neighbours(db, now: datetime) -> None:
    """Le monde's neighbours: 24 learners with a profile and a world_players row in the village (half of them seen long
    ago, so the presence's index has stale rows to skip), the first with an open house of six pieces. Idempotent."""
    from app.models import Profile, User, WorldItem, WorldPlayer

    if db.scalar(select(User.id).where(User.sub == "qos-neighbour-0")) is not None:
        return
    rnd = random.Random(2)
    characters = ["kon", "ken", "yuki", "mike", "shika", "kero"]
    for n in range(NEIGHBOURS):
        user = User(sub=f"qos-neighbour-{n}", display_name=f"Voisin {n}")
        db.add(user)
        db.flush()
        db.add(Profile(user_id=user.id, nickname=f"Voisin {n}", character=characters[n % len(characters)],
                       bandana="indigo", accessory=None))
        seen = now - timedelta(seconds=rnd.randint(0, 60)) if n % 2 == 0 else now - timedelta(days=rnd.randint(1, 30))
        db.add(WorldPlayer(user_id=user.id, zone="village", x=15 + n % 10, y=8 + n // 10, facing="s",
                           progress={"quests": {}}, house_public=n == 0, seen_at=seen, updated_at=seen,
                           emote="wave" if n == 2 else None, emote_at=now if n == 2 else None))
        if n == 0:
            for item, x, y in (("tsukue", 2, 2), ("isu-aka", 2, 3), ("yunomi", 3, 2), ("chouchin", 1, 0),
                               ("teeburu", 6, 5), ("tana", 7, 2)):
                db.add(WorldItem(user_id=user.id, item_id=item, source="qos", acquired_at=now, room="maison", x=x,
                                 y=y, rot=0))
    db.commit()


def main() -> int:
    import dev_server
    from app.database import SessionLocal
    from app.models import ReviewLog, User

    started = time.monotonic()
    dev_server.migrate()
    dev_server.seed()
    with SessionLocal() as db:
        uid = db.scalar(select(User.id).where(User.sub == dev_server.DEV_CLAIMS["sub"]))
        seed_neighbours(db, datetime.now(timezone.utc))
        # Three months of use: the account is that old too, so Home draws what such an account sees (the news tag of
        # every entry of backend/content/news.json, never opened here), measured with the rest.
        db.execute(update(User).where(User.id == uid).values(created_at=datetime.now(timezone.utc) - timedelta(days=91)))
        db.commit()
        if db.scalar(select(func.count(ReviewLog.id)).where(ReviewLog.user_id == uid)) > HEAVY_REVIEWS:
            print(f"heavy dataset already there (user {uid})")
            return 0
        seed_heavy(db, uid, datetime.now(timezone.utc))
        if db.get_bind().dialect.name == "postgresql" and os.environ.get("QOS_ANALYZE", "1") != "0":
            db.execute(text("ANALYZE"))  # what autovacuum does to production tables; the app must not need it
            db.commit()
        reviews = db.scalar(select(func.count(ReviewLog.id)).where(ReviewLog.user_id == uid))
    print(f"heavy dataset seeded for user {uid} in {time.monotonic() - started:.1f} s: {reviews} reviews")
    return 0


if __name__ == "__main__":
    sys.exit(main())

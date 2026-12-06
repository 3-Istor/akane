"""Latency (p95 over N calls) and SQL statement count of each endpoint on the heavy dataset, against
tools/qos/backend-budget.json. See docs/qualite-de-service.md for the baselines and what to do when one fails."""
import json
import math
import statistics
import time
from contextlib import contextmanager
from pathlib import Path

import pytest

from conftest import RESULTS

BUDGET = json.loads((Path(__file__).resolve().parent / "backend-budget.json").read_text(encoding="utf-8"))
ENDPOINTS = BUDGET["endpoints"]


def p95(values):
    ordered = sorted(values)
    return ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)]


@pytest.fixture(scope="session")
def params(api):
    """Values for the path parameters, taken from the seeded data."""
    from sqlalchemy import select

    from app.database import SessionLocal
    from datetime import datetime, timedelta, timezone

    from sqlalchemy import update

    from app.models import Card, Item, User, WorldPlayer

    with SessionLocal() as db:
        uid = db.scalar(select(User.id).where(User.sub == "dev-brian"))
        neighbour = db.scalar(select(User.id).where(User.sub == "qos-neighbour-0"))
        # The world's neighbours seen "now" for the whole measure (half of them; the others stay long gone).
        soon = datetime.now(timezone.utc) + timedelta(minutes=30)
        db.execute(update(WorldPlayer).where(WorldPlayer.user_id.in_(
            select(User.id).where(User.sub.in_([f"qos-neighbour-{n}" for n in range(0, 24, 2)])))).values(seen_at=soon))
        # The measured learner stands in the village too (presence gives nobody for a zone one is not in).
        if db.get(WorldPlayer, uid) is None:
            db.add(WorldPlayer(user_id=uid, zone="village", x=20, y=12, facing="s", progress={"quests": {}},
                               seen_at=soon, updated_at=soon))
        else:
            db.execute(update(WorldPlayer).where(WorldPlayer.user_id == uid).values(zone="village", x=20, y=12))
        db.commit()
        word = db.scalar(select(Item.slug).join(Card, Card.item_id == Item.id).where(Card.user_id == uid)
                         .order_by(Card.id).limit(1))
    twins = api.get("/api/twins").json()["groups"]
    return {
        "uid": uid,
        "neighbour": neighbour,
        "word": word,
        "story": api.get("/api/stories").json()[0]["slug"],
        "scene": api.get("/api/scenes").json()["scenes"][0]["slug"],
        "kanji": api.get("/api/kanji").json()["kanji"][0]["char"],
        "twin": twins[0]["key"] if twins else "none",
    }


def test_backend_every_get_endpoint_has_a_budget(api):
    """A new GET endpoint gets its line in backend-budget.json (a budget, or a reason to skip it)."""
    paths = {f"GET {p}" for p, ops in api.app.openapi()["paths"].items() if "get" in ops and p.startswith("/api/")}
    listed = {name.split("#")[0] for name in ENDPOINTS}
    assert not paths - listed, f"add these to tools/qos/backend-budget.json: {sorted(paths - listed)}"
    assert not {n for n in listed if n.startswith("GET ")} - paths, "endpoints gone: remove them from the budget"


@contextmanager
def session_done(done):
    """With `done`, today's session counts as done while the endpoint is measured (Home's evening blocks, the
    world): a DayLog for today, removed afterwards if it was not there."""
    from sqlalchemy import delete, select

    from app.database import SessionLocal
    from app.models import DayLog, User
    from app.services import days
    from app.services.clock import get_now

    added = None
    if done:
        with SessionLocal() as db:
            uid = db.scalar(select(User.id).where(User.sub == "dev-brian"))
            today = days.today(get_now())
            if db.scalar(select(DayLog.id).where(DayLog.user_id == uid, DayLog.day == today)) is None:
                row = DayLog(user_id=uid, day=today)
                db.add(row)
                db.commit()
                added = row.id
    try:
        yield
    finally:
        if added is not None:
            with SessionLocal() as db:
                db.execute(delete(DayLog).where(DayLog.id == added))
                db.commit()


@pytest.mark.parametrize("name", list(ENDPOINTS))
def test_backend_endpoint_within_budget(name, api, params, statements):
    spec = ENDPOINTS[name]
    if "skip" in spec:
        pytest.skip(spec["skip"])
    with session_done(spec.get("session_done")):
        measure(name, spec, api, params, statements)


def measure(name, spec, api, params, statements):
    method = name.split()[0]
    url = spec.get("url", name.split()[1].split("#")[0]).format(**params)
    runs = spec.get("runs", BUDGET["runs"])

    def call():
        if spec.get("cold"):
            from app.services import bilan

            with bilan._cache_lock:
                bilan._cache.clear()
        start = time.perf_counter()
        response = api.request(method, url)
        return response, (time.perf_counter() - start) * 1000

    for _ in range(BUDGET["warmup"]):
        call()
    times, counts = [], []
    for _ in range(runs):
        before = statements.count
        response, ms = call()
        counts.append(statements.count - before)
        times.append(ms)
        assert response.status_code == spec.get("status", 200), f"{url}: {response.status_code} {response.text[:200]}"
    result = {
        "name": name, "url": url, "runs": runs, "median": statistics.median(times), "p95": p95(times),
        "budget_ms": spec["p95_ms"], "queries": max(counts), "max_queries": spec["queries"],
        "kb": len(response.content) / 1024,
    }
    RESULTS.append(result)
    assert result["queries"] <= spec["queries"], (
        f"{name}: {result['queries']} SQL statements per call, budget {spec['queries']} (an N+1 query?)")
    assert result["p95"] <= spec["p95_ms"], (
        f"{name}: p95 {result['p95']:.0f} ms over {runs} calls, budget {spec['p95_ms']} ms "
        f"(median {result['median']:.0f} ms)")

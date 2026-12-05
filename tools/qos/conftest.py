"""Backend service levels (docs/qualite-de-service.md): run against PostgreSQL holding the heavy dataset.

    make qos-backend   (or: cd backend && DB_TYPE=postgres DB_HOST=... .venv/bin/python -m pytest -q -p no:cacheprovider ../tools/qos)

Without DB_TYPE=postgres every test here is skipped: the budgets mean nothing on SQLite or on an empty database.
"""
import json
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
BACKEND = HERE.parents[1] / "backend"
sys.path.insert(0, str(BACKEND))

# Before app.* is imported (settings are read once): spans are made as in production but sent nowhere, and the dev
# user (id 1 on a fresh database) may read the admin endpoints.
os.environ.setdefault("OTEL_TRACES_EXPORTER", "none")
os.environ.setdefault("ADMIN_USER_IDS", "1")

ON_POSTGRES = os.environ.get("DB_TYPE") == "postgres"
RESULTS: list[dict] = []


def pytest_collection_modifyitems(config, items):
    if ON_POSTGRES:
        return
    skip = pytest.mark.skip(reason="service levels need PostgreSQL with the heavy dataset (DB_TYPE=postgres)")
    for item in items:
        if "tools/qos" in str(item.fspath).replace("\\", "/") and "backend" in item.name:
            item.add_marker(skip)


@pytest.fixture(scope="session")
def budget():
    return json.loads((HERE / "backend-budget.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def api():
    """A client signed in as the dev user, on the seeded database (seeded here if it is not yet)."""
    import seed

    seed.main()
    from fastapi.testclient import TestClient

    import dev_server
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: dev_server.DEV_CLAIMS
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(current_claims, None)


@pytest.fixture(scope="session")
def statements():
    """Counts the SQL statements sent to the database: statements.count after a call."""
    from sqlalchemy import event

    from app.database import engine

    class Counter:
        count = 0

    def on_execute(*_args, **_kw):
        Counter.count += 1

    event.listen(engine, "before_cursor_execute", on_execute)
    yield Counter
    event.remove(engine, "before_cursor_execute", on_execute)


def pytest_terminal_summary(terminalreporter):
    if not RESULTS:
        return
    tr = terminalreporter
    tr.section("service levels: backend (heavy dataset)")
    tr.write_line(f"{'endpoint':52} {'median':>7} {'p95':>7} {'budget':>7} {'SQL':>4} {'max':>4} {'KB':>6}")
    for r in sorted(RESULTS, key=lambda r: -r["p95"]):
        tr.write_line(f"{r['name'][:52]:52} {r['median']:7.1f} {r['p95']:7.1f} {r['budget_ms']:7.0f} "
                      f"{r['queries']:4d} {r['max_queries']:4d} {r['kb']:6.1f}")
    out = os.environ.get("QOS_REPORT")
    if out:
        Path(out).write_text(json.dumps(RESULTS, indent=1), encoding="utf-8")

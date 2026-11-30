import os

import pytest
from opentelemetry import trace
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

# Set before app.main is imported: tests keep their spans in memory instead of
# sending them to a collector that does not exist here.
os.environ["OTEL_TRACES_EXPORTER"] = "none"
os.environ.pop("OTEL_SDK_DISABLED", None)

_exporter = InMemorySpanExporter()


@pytest.fixture
def finished_spans():
    import app.main  # noqa: F401  installs the tracer provider

    provider = trace.get_tracer_provider()
    if not getattr(provider, "_test_exporter_added", False):
        provider.add_span_processor(SimpleSpanProcessor(_exporter))
        provider._test_exporter_added = True
    _exporter.clear()
    return _exporter.get_finished_spans


@pytest.fixture
def db(tmp_path):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from app.database import Base
    import app.models  # noqa: F401

    engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(autocommit=False, autoflush=False, bind=engine)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def client(db):
    from fastapi.testclient import TestClient

    from app.database import get_db
    from app.main import app

    app.dependency_overrides[get_db] = lambda: db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def as_user(client):
    from app.main import app
    from app.security import current_claims

    def _as_user(sub="u1", name="Brian"):
        claims = {"sub": sub, "given_name": name}
        app.dependency_overrides[current_claims] = lambda: claims
        return claims

    return _as_user

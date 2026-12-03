"""The soft sound effects switch: a profile setting, on by default, kept server side."""
import sqlite3

from app.models import User
from app.test_migrations import applied_revision, downgrade_to, head_revision, upgrade_to, upgrade_to_head


def login(client, sub="u1"):
    from app.main import app
    from app.security import current_claims

    app.dependency_overrides[current_claims] = lambda: {"sub": sub, "given_name": sub}


def test_sound_effects_are_on_by_default(client):
    login(client)
    assert client.get("/api/me").json()["sound_effects"] is True


def test_sound_effects_can_be_switched_off_and_on(client, db):
    login(client)
    client.get("/api/me")
    r = client.patch("/api/me/settings", json={"sound_effects": False})
    assert r.status_code == 200
    assert r.json()["sound_effects"] is False
    assert db.query(User).filter_by(sub="u1").one().sound_effects is False
    assert client.get("/api/me").json()["sound_effects"] is False
    # Another setting leaves it alone.
    assert client.patch("/api/me/settings", json={"new_per_day": 5}).json()["sound_effects"] is False
    assert client.patch("/api/me/settings", json={"sound_effects": True}).json()["sound_effects"] is True


def test_sound_effects_must_be_a_real_boolean(client):
    login(client)
    client.get("/api/me")
    assert client.patch("/api/me/settings", json={"sound_effects": "yes"}).status_code == 422
    assert client.patch("/api/me/settings", json={"sound_effects": 0}).status_code == 422


def test_sound_effects_are_per_learner(client):
    login(client, "a")
    client.patch("/api/me/settings", json={"sound_effects": False})
    login(client, "b")
    assert client.get("/api/me").json()["sound_effects"] is True


def test_sound_effects_migration_is_additive_and_downgrades(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0016")
    upgrade_to(db_path, monkeypatch, "0017")
    with sqlite3.connect(db_path) as c:
        # The previous release's inserts, without the new column, still work and get sounds on.
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
        assert c.execute("SELECT sound_effects FROM users").fetchone() == (1,)

    downgrade_to(db_path, monkeypatch, "0016")
    with sqlite3.connect(db_path) as c:
        assert "sound_effects" not in [r[1] for r in c.execute("PRAGMA table_info(users)")]
        assert c.execute("SELECT count(*) FROM users").fetchone() == (1,)

    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()

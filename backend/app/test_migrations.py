import sqlite3
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

from app.config import get_settings

BACKEND_DIR = Path(__file__).resolve().parent.parent


def head_revision() -> str:
    return ScriptDirectory.from_config(Config(str(BACKEND_DIR / "alembic.ini"))).get_current_head()


def upgrade_to_head(db_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_TYPE", "sqlite")
    monkeypatch.setenv("SQLITE_PATH", str(db_path))
    get_settings.cache_clear()
    try:
        command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), "head")
    finally:
        get_settings.cache_clear()


def applied_revision(db_path: Path) -> str:
    with sqlite3.connect(db_path) as connection:
        return connection.execute("SELECT version_num FROM alembic_version").fetchone()[0]


def test_migrations_reach_head_on_an_empty_database(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"

    upgrade_to_head(db_path, monkeypatch)

    assert applied_revision(db_path) == head_revision()


def test_migrations_are_idempotent_when_rerun(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    upgrade_to_head(db_path, monkeypatch)

    upgrade_to_head(db_path, monkeypatch)

    assert applied_revision(db_path) == head_revision()


def downgrade_to(db_path: Path, monkeypatch, revision: str) -> None:
    monkeypatch.setenv("DB_TYPE", "sqlite")
    monkeypatch.setenv("SQLITE_PATH", str(db_path))
    get_settings.cache_clear()
    try:
        command.downgrade(Config(str(BACKEND_DIR / "alembic.ini")), revision)
    finally:
        get_settings.cache_clear()


def upgrade_to(db_path: Path, monkeypatch, revision: str) -> None:
    monkeypatch.setenv("DB_TYPE", "sqlite")
    monkeypatch.setenv("SQLITE_PATH", str(db_path))
    get_settings.cache_clear()
    try:
        command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), revision)
    finally:
        get_settings.cache_clear()


OLD_CARD_INSERT = (
    "INSERT INTO cards (user_id, item_id, state, due, verified, introduced_at) "
    "VALUES (1, 1, 1, '2026-12-01', 0, '2026-12-01')"
)


def test_reading_cards_migration_keeps_old_inserts_working_and_downgrades(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0004")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
        c.execute("INSERT INTO items (id, slug, kind, jp, reading, meaning_fr, pos, freq_rank, tags) "
                  "VALUES (1, 'mizu', 'word', '水', 'みず', 'eau', 'n', 1, '[]')")
        c.execute(OLD_CARD_INSERT)

    upgrade_to_head(db_path, monkeypatch)

    with sqlite3.connect(db_path) as c:
        assert c.execute("SELECT kind FROM cards").fetchall() == [("meaning",)]
        assert c.execute("SELECT reading_per_day FROM users").fetchone() == (5,)
        # The previous release inserts without kind: it gets a meaning card, still one per word.
        try:
            c.execute(OLD_CARD_INSERT)
            raise AssertionError("duplicate meaning card accepted")
        except sqlite3.IntegrityError:
            pass
        c.execute(OLD_CARD_INSERT.replace("introduced_at)", "introduced_at, kind)").replace(
            "'2026-12-01')", "'2026-12-01', 'reading')"))
        assert c.execute("SELECT count(*) FROM cards").fetchone() == (2,)
        assert c.execute("SELECT count(*) FROM answer_logs").fetchone() == (0,)

    downgrade_to(db_path, monkeypatch, "0004")
    with sqlite3.connect(db_path) as c:
        assert c.execute("SELECT count(*) FROM cards").fetchone() == (1,)
        assert "kind" not in [r[1] for r in c.execute("PRAGMA table_info(cards)")]
    assert applied_revision(db_path) == "0004"

    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_profiles_achievements_migration_up_down(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0006")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")

    upgrade_to(db_path, monkeypatch, "0007")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO profiles (user_id, updated_at) VALUES (1, '2026-12-01')")
        assert c.execute("SELECT character, bandana, accessory, background FROM profiles").fetchone() == (
            "kon", "vermillon", None, "sanctuaire")
        c.execute("INSERT INTO achievements (user_id, key, unlocked_at) VALUES (1, 'neige', '2026-12-01')")
        try:
            c.execute("INSERT INTO achievements (user_id, key, unlocked_at) VALUES (1, 'neige', '2026-12-02')")
            raise AssertionError("achievement unlocked twice")
        except sqlite3.IntegrityError:
            pass

    downgrade_to(db_path, monkeypatch, "0006")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        assert not tables & {"profiles", "achievements"}
        assert c.execute("SELECT count(*) FROM users").fetchone() == (1,)

    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()

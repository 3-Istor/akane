import sqlite3
from pathlib import Path

import pytest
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


def test_english_migration_is_additive_and_downgrades(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0007")
    upgrade_to(db_path, monkeypatch, "0008")
    with sqlite3.connect(db_path) as c:
        # The previous release's inserts, without the new columns, still work.
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
        c.execute("INSERT INTO items (id, slug, kind, jp, reading, meaning_fr, pos, freq_rank, tags) "
                  "VALUES (1, 'mizu', 'word', '水', 'みず', 'eau', 'nom', 1, '[]')")
        c.execute("INSERT INTO stories (id, slug, title_jp, title_fr, theme, level, segments, translation_fr, "
                  "word_slugs, sort_order) VALUES (1, 's', '雨', 'Pluie', 'vie', 1, '[]', 'x', '[]', 1)")
        assert c.execute("SELECT language FROM users").fetchone() == (None,)
        assert c.execute("SELECT meaning_en, example_en FROM items").fetchone() == (None, None)
        assert c.execute("SELECT title_en, translation_en FROM stories").fetchone() == (None, None)

    downgrade_to(db_path, monkeypatch, "0007")
    with sqlite3.connect(db_path) as c:
        assert "language" not in [r[1] for r in c.execute("PRAGMA table_info(users)")]
        assert "meaning_en" not in [r[1] for r in c.execute("PRAGMA table_info(items)")]
        assert c.execute("SELECT count(*) FROM stories").fetchone() == (1,)

    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_labo_migration_is_additive_and_downgrades(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0008")
    upgrade_to(db_path, monkeypatch, "0009")
    with sqlite3.connect(db_path) as c:
        # The previous release's inserts, without the new columns, still work.
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
        c.execute("INSERT INTO items (id, slug, kind, jp, reading, meaning_fr, pos, freq_rank, tags) "
                  "VALUES (1, 'mizu', 'word', '水', 'みず', 'eau', 'nom', 1, '[]')")
        c.execute("INSERT INTO cards (id, user_id, item_id, state, due, verified, introduced_at) "
                  "VALUES (1, 1, 1, 1, '2026-12-01', 0, '2026-12-01')")
        c.execute("INSERT INTO answer_logs (user_id, card_id, item_id, kind, typed, normalized, verdict, "
                  "created_at) VALUES (1, 1, 1, 'reading', 'みす', 'みす', 'close', '2026-12-01')")
        assert c.execute("SELECT flags FROM users").fetchone() == (None,)
        assert c.execute("SELECT confident, first_typed FROM answer_logs").fetchone() == (None, None)
        assert c.execute("SELECT count(*) FROM events").fetchone() == (0,)

    downgrade_to(db_path, monkeypatch, "0008")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        assert "events" not in tables
        assert "flags" not in [r[1] for r in c.execute("PRAGMA table_info(users)")]
        assert "confident" not in [r[1] for r in c.execute("PRAGMA table_info(answer_logs)")]
        assert c.execute("SELECT count(*) FROM answer_logs").fetchone() == (1,)

    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_lire_mieux_migration_is_additive_and_downgrades(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0009")
    upgrade_to(db_path, monkeypatch, "0010")
    with sqlite3.connect(db_path) as c:
        # The previous release's story insert, without quiz or mystery, still works.
        c.execute("INSERT INTO stories (id, slug, title_jp, title_fr, theme, level, segments, translation_fr, "
                  "word_slugs, sort_order) VALUES (1, 's', '話', 'H', 't', 1, '[]', 'tr', '[]', 1)")
        assert c.execute("SELECT quiz, mystery FROM stories").fetchone() == (None, None)
        assert c.execute("SELECT count(*) FROM story_answers").fetchone() == (0,)

    downgrade_to(db_path, monkeypatch, "0009")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        assert "story_answers" not in tables
        assert "quiz" not in [r[1] for r in c.execute("PRAGMA table_info(stories)")]
        assert c.execute("SELECT count(*) FROM stories").fetchone() == (1,)

    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_village_migration_is_additive_and_downgrades(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0010")
    upgrade_to(db_path, monkeypatch, "0011")
    with sqlite3.connect(db_path) as c:
        # The previous release's inserts still work; the new tables start empty.
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
        c.execute("INSERT INTO ideas (user_id, body, created_at) VALUES (1, 'idée', '2026-12-01')")
        assert c.execute("SELECT status FROM ideas").fetchone() == ("nouvelle",)
        c.execute("INSERT INTO idea_votes (idea_id, user_id, created_at) VALUES (1, 1, '2026-12-01')")
        try:
            c.execute("INSERT INTO idea_votes (idea_id, user_id, created_at) VALUES (1, 1, '2026-12-02')")
            raise AssertionError("two votes from one user")
        except sqlite3.IntegrityError:
            pass
        for table in ("messages", "reactions"):
            assert c.execute(f"SELECT count(*) FROM {table}").fetchone() == (0,)

    downgrade_to(db_path, monkeypatch, "0010")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        assert not tables & {"messages", "reactions", "ideas", "idea_votes"}
        assert c.execute("SELECT count(*) FROM users").fetchone() == (1,)

    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_jlpt_migration_adds_two_tables_and_downgrades(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0011")
    upgrade_to(db_path, monkeypatch, "0012")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
        c.execute("INSERT INTO jlpt_attempts (id, user_id, seed, avoid, started_at) "
                  "VALUES (1, 1, 7, '[]', '2026-12-02')")
        c.execute("INSERT INTO jlpt_responses (user_id, attempt_id, mode, item_id, level, section, b, choice, "
                  "correct, created_at) VALUES (1, 1, 'test', 'n5-kr-01', 'N5', 'vocab', -2.3, 0, 1, '2026-12-02')")
        assert c.execute("SELECT count(*) FROM jlpt_responses").fetchone() == (1,)

    downgrade_to(db_path, monkeypatch, "0011")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        assert not tables & {"jlpt_attempts", "jlpt_responses"}
        assert c.execute("SELECT count(*) FROM users").fetchone() == (1,)

    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_ear_dojo_migration_adds_ear_trials_and_downgrades(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0012")
    upgrade_to(db_path, monkeypatch, "0013")
    with sqlite3.connect(db_path) as c:
        cols = {r[1] for r in c.execute("PRAGMA table_info(ear_trials)")}
        assert {"user_id", "pair_id", "contrast", "kind", "voice", "target", "answer", "correct", "created_at"} <= cols
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")

    downgrade_to(db_path, monkeypatch, "0012")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        assert "ear_trials" not in tables and "jlpt_attempts" in tables
        assert c.execute("SELECT count(*) FROM users").fetchone() == (1,)

    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_kon_vigil_survival_migration_adds_two_tables_and_downgrades(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0014")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"vigils", "expedition_logs"} <= tables

    downgrade_to(db_path, monkeypatch, "0013")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert not {"vigils", "expedition_logs"} & tables
    assert applied_revision(db_path) == "0013"

    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_night_loop_migration_adds_ai_plan_and_night_plans_and_downgrades(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0014")
    with sqlite3.connect(db_path) as c:
        # A user written by the previous release, which knows nothing of ai_plan.
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
    upgrade_to(db_path, monkeypatch, "0016")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "night_plans" in tables
        assert c.execute("SELECT ai_plan FROM users WHERE id = 1").fetchone()[0] == 0
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (2, 't', 'C', 8, 0, '2026-12-01')")  # the previous release still inserts users
        assert c.execute("SELECT ai_plan FROM users WHERE id = 2").fetchone()[0] == 0

    downgrade_to(db_path, monkeypatch, "0014")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        columns = {r[1] for r in c.execute("PRAGMA table_info(users)")}
    assert "night_plans" not in tables and "ai_plan" not in columns

    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_writing_migration_adds_writing_chars_and_downgrades(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0018")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
    upgrade_to(db_path, monkeypatch, "0019")
    with sqlite3.connect(db_path) as c:
        cols = {r[1] for r in c.execute("PRAGMA table_info(writing_chars)")}
        assert {"user_id", "char", "attempts", "misses", "streak", "last_missed_at", "updated_at"} <= cols
        c.execute("INSERT INTO writing_chars (user_id, char, attempts, misses, streak, updated_at) "
                  "VALUES (1, '夜', 2, 1, 0, '2026-12-03')")
    downgrade_to(db_path, monkeypatch, "0018")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "writing_chars" not in tables and {"night_plans", "twin_groups", "twin_rounds"} <= tables
        assert c.execute("SELECT count(*) FROM users").fetchone() == (1,)
    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_twins_migration_adds_two_tables_and_downgrades(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0017")
    upgrade_to(db_path, monkeypatch, "0018")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"twin_groups", "twin_rounds"} <= tables

    downgrade_to(db_path, monkeypatch, "0017")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert not {"twin_groups", "twin_rounds"} & tables

    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_parler_migration_adds_scene_practice_and_downgrades(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0019")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
    upgrade_to(db_path, monkeypatch, "0020")
    with sqlite3.connect(db_path) as c:
        cols = {r[1] for r in c.execute("PRAGMA table_info(scene_practice)")}
        assert {"user_id", "scene", "task", "rating", "correct", "mode", "tries", "updated_at"} <= cols
        c.execute("INSERT INTO scene_practice (user_id, scene, task, rating, correct, mode, tries, updated_at) "
                  "VALUES (1, 'gare', 'billet', 'stuck', 0, 'tiles', 1, '2026-12-03')")
    downgrade_to(db_path, monkeypatch, "0019")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "scene_practice" not in tables and "writing_chars" in tables
        assert c.execute("SELECT count(*) FROM users").fetchone() == (1,)
    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_ecrire_progressif_migration_adds_writing_cards_and_downgrades(tmp_path, monkeypatch):
    """Additive: the previous release (at 0020) keeps writing its misses while the new table is there."""
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0020")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
    upgrade_to(db_path, monkeypatch, "0021")
    with sqlite3.connect(db_path) as c:
        cols = {r[1] for r in c.execute("PRAGMA table_info(writing_cards)")}
        assert {"user_id", "key", "state", "step", "stability", "difficulty", "due", "last_review", "reviews",
                "shadows", "created_at"} <= cols
        c.execute("INSERT INTO writing_cards (user_id, key, state, step, due, reviews, shadows, created_at) "
                  "VALUES (1, 'w:yoru', 1, 0, '2026-12-03', 1, 0, '2026-12-03')")
        # The previous release's insert still works.
        c.execute("INSERT INTO writing_chars (user_id, char, attempts, misses, streak, updated_at) "
                  "VALUES (1, '夜', 1, 1, 0, '2026-12-03')")
        with pytest.raises(sqlite3.IntegrityError):
            c.execute("INSERT INTO writing_cards (user_id, key, state, step, due, reviews, shadows, created_at) "
                      "VALUES (1, 'w:yoru', 1, 0, '2026-12-03', 1, 0, '2026-12-03')")
    downgrade_to(db_path, monkeypatch, "0020")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "writing_cards" not in tables and "writing_chars" in tables
    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_traces_de_nuit_migration_adds_night_traces_and_downgrades(tmp_path, monkeypatch):
    """Additive: the previous release (at 0021) keeps saving plans while the new table is there."""
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0021")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
    upgrade_to(db_path, monkeypatch, "0022")
    with sqlite3.connect(db_path) as c:
        cols = {r[1] for r in c.execute("PRAGMA table_info(night_traces)")}
        assert {"user_id", "day", "digest", "plan_id", "plan", "prompt_version", "model", "est_tokens",
                "created_at", "saved_at"} <= cols
        # The previous release's insert still works, and a trace without a plan is allowed.
        c.execute("INSERT INTO night_plans (id, user_id, day, focus_item_ids, blocks, message_fr, message_en, "
                  "rationale, est_tokens, created_at, updated_at) "
                  "VALUES (1, 1, '2026-12-03', '[]', '[]', 'm', 'm', '', 0, '2026-12-03', '2026-12-03')")
        c.execute("INSERT INTO night_traces (user_id, day, digest, created_at) "
                  "VALUES (1, '2026-12-03', '{}', '2026-12-03')")
    downgrade_to(db_path, monkeypatch, "0021")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "night_traces" not in tables and "night_plans" in tables
    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_temps_passe_migration_adds_time_spent_and_downgrades(tmp_path, monkeypatch):
    """Additive: the previous release (at 0022) never reads the new table."""
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0022")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
    upgrade_to(db_path, monkeypatch, "0023")
    with sqlite3.connect(db_path) as c:
        cols = {r[1] for r in c.execute("PRAGMA table_info(time_spent)")}
        assert {"user_id", "day", "activity", "seconds", "updated_at"} <= cols
        c.execute("INSERT INTO time_spent (user_id, day, activity, seconds, updated_at) "
                  "VALUES (1, '2026-12-05', 'session', 30, '2026-12-05')")
        with pytest.raises(sqlite3.IntegrityError):
            c.execute("INSERT INTO time_spent (user_id, day, activity, seconds, updated_at) "
                      "VALUES (1, '2026-12-05', 'session', 30, '2026-12-05')")
    downgrade_to(db_path, monkeypatch, "0022")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "time_spent" not in tables
    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_jlpt_one_answer_per_item_migration_dedupes_and_downgrades(tmp_path, monkeypatch):
    """0025: the double tap's duplicates go (the first answer stays), then the same answer twice is refused; drill
    answers (no attempt) are untouched."""
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0024")
    row = ("INSERT INTO jlpt_responses (user_id, attempt_id, mode, item_id, level, section, b, choice, correct, "
           "created_at) VALUES (1, {attempt}, '{mode}', 'n5-v-01', 'N5', 'vocab', -2.0, {choice}, 1, '2026-12-05')")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
        c.execute("INSERT INTO jlpt_attempts (id, user_id, seed, avoid, started_at) VALUES (1, 1, 3, '[]', '2026-12-05')")
        c.execute(row.format(attempt=1, mode="test", choice=1))
        c.execute(row.format(attempt=1, mode="test", choice=2))
        c.execute(row.format(attempt="NULL", mode="drill", choice=1))
        c.execute(row.format(attempt="NULL", mode="drill", choice=1))
    upgrade_to(db_path, monkeypatch, "0025")
    with sqlite3.connect(db_path) as c:
        assert c.execute("SELECT choice FROM jlpt_responses WHERE attempt_id = 1").fetchall() == [(1,)]
        assert c.execute("SELECT COUNT(*) FROM jlpt_responses WHERE attempt_id IS NULL").fetchone() == (2,)
        with pytest.raises(sqlite3.IntegrityError):
            c.execute(row.format(attempt=1, mode="test", choice=3))
        c.execute(row.format(attempt="NULL", mode="drill", choice=1))
    downgrade_to(db_path, monkeypatch, "0024")
    with sqlite3.connect(db_path) as c:
        c.execute(row.format(attempt=1, mode="test", choice=3))
    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_review_log_indexes_and_session_cap_migrations_up_and_down(tmp_path, monkeypatch):
    """0026: two plain indexes on review_logs; 0027: users.session_due_cap, 60 for the rows already there."""
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0025")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
    upgrade_to(db_path, monkeypatch, "0027")
    with sqlite3.connect(db_path) as c:
        indexes = {r[1] for r in c.execute("PRAGMA index_list(review_logs)")}
        assert {"ix_review_logs_user_id_reviewed_at", "ix_review_logs_card_id"} <= indexes
        assert c.execute("SELECT session_due_cap FROM users").fetchone() == (60,)
        # The previous release's inserts, without the new column, still work.
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (2, 't', 'C', 8, 0, '2026-12-01')")
    downgrade_to(db_path, monkeypatch, "0025")
    with sqlite3.connect(db_path) as c:
        assert "session_due_cap" not in [r[1] for r in c.execute("PRAGMA table_info(users)")]
        assert not {r[1] for r in c.execute("PRAGMA index_list(review_logs)")} & {
            "ix_review_logs_user_id_reviewed_at", "ix_review_logs_card_id"}
    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_monde_migration_adds_world_players_and_downgrades(tmp_path, monkeypatch):
    """Additive: the previous release (at 0027) never reads the new table."""
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0027")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
    upgrade_to(db_path, monkeypatch, "0028")
    with sqlite3.connect(db_path) as c:
        cols = {r[1] for r in c.execute("PRAGMA table_info(world_players)")}
        assert {"user_id", "zone", "x", "y", "facing", "hidden", "progress", "seen_at", "updated_at"} <= cols
        c.execute("INSERT INTO world_players (user_id, zone, x, y, facing, seen_at, updated_at) "
                  "VALUES (1, 'sanctuaire', 7, 28, 'n', '2026-12-05', '2026-12-05')")
        assert c.execute("SELECT hidden, house_public FROM world_players").fetchone() == (0, 0)
        indexes = {r[1] for r in c.execute("PRAGMA index_list(world_players)")}
        assert "ix_world_players_zone_seen_at" in indexes
    downgrade_to(db_path, monkeypatch, "0027")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "world_players" not in tables
    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_carnet_migration_adds_findings_and_downgrades(tmp_path, monkeypatch):
    """Additive: one nullable column the previous release (at 0028) never reads, and a plan it writes stays valid."""
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0028")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
        c.execute("INSERT INTO night_plans (user_id, day, focus_item_ids, blocks, message_fr, message_en, rationale, "
                  "est_tokens, created_at, updated_at) VALUES (1, '2026-12-05', '[]', '[\"focus_reviews\"]', 'a', 'b', "
                  "'', 0, '2026-12-05', '2026-12-05')")
    upgrade_to(db_path, monkeypatch, "0029")
    with sqlite3.connect(db_path) as c:
        assert "findings" in {r[1] for r in c.execute("PRAGMA table_info(night_plans)")}
        assert c.execute("SELECT findings FROM night_plans").fetchone() == (None,)
    downgrade_to(db_path, monkeypatch, "0028")
    with sqlite3.connect(db_path) as c:
        assert "findings" not in {r[1] for r in c.execute("PRAGMA table_info(night_plans)")}
    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_monde_objects_migration_adds_world_items_and_downgrades(tmp_path, monkeypatch):
    """Additive: the previous release (at 0030) never reads the new table."""
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0030")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
    upgrade_to(db_path, monkeypatch, "0032")
    with sqlite3.connect(db_path) as c:
        cols = {r[1] for r in c.execute("PRAGMA table_info(world_items)")}
        assert {"id", "user_id", "item_id", "source", "acquired_at", "room", "x", "y", "rot"} <= cols
        c.execute("INSERT INTO world_items (user_id, item_id, source, acquired_at) "
                  "VALUES (1, 'ringo-aka', 'quest:pilote-2-ringo', '2026-12-05')")
        assert c.execute("SELECT room, x FROM world_items").fetchone() == (None, None)
        assert "ix_world_items_user_item" in {r[1] for r in c.execute("PRAGMA index_list(world_items)")}
    downgrade_to(db_path, monkeypatch, "0030")
    with sqlite3.connect(db_path) as c:
        assert "world_items" not in {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_episodes_migration_adds_episode_views_and_downgrades(tmp_path, monkeypatch):
    """Additive: the previous release (at 0033) never reads the new table; one row per learner and episode."""
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0033")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
    upgrade_to(db_path, monkeypatch, "0034")
    with sqlite3.connect(db_path) as c:
        cols = {r[1] for r in c.execute("PRAGMA table_info(episode_views)")}
        assert cols == {"id", "user_id", "episode_id", "started_at", "finished_at", "played_at", "plays"}
        c.execute("INSERT INTO episode_views (user_id, episode_id, started_at, plays) VALUES (1, 'hiver-1', '2026-12-06', 1)")
        with pytest.raises(sqlite3.IntegrityError):
            c.execute("INSERT INTO episode_views (user_id, episode_id, started_at, plays) "
                      "VALUES (1, 'hiver-1', '2026-12-07', 1)")
    downgrade_to(db_path, monkeypatch, "0033")
    with sqlite3.connect(db_path) as c:
        assert "episode_views" not in {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_writing_minutes_migration_adds_a_column_with_its_default(tmp_path, monkeypatch):
    """Écrire, le parcours: additive, the previous release (at 0034) never reads it; 15 minutes for every learner."""
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0034")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
    upgrade_to(db_path, monkeypatch, "0035")
    with sqlite3.connect(db_path) as c:
        assert c.execute("SELECT writing_minutes FROM users").fetchone() == (15,)
    downgrade_to(db_path, monkeypatch, "0034")
    with sqlite3.connect(db_path) as c:
        assert "writing_minutes" not in {r[1] for r in c.execute("PRAGMA table_info(users)")}
    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_news_seen_migration_adds_a_nullable_column(tmp_path, monkeypatch):
    """Les nouveautés: additive, the previous release (at 0037) never reads it; nothing seen yet for anyone."""
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0037")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 0, '2026-12-01')")
    upgrade_to(db_path, monkeypatch, "0038")
    with sqlite3.connect(db_path) as c:
        assert c.execute("SELECT news_seen FROM users").fetchone() == (None,)
    downgrade_to(db_path, monkeypatch, "0037")
    with sqlite3.connect(db_path) as c:
        assert "news_seen" not in {r[1] for r in c.execute("PRAGMA table_info(users)")}
    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_migrations_form_one_ordered_chain():
    """One head, and each revision revises the one numbered just before it (0017 sound effects, 0018 jumeaux,
    0019 écrire pour de vrai, 0020 parler pour de vrai, 0021 écrire pas à pas, 0022 traces de la boucle de nuit,
    0023 temps passé, 0024 mots connus à l'oreille, 0025 une réponse JLPT par item, 0026 index de review_logs,
    0027 plafond de la séance, 0028 le monde, 0029 le carnet de Kon, 0030 les quartiers, 0032 les objets du monde:
    numbered after the 0031 another open branch may add, chained on 0030; 0033 ma maison, the world's writes; 0034 les
    épisodes; 0035 écrire dans la séance; 0036 l'atelier des composants; 0037 les débutants; 0038 les nouveautés vues)."""
    script = ScriptDirectory.from_config(Config(str(BACKEND_DIR / "alembic.ini")))
    assert script.get_heads() == ["0038"]
    assert script.get_revision("0038").down_revision == "0037"
    assert script.get_revision("0037").down_revision == "0036"
    assert script.get_revision("0036").down_revision == "0035"
    assert script.get_revision("0035").down_revision == "0034"
    assert script.get_revision("0034").down_revision == "0033"
    assert script.get_revision("0033").down_revision == "0032"
    assert script.get_revision("0032").down_revision == "0030"
    assert script.get_revision("0030").down_revision == "0029"
    assert script.get_revision("0029").down_revision == "0028"
    assert script.get_revision("0028").down_revision == "0027"
    assert script.get_revision("0027").down_revision == "0026"
    assert script.get_revision("0026").down_revision == "0025"
    assert script.get_revision("0025").down_revision == "0024"
    assert script.get_revision("0024").down_revision == "0023"
    assert script.get_revision("0023").down_revision == "0022"
    assert script.get_revision("0022").down_revision == "0021"
    assert script.get_revision("0021").down_revision == "0020"
    assert script.get_revision("0020").down_revision == "0019"
    assert script.get_revision("0019").down_revision == "0018"
    assert script.get_revision("0018").down_revision == "0017"
    assert script.get_revision("0017").down_revision == "0016"


def test_0030_adds_the_map_focus_column(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    upgrade_to_head(db_path, monkeypatch)
    with sqlite3.connect(db_path) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(users)")}
    assert "map_focus" in columns


def test_atelier_migration_adds_two_tables_and_downgrades(tmp_path, monkeypatch):
    """Additive: the previous release (at 0035) never reads the new tables."""
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0035")
    upgrade_to(db_path, monkeypatch, "0036")
    with sqlite3.connect(db_path) as c:
        cols = {r[1] for r in c.execute("PRAGMA table_info(component_progress)")}
        assert {"user_id", "component", "step", "due", "learned_at", "updated_at"} <= cols
        cols = {r[1] for r in c.execute("PRAGMA table_info(component_rounds)")}
        assert {"user_id", "component", "kind", "source", "total", "correct", "answers", "created_at"} <= cols
        cols = {r[1] for r in c.execute("PRAGMA table_info(kanji_stories)")}
        assert {"user_id", "kanji", "text", "updated_at"} <= cols
    downgrade_to(db_path, monkeypatch, "0035")
    with sqlite3.connect(db_path) as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert not {"component_progress", "component_rounds", "kanji_stories"} & tables and "episode_views" in tables
    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()


def test_debutants_migration_backfills_kana_and_adds_kana_cards(tmp_path, monkeypatch):
    """Additive: three nullable columns and a table the previous release (at 0036) never reads. Every existing account
    that finished the placement reads kana (never shown the onboarding), with no level chosen by the learner; one left
    before the end of its placement keeps no level (the onboarding); one with 100 reviews is past the offer."""
    db_path = tmp_path / "app.db"
    upgrade_to(db_path, monkeypatch, "0036")
    with sqlite3.connect(db_path) as c:
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (1, 's', 'B', 8, 1, '2026-12-01')")
        # Brian's friend: an account left at the start of its placement (no level is guessed for it).
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (3, 'f', 'L', 8, 0, '2026-12-05')")
        # An account with 100 reviews: past the offer, its reviews never counted again.
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (4, 'b', 'Br', 8, 1, '2026-11-01')")
        c.executemany("INSERT INTO review_logs (user_id, card_id, rating, reviewed_at, due_after, stability_after) "
                      "VALUES (4, 1, 3, '2026-12-01', '2026-12-02', 1.0)", [()] * 100)
    upgrade_to(db_path, monkeypatch, "0037")
    with sqlite3.connect(db_path) as c:
        rows = c.execute("SELECT id, kana_level, level_set_at, level_offer FROM users ORDER BY id").fetchall()
        assert rows == [(1, "kana", None, None), (3, None, None, None), (4, "kana", None, "past")]
        cols = {r[1] for r in c.execute("PRAGMA table_info(kana_cards)")}
        assert {"user_id", "char", "mode", "state", "due", "reviews", "lapses", "introduced_at"} <= cols
        c.execute("INSERT INTO kana_cards (user_id, char, mode, state, due, reviews, lapses, introduced_at) "
                  "VALUES (1, 'あ', 'sound', 1, '2026-12-06', 0, 0, '2026-12-06')")
        with pytest.raises(sqlite3.IntegrityError):
            c.execute("INSERT INTO kana_cards (user_id, char, mode, state, due, reviews, lapses, introduced_at) "
                      "VALUES (1, 'あ', 'sound', 1, '2026-12-06', 0, 0, '2026-12-06')")
        # The previous release's code creates users without the new columns: they stay empty (a new account).
        c.execute("INSERT INTO users (id, sub, display_name, new_per_day, placement_done, created_at) "
                  "VALUES (2, 't', 'F', 8, 0, '2026-12-06')")
        assert c.execute("SELECT kana_level FROM users WHERE id = 2").fetchone() == (None,)
    downgrade_to(db_path, monkeypatch, "0036")
    with sqlite3.connect(db_path) as c:
        assert "kana_level" not in {r[1] for r in c.execute("PRAGMA table_info(users)")}
        assert "kana_cards" not in {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    upgrade_to_head(db_path, monkeypatch)
    assert applied_revision(db_path) == head_revision()

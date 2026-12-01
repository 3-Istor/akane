"""cards unique per (user, item, kind)

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-01

Kept apart from 0005 so it can be retried on its own. On PostgreSQL the new
unique index is built CONCURRENTLY outside a transaction: if that build fails,
it leaves an INVALID index behind, which the next attempt drops first. The old
UNIQUE (user_id, item_id) is dropped only once the new index is valid.

Compatible with v0.1.2 still running during the rollout: it inserts cards
without `kind` and gets 'meaning', and a word still has at most one meaning
card for a user, so its IntegrityError retries keep working.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: Union[str, Sequence[str], None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# v0.1.2 writes meaning cards only, so the guarantee it relies on (one card per
# word) still holds through the new index once the old constraint is gone.
squawk_ignore = ["ban-drop-constraint"]

# Name PostgreSQL gave the unnamed UNIQUE (user_id, item_id) of revision 0002.
OLD_UNIQUE_PG = "cards_user_id_item_id_key"
# Name the SQLite batch mode gives the same unnamed constraint when reflecting it.
OLD_UNIQUE_SQLITE = "uq_cards_user_id_item_id"
SQLITE_NAMING = {"uq": "uq_%(table_name)s_%(column_0_N_name)s"}
NEW_UNIQUE = "uq_cards_user_id_item_id_kind"

# The CONCURRENTLY build waits for older transactions to finish; it holds only a
# SHARE UPDATE EXCLUSIVE lock, which blocks no reads or writes, so it may wait
# longer than the 5 s set for the whole migration (env.py).
BUILD_LOCK_TIMEOUT = "60s"


def _is_postgres() -> bool:
    return op.get_context().dialect.name == "postgresql"


def _index_valid(bind) -> bool | None:
    """True or False when the index exists, None when it does not."""
    return bind.execute(
        sa.text(
            "SELECT i.indisvalid FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid "
            "WHERE c.relname = :name"
        ),
        {"name": NEW_UNIQUE},
    ).scalar()


def upgrade() -> None:
    if not _is_postgres():
        with op.batch_alter_table("cards", naming_convention=SQLITE_NAMING) as batch:
            batch.drop_constraint(OLD_UNIQUE_SQLITE, type_="unique")
        op.create_index(NEW_UNIQUE, "cards", ["user_id", "item_id", "kind"], unique=True)
        return

    # Offline (--sql, used by the migration lint) there is no database to ask.
    online = not op.get_context().as_sql
    with op.get_context().autocommit_block():
        bind = op.get_bind()
        if online and _index_valid(bind) is False:
            op.execute(f"DROP INDEX CONCURRENTLY IF EXISTS {NEW_UNIQUE}")
        op.execute(f"SET lock_timeout = '{BUILD_LOCK_TIMEOUT}'")
        try:
            op.create_index(
                NEW_UNIQUE,
                "cards",
                ["user_id", "item_id", "kind"],
                unique=True,
                postgresql_concurrently=True,
                if_not_exists=True,
            )
        finally:
            op.execute("RESET lock_timeout")
        if online and not _index_valid(bind):
            raise RuntimeError(f"{NEW_UNIQUE} is not valid; the old constraint is kept")
    # Short ACCESS EXCLUSIVE lock, bounded by the migration's lock_timeout.
    op.execute(f"ALTER TABLE cards DROP CONSTRAINT IF EXISTS {OLD_UNIQUE_PG}")


def downgrade() -> None:
    # The old constraint cannot hold once reading cards exist: drop them first.
    reading = "SELECT id FROM cards WHERE kind <> 'meaning'"
    op.execute(f"DELETE FROM answer_logs WHERE card_id IN ({reading})")
    op.execute(f"DELETE FROM review_logs WHERE card_id IN ({reading})")
    op.execute("DELETE FROM cards WHERE kind <> 'meaning'")
    op.drop_index(NEW_UNIQUE, table_name="cards")
    if _is_postgres():
        op.create_unique_constraint(OLD_UNIQUE_PG, "cards", ["user_id", "item_id"])
    else:
        with op.batch_alter_table("cards") as batch:
            batch.create_unique_constraint(OLD_UNIQUE_SQLITE, ["user_id", "item_id"])

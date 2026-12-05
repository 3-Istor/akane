"""JLPT: one answer per item and test (a double tap recorded the same answer twice)

Revision ID: 0025
Revises: 0024
Create Date: 2026-12-05

A double tap on "Valider" could store two rows for the same question of a test. The duplicates already there are
removed (the first answer is kept; a few rows at most), then a unique index on (attempt_id, item_id) makes the answer
endpoint idempotent. Drill answers have no attempt (NULL), and NULLs never collide in a unique index, so drills are
not affected. On PostgreSQL the index is built CONCURRENTLY outside a transaction; an INVALID one left by a failed
build is dropped first.

Compatible with the previous release during the rollout: it never asks a test the same item twice, so it writes no
row the index refuses, except the double tap it would have duplicated, which now fails instead.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0025"
down_revision: Union[str, Sequence[str], None] = "0024"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

INDEX = "uq_jlpt_responses_attempt_id_item_id"
# The CONCURRENTLY build waits for older transactions to finish (see 0006).
BUILD_LOCK_TIMEOUT = "60s"

DEDUPE = (
    "DELETE FROM jlpt_responses WHERE attempt_id IS NOT NULL AND id NOT IN ("
    "SELECT MIN(id) FROM jlpt_responses WHERE attempt_id IS NOT NULL GROUP BY attempt_id, item_id)"
)


def _is_postgres() -> bool:
    return op.get_context().dialect.name == "postgresql"


def _index_valid(bind) -> bool | None:
    return bind.execute(
        sa.text(
            "SELECT i.indisvalid FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid WHERE c.relname = :name"
        ),
        {"name": INDEX},
    ).scalar()


def upgrade() -> None:
    if not _is_postgres():
        op.execute(DEDUPE)
        op.create_index(INDEX, "jlpt_responses", ["attempt_id", "item_id"], unique=True, if_not_exists=True)
        return
    online = not op.get_context().as_sql
    with op.get_context().autocommit_block():
        bind = op.get_bind()
        if online and _index_valid(bind) is False:
            op.execute(f"DROP INDEX CONCURRENTLY IF EXISTS {INDEX}")
        # Committed at once, just before the build (a double tap of the previous release could add one meanwhile:
        # the build then fails and the release stops, the old version running; a retry dedupes again).
        op.execute(DEDUPE)
        op.execute(f"SET lock_timeout = '{BUILD_LOCK_TIMEOUT}'")
        try:
            op.create_index(
                INDEX,
                "jlpt_responses",
                ["attempt_id", "item_id"],
                unique=True,
                postgresql_concurrently=True,
                if_not_exists=True,
            )
        finally:
            op.execute("RESET lock_timeout")
        if online and not _index_valid(bind):
            raise RuntimeError(f"{INDEX} is not valid")


def downgrade() -> None:
    op.drop_index(INDEX, table_name="jlpt_responses")

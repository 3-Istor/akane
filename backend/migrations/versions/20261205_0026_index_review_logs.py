"""review_logs: indexes on (user_id, reviewed_at) and (card_id)

Revision ID: 0026
Revises: 0025
Create Date: 2026-12-05

review_logs had no index but its primary key: Mon bilan, the stats, the session cap and the night digest read a
learner's log by time or one card's log, and scanned the whole table. Two plain indexes. On PostgreSQL they are built
CONCURRENTLY outside a transaction (as 0006 and 0025), so reviews keep being written during the build; an INVALID
index left by a failed build is dropped first.

Compatible with the previous release during the rollout: indexes only, no column changes.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0026"
down_revision: Union[str, Sequence[str], None] = "0025"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

INDEXES = (
    ("ix_review_logs_user_id_reviewed_at", ["user_id", "reviewed_at"]),
    ("ix_review_logs_card_id", ["card_id"]),
)
# The CONCURRENTLY build waits for older transactions to finish (see 0006).
BUILD_LOCK_TIMEOUT = "60s"


def _is_postgres() -> bool:
    return op.get_context().dialect.name == "postgresql"


def _index_valid(bind, name: str) -> bool | None:
    return bind.execute(
        sa.text(
            "SELECT i.indisvalid FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid WHERE c.relname = :name"
        ),
        {"name": name},
    ).scalar()


def upgrade() -> None:
    if not _is_postgres():
        for name, columns in INDEXES:
            op.create_index(name, "review_logs", columns, if_not_exists=True)
        return
    online = not op.get_context().as_sql
    with op.get_context().autocommit_block():
        bind = op.get_bind()
        for name, columns in INDEXES:
            if online and _index_valid(bind, name) is False:
                op.execute(f"DROP INDEX CONCURRENTLY IF EXISTS {name}")
            op.execute(f"SET lock_timeout = '{BUILD_LOCK_TIMEOUT}'")
            try:
                op.create_index(name, "review_logs", columns, postgresql_concurrently=True, if_not_exists=True)
            finally:
                op.execute("RESET lock_timeout")
            if online and not _index_valid(bind, name):
                raise RuntimeError(f"{name} is not valid")


def downgrade() -> None:
    for name, _ in reversed(INDEXES):
        op.drop_index(name, table_name="review_logs")

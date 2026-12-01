"""reading cards, typed answers

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-01

Compatible with v0.1.2 still running during the rollout: it inserts cards
without `kind` and gets 'meaning', and a word still has at most one meaning
card for a user, so its IntegrityError retries keep working.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: Union[str, Sequence[str], None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# The old UNIQUE (user_id, item_id) is dropped only after the unique index on
# (user_id, item_id, kind) exists. v0.1.2 writes meaning cards only, so the
# guarantee it relies on (one card per word) still holds through the new index.
squawk_ignore = ["ban-drop-constraint"]

# Name PostgreSQL gave the unnamed UNIQUE (user_id, item_id) of revision 0002.
OLD_UNIQUE_PG = "cards_user_id_item_id_key"
# Name the SQLite batch mode gives the same unnamed constraint when reflecting it.
OLD_UNIQUE_SQLITE = "uq_cards_user_id_item_id"
SQLITE_NAMING = {"uq": "uq_%(table_name)s_%(column_0_N_name)s"}
NEW_UNIQUE = "uq_cards_user_id_item_id_kind"


def _is_postgres() -> bool:
    return op.get_context().dialect.name == "postgresql"


def upgrade() -> None:
    op.add_column(
        "cards", sa.Column("kind", sa.String(16), nullable=False, server_default="meaning")
    )
    op.add_column(
        "users", sa.Column("reading_per_day", sa.Integer(), nullable=False, server_default="5")
    )
    op.create_table(
        "answer_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("card_id", sa.Integer(), sa.ForeignKey("cards.id"), nullable=False),
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("items.id"), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("typed", sa.String(40), nullable=False),
        sa.Column("normalized", sa.String(40), nullable=False),
        sa.Column("verdict", sa.String(8), nullable=False),
        sa.Column("confused_with_item_id", sa.Integer(), sa.ForeignKey("items.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_answer_logs_user_id_created_at", "answer_logs", ["user_id", "created_at"])

    if _is_postgres():
        # Build the new unique index without blocking writes, then drop the old
        # constraint (a short ACCESS EXCLUSIVE lock, bounded by lock_timeout).
        with op.get_context().autocommit_block():
            op.create_index(
                NEW_UNIQUE,
                "cards",
                ["user_id", "item_id", "kind"],
                unique=True,
                postgresql_concurrently=True,
                if_not_exists=True,
            )
        op.execute(f"ALTER TABLE cards DROP CONSTRAINT IF EXISTS {OLD_UNIQUE_PG}")
    else:
        with op.batch_alter_table("cards", naming_convention=SQLITE_NAMING) as batch:
            batch.drop_constraint(OLD_UNIQUE_SQLITE, type_="unique")
        op.create_index(NEW_UNIQUE, "cards", ["user_id", "item_id", "kind"], unique=True)


def downgrade() -> None:
    # The old constraint cannot hold once reading cards exist: drop them first.
    op.drop_index("ix_answer_logs_user_id_created_at", table_name="answer_logs")
    op.drop_table("answer_logs")
    reading = "SELECT id FROM cards WHERE kind <> 'meaning'"
    op.execute(f"DELETE FROM review_logs WHERE card_id IN ({reading})")
    op.execute("DELETE FROM cards WHERE kind <> 'meaning'")
    op.drop_index(NEW_UNIQUE, table_name="cards")
    if _is_postgres():
        op.create_unique_constraint(OLD_UNIQUE_PG, "cards", ["user_id", "item_id"])
        op.drop_column("cards", "kind")
    else:
        with op.batch_alter_table("cards") as batch:
            batch.create_unique_constraint(OLD_UNIQUE_SQLITE, ["user_id", "item_id"])
            batch.drop_column("kind")
    op.drop_column("users", "reading_per_day")

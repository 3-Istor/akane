"""reading cards, typed answers (additive part)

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

# Additive changes only, in one transaction. The unique key moves to
# (user_id, item_id, kind) in 0006, so a failure there leaves this one applied
# and a retry redoes only that step.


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


def downgrade() -> None:
    op.drop_index("ix_answer_logs_user_id_created_at", table_name="answer_logs")
    op.drop_table("answer_logs")
    if _is_postgres():
        op.drop_column("cards", "kind")
    else:
        with op.batch_alter_table("cards") as batch:
            batch.drop_column("kind")
    op.drop_column("users", "reading_per_day")

"""labo: usage events, per-user test flags, golden error and hint columns

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-02

A new table and nullable columns only: the previous release never reads them,
and its inserts leave them empty.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: Union[str, Sequence[str], None] = "0008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(24), nullable=False),
        sa.Column("feature", sa.String(40), nullable=True),
        sa.Column("props", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_events_created_at", "events", ["created_at"])
    op.create_index("ix_events_name_created_at", "events", ["name", "created_at"])
    op.create_index("ix_events_user_id_created_at", "events", ["user_id", "created_at"])
    op.add_column("users", sa.Column("flags", sa.JSON(), nullable=True))
    op.add_column("answer_logs", sa.Column("confident", sa.Boolean(), nullable=True))
    op.add_column("answer_logs", sa.Column("first_typed", sa.String(40), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("answer_logs") as batch:
        batch.drop_column("first_typed")
        batch.drop_column("confident")
    with op.batch_alter_table("users") as batch:
        batch.drop_column("flags")
    op.drop_index("ix_events_user_id_created_at", table_name="events")
    op.drop_index("ix_events_name_created_at", table_name="events")
    op.drop_index("ix_events_created_at", table_name="events")
    op.drop_table("events")

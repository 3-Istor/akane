"""kon, veillée, survie: evening vigils and the private expedition log

Revision ID: 0014
Revises: 0012
Create Date: 2026-12-02

New tables only: the previous release never reads them. Built at the same time as
another batch that adds 0013; down_revision is "0012" for now and is re-chained onto
0013 when the two are merged. The survival word pack arrives through the content sync
(items of kind "pack"), not through this migration.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0014"
down_revision: Union[str, Sequence[str], None] = "0012"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "vigils",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("item_ids", sa.JSON(), nullable=False),
        sa.Column("done_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("morning_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("user_id", "day", name="uq_vigils_user_id_day"),
    )
    op.create_table(
        "expedition_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("words", sa.JSON(), nullable=False),
        sa.Column("note", sa.String(200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_expedition_logs_user_id_created_at", "expedition_logs", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_expedition_logs_user_id_created_at", table_name="expedition_logs")
    op.drop_table("expedition_logs")
    op.drop_table("vigils")

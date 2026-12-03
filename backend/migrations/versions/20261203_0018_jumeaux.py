"""les jumeaux: each learner's calendar per group of look-alike words, and the rounds played

Revision ID: 0018
Revises: 0016
Create Date: 2026-12-03

New tables only: the previous release never reads them. Chained onto 0016 for now: another batch may add 0017;
whichever merges second rechains its down_revision onto the other.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0018"
down_revision: Union[str, Sequence[str], None] = "0016"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "twin_groups",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("key", sa.String(200), nullable=False),
        sa.Column("step", sa.Integer(), nullable=False),
        sa.Column("due", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "key", name="uq_twin_groups_user_id_key"),
    )
    op.create_table(
        "twin_rounds",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("key", sa.String(200), nullable=False),
        sa.Column("source", sa.String(8), nullable=False),
        sa.Column("total", sa.Integer(), nullable=False),
        sa.Column("correct", sa.Integer(), nullable=False),
        sa.Column("answers", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_twin_rounds_user_id_created_at", "twin_rounds", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_twin_rounds_user_id_created_at", table_name="twin_rounds")
    op.drop_table("twin_rounds")
    op.drop_table("twin_groups")

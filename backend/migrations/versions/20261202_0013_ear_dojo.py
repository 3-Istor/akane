"""ear dojo: one row per listening trial

Revision ID: 0013
Revises: 0009
Create Date: 2026-12-02

A new table only: the previous release never reads it. Numbered 0013 and chained
to 0009 for now; other branches add 0010 to 0012, so down_revision is re-chained
to the last of them when this branch is merged.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0013"
down_revision: Union[str, Sequence[str], None] = "0009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ear_trials",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("pair_id", sa.String(80), nullable=False),
        sa.Column("contrast", sa.String(20), nullable=False),
        sa.Column("kind", sa.String(8), nullable=False),
        sa.Column("voice", sa.String(24), nullable=True),
        sa.Column("target", sa.String(40), nullable=False),
        sa.Column("answer", sa.String(40), nullable=False),
        sa.Column("correct", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ear_trials_user_id_created_at", "ear_trials", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_ear_trials_user_id_created_at", table_name="ear_trials")
    op.drop_table("ear_trials")

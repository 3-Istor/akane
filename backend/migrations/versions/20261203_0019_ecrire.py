"""écrire pour de vrai: per-character handwriting misses

Revision ID: 0019
Revises: 0016
Create Date: 2026-12-03

Additive: a new table, which the previous release never reads.
Chained onto 0016 for now: other batches may add 0017 and 0018; whichever merges later rechains its
down_revision onto the last migration of main.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0019"
down_revision: Union[str, Sequence[str], None] = "0016"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "writing_chars",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("char", sa.String(4), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("misses", sa.Integer(), nullable=False),
        sa.Column("streak", sa.Integer(), nullable=False),
        sa.Column("last_missed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "char", name="uq_writing_chars_user_id_char"),
    )


def downgrade() -> None:
    op.drop_table("writing_chars")

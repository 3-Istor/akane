"""temps passé: active seconds per learner, Paris day and activity

Revision ID: 0023
Revises: 0022
Create Date: 2026-12-05

Additive: one new table, which the previous release never reads. Chained onto 0022 (traces de la boucle de nuit).
If another 0023 is merged first, rechain this one onto it (and rename it 0024).
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0023"
down_revision: Union[str, Sequence[str], None] = "0022"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "time_spent",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("activity", sa.String(20), nullable=False),
        sa.Column("seconds", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "day", "activity", name="uq_time_spent_user_id_day_activity"),
    )


def downgrade() -> None:
    op.drop_table("time_spent")

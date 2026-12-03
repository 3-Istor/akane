"""parler pour de vrai: the learner's last self-rating per scene task

Revision ID: 0020
Revises: 0016
Create Date: 2026-12-03

Additive: one new table, which the previous release never reads. Chained onto 0016 for now:
other batches add 0015, 0017... in parallel; whichever merges later rechains its down_revision.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0020"
down_revision: Union[str, Sequence[str], None] = "0016"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "scene_practice",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("scene", sa.String(80), nullable=False),
        sa.Column("task", sa.String(40), nullable=False),
        sa.Column("rating", sa.String(12), nullable=False),
        sa.Column("correct", sa.Boolean(), nullable=True),
        sa.Column("mode", sa.String(8), nullable=False),
        sa.Column("tries", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "scene", "task", name="uq_scene_practice_user_id_scene_task"),
    )


def downgrade() -> None:
    op.drop_table("scene_practice")

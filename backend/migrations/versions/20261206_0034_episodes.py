"""les épisodes: one row per learner and episode seen (begun, finished, last played, how many plays), for the weekly rhythm of the
lore's episodes (docs/superpowers/specs/2026-12-06-episodes-design.md)

Revision ID: 0034
Revises: 0033
Create Date: 2026-12-06

Additive: one new table, which the previous release never reads.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0034"
down_revision: Union[str, Sequence[str], None] = "0033"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "episode_views",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("episode_id", sa.String(60), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("played_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("plays", sa.Integer(), nullable=False),
        sa.UniqueConstraint("user_id", "episode_id"),
    )


def downgrade() -> None:
    op.drop_table("episode_views")

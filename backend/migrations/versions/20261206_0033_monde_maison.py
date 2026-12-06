"""le monde, ma maison: the world's writes per learner, kept a few minutes for the rate limit of the quests' steps
and the house's layouts (the house itself lives in world_items' room, x, y and rot, there since 0032)

Revision ID: 0033
Revises: 0032
Create Date: 2026-12-06

Additive: one new table, which the previous release never reads.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0033"
down_revision: Union[str, Sequence[str], None] = "0032"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "world_actions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("kind", sa.String(12), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_world_actions_user_id_created_at", "world_actions", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_world_actions_user_id_created_at", table_name="world_actions")
    op.drop_table("world_actions")

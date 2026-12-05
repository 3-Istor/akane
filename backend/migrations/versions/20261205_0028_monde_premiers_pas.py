"""le monde, premiers pas: where each learner's avatar stands in the world and how far the prologue went

Revision ID: 0028
Revises: 0027
Create Date: 2026-12-05

Additive: one new table, which the previous release never reads. Chained onto 0027 (plafond de la séance).
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0028"
down_revision: Union[str, Sequence[str], None] = "0027"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "world_players",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("zone", sa.String(40), nullable=False),
        sa.Column("x", sa.Integer(), nullable=False),
        sa.Column("y", sa.Integer(), nullable=False),
        sa.Column("facing", sa.String(1), nullable=False),
        sa.Column("hidden", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("house_public", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("progress", sa.JSON(), nullable=True),
        sa.Column("emote", sa.String(20), nullable=True),
        sa.Column("emote_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_world_players_zone_seen_at", "world_players", ["zone", "seen_at"])


def downgrade() -> None:
    op.drop_index("ix_world_players_zone_seen_at", table_name="world_players")
    op.drop_table("world_players")

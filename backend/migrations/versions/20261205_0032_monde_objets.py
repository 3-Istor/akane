"""le monde, quêtes, objets et mots: each learner's objects (the inventory of the world)

Revision ID: 0032
Revises: 0029
Create Date: 2026-12-05

Additive: one new table, which the previous release never reads. Chained onto 0029 (le carnet de Kon); another
open branch adds 0030 (and maybe 0031): rechain this one onto the head of main at merge.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0032"
down_revision: Union[str, Sequence[str], None] = "0029"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "world_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("item_id", sa.String(40), nullable=False),
        sa.Column("source", sa.String(80), nullable=False),
        sa.Column("acquired_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("room", sa.String(40), nullable=True),
        sa.Column("x", sa.Integer(), nullable=True),
        sa.Column("y", sa.Integer(), nullable=True),
        sa.Column("rot", sa.Integer(), nullable=True),
    )
    op.create_index("ix_world_items_user_id", "world_items", ["user_id"])
    op.create_index("ix_world_items_user_item", "world_items", ["user_id", "item_id"])


def downgrade() -> None:
    op.drop_index("ix_world_items_user_item", table_name="world_items")
    op.drop_index("ix_world_items_user_id", table_name="world_items")
    op.drop_table("world_items")

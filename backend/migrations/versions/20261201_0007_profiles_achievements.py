"""profiles and achievements

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-01

Two new tables only: the previous release never reads them.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: Union[str, Sequence[str], None] = "0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "profiles",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("nickname", sa.String(40), nullable=True),
        sa.Column("character", sa.String(20), nullable=False, server_default="kon"),
        sa.Column("bandana", sa.String(20), nullable=False, server_default="vermillon"),
        sa.Column("accessory", sa.String(20), nullable=True),
        sa.Column("background", sa.String(30), nullable=False, server_default="sanctuaire"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "achievements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("key", sa.String(40), nullable=False),
        sa.Column("unlocked_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "key", name="uq_achievements_user_id_key"),
    )


def downgrade() -> None:
    op.drop_table("achievements")
    op.drop_table("profiles")

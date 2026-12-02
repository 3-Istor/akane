"""boucle de nuit: learners chosen for a plan prepared at night, and the plans

Revision ID: 0016
Revises: 0014
Create Date: 2026-12-02

Additive: a column with a server default and a new table, which the previous release never reads.
Chained onto 0014 for now: another batch may add 0015; whichever merges second rechains its
down_revision onto the other.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0016"
down_revision: Union[str, Sequence[str], None] = "0014"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("ai_plan", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_table(
        "night_plans",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("focus_item_ids", sa.JSON(), nullable=False),
        sa.Column("story_slug", sa.String(255), nullable=True),
        sa.Column("blocks", sa.JSON(), nullable=False),
        sa.Column("message_fr", sa.String(300), nullable=False),
        sa.Column("message_en", sa.String(300), nullable=False),
        sa.Column("rationale", sa.String(220), nullable=False),
        sa.Column("est_tokens", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("user_id", "day", name="uq_night_plans_user_id_day"),
    )


def downgrade() -> None:
    op.drop_table("night_plans")
    with op.batch_alter_table("users") as batch:
        batch.drop_column("ai_plan")

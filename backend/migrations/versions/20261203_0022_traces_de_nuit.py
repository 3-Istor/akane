"""traces de la boucle de nuit: the digest served, the plan saved, the instructions version and the model

Revision ID: 0022
Revises: 0021
Create Date: 2026-12-03

Additive: one new table, which the previous release never reads. Chained onto 0021 (écrire, pas à pas).
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0022"
down_revision: Union[str, Sequence[str], None] = "0021"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "night_traces",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("digest", sa.JSON(), nullable=True),
        sa.Column("plan_id", sa.Integer(), sa.ForeignKey("night_plans.id"), nullable=True),
        sa.Column("plan", sa.JSON(), nullable=True),
        sa.Column("prompt_version", sa.String(40), nullable=True),
        sa.Column("model", sa.String(60), nullable=True),
        sa.Column("est_tokens", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("saved_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_night_traces_user_id_day", "night_traces", ["user_id", "day"])
    op.create_index("ix_night_traces_created_at", "night_traces", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_night_traces_created_at", table_name="night_traces")
    op.drop_index("ix_night_traces_user_id_day", table_name="night_traces")
    op.drop_table("night_traces")

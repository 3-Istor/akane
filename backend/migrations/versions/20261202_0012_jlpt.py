"""jlpt: adaptive test attempts and answers to the JLPT bank

Revision ID: 0012
Revises: 0009
Create Date: 2026-12-02

New tables only: the previous release never reads them. Numbered 0012 so that the
two batches built at the same time (0010, 0011) keep their numbers; when they are
merged first, down_revision moves to the last of them.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0012"
down_revision: Union[str, Sequence[str], None] = "0009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "jlpt_attempts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("seed", sa.Integer(), nullable=False),
        sa.Column("avoid", sa.JSON(), nullable=False),
        sa.Column("pending_item", sa.String(40), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("theta", sa.Float(), nullable=True),
        sa.Column("se", sa.Float(), nullable=True),
        sa.Column("result", sa.JSON(), nullable=True),
    )
    op.create_index("ix_jlpt_attempts_user_id_started_at", "jlpt_attempts", ["user_id", "started_at"])
    op.create_table(
        "jlpt_responses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("attempt_id", sa.Integer(), sa.ForeignKey("jlpt_attempts.id"), nullable=True),
        sa.Column("mode", sa.String(8), nullable=False),
        sa.Column("item_id", sa.String(40), nullable=False),
        sa.Column("level", sa.String(2), nullable=False),
        sa.Column("section", sa.String(8), nullable=False),
        sa.Column("b", sa.Float(), nullable=False),
        sa.Column("choice", sa.Integer(), nullable=True),
        sa.Column("correct", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_jlpt_responses_user_id_created_at", "jlpt_responses", ["user_id", "created_at"])
    op.create_index("ix_jlpt_responses_attempt_id", "jlpt_responses", ["attempt_id"])


def downgrade() -> None:
    op.drop_index("ix_jlpt_responses_attempt_id", table_name="jlpt_responses")
    op.drop_index("ix_jlpt_responses_user_id_created_at", table_name="jlpt_responses")
    op.drop_table("jlpt_responses")
    op.drop_index("ix_jlpt_attempts_user_id_started_at", table_name="jlpt_attempts")
    op.drop_table("jlpt_attempts")

"""lire mieux: story quiz and mystery, story answers

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-02

A new table and nullable columns only: the previous release never reads them,
and its inserts leave them empty.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: Union[str, Sequence[str], None] = "0009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("stories", sa.Column("quiz", sa.JSON(), nullable=True))
    op.add_column("stories", sa.Column("mystery", sa.JSON(), nullable=True))
    op.create_table(
        "story_answers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("story_id", sa.Integer(), sa.ForeignKey("stories.id"), nullable=False),
        sa.Column("phase", sa.String(8), nullable=False),
        sa.Column("ref", sa.String(60), nullable=False),
        sa.Column("choice", sa.Integer(), nullable=False),
        sa.Column("correct", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_story_answers_user_id_created_at", "story_answers", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_story_answers_user_id_created_at", table_name="story_answers")
    op.drop_table("story_answers")
    with op.batch_alter_table("stories") as batch:
        batch.drop_column("mystery")
        batch.drop_column("quiz")

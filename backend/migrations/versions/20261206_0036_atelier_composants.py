"""l'atelier des composants: each learner's calendar per kanji component learned, the lessons and rounds played, and
the learner's own memory stories for kanji (docs/superpowers/specs/2026-12-06-atelier-composants-design.md)

Revision ID: 0036
Revises: 0034
Create Date: 2026-12-06

New tables only: the previous release never reads them. Numbered 0036 after the 0035 of the writing path (PR #62,
branch ecrire-parcours); chained on 0034 while that one is not on main: rechain on 0035 once it lands.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0036"
down_revision: Union[str, Sequence[str], None] = "0034"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "component_progress",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("component", sa.String(8), nullable=False),
        sa.Column("step", sa.Integer(), nullable=False),
        sa.Column("due", sa.DateTime(timezone=True), nullable=False),
        sa.Column("learned_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "component", name="uq_component_progress_user_id_component"),
    )
    op.create_table(
        "component_rounds",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("component", sa.String(8), nullable=False),
        sa.Column("kind", sa.String(8), nullable=False),
        sa.Column("source", sa.String(8), nullable=False),
        sa.Column("total", sa.Integer(), nullable=False),
        sa.Column("correct", sa.Integer(), nullable=False),
        sa.Column("answers", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_component_rounds_user_id_created_at", "component_rounds", ["user_id", "created_at"])
    op.create_table(
        "kanji_stories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("kanji", sa.String(4), nullable=False),
        sa.Column("text", sa.String(200), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "kanji", name="uq_kanji_stories_user_id_kanji"),
    )


def downgrade() -> None:
    op.drop_table("kanji_stories")
    op.drop_index("ix_component_rounds_user_id_created_at", table_name="component_rounds")
    op.drop_table("component_rounds")
    op.drop_table("component_progress")

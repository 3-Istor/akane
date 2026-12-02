"""village: messages of la place, reactions, idea box and its votes

Revision ID: 0011
Revises: 0009
Create Date: 2026-12-02

New tables only: the previous release never reads them. (The reading batch
uses 0010 at the same time; the two are chained when merged.)
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0011"
down_revision: Union[str, Sequence[str], None] = "0009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "messages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("sticker", sa.String(40), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
    )
    op.create_index("ix_messages_user_id_created_at", "messages", ["user_id", "created_at"])
    op.create_index("ix_messages_deleted_at", "messages", ["deleted_at"])
    op.create_table(
        "reactions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("target", sa.String(40), nullable=False),
        sa.Column("reaction", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "target", "reaction", name="uq_reactions_user_id_target_reaction"),
    )
    op.create_index("ix_reactions_target", "reactions", ["target"])
    op.create_table(
        "ideas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("category", sa.String(20), nullable=True),
        sa.Column("mood", sa.String(20), nullable=True),
        sa.Column("screen", sa.String(40), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="nouvelle"),
        sa.Column("status_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ideas_user_id_created_at", "ideas", ["user_id", "created_at"])
    op.create_table(
        "idea_votes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("idea_id", sa.Integer(), sa.ForeignKey("ideas.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("idea_id", "user_id", name="uq_idea_votes_idea_id_user_id"),
    )


def downgrade() -> None:
    op.drop_table("idea_votes")
    op.drop_index("ix_ideas_user_id_created_at", table_name="ideas")
    op.drop_table("ideas")
    op.drop_index("ix_reactions_target", table_name="reactions")
    op.drop_table("reactions")
    op.drop_index("ix_messages_deleted_at", table_name="messages")
    op.drop_index("ix_messages_user_id_created_at", table_name="messages")
    op.drop_table("messages")

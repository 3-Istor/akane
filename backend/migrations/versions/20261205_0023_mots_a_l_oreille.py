"""mots connus à l'oreille: words ticked "Je connais le mot, pas le kanji" at the end of a story

Revision ID: 0023
Revises: 0022
Create Date: 2026-12-05

Additive: one new table, which the previous release never reads. Chained onto 0022 (traces de la boucle de nuit).
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0023"
down_revision: Union[str, Sequence[str], None] = "0022"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ear_words",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("items.id"), nullable=False),
        sa.Column("story_id", sa.Integer(), sa.ForeignKey("stories.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "item_id", name="uq_ear_words_user_id_item_id"),
    )


def downgrade() -> None:
    op.drop_table("ear_words")

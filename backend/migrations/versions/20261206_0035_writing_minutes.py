"""users.writing_minutes: minutes of handwriting offered in the day's session (0: never; 5, 10, 15), 15 by default

Revision ID: 0035
Revises: 0034
Create Date: 2026-12-06

Écrire, le parcours (docs/superpowers/specs/2026-12-06-ecrire-parcours-design.md): after the cards, the session offers
a short writing slot (the handwriting cards due, then a few new kanji, an expression and a sentence) up to this budget,
always skippable. Additive: one column with a server default, which the previous release never reads.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0035"
down_revision: Union[str, Sequence[str], None] = "0034"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("writing_minutes", sa.Integer(), nullable=False, server_default="15"))


def downgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.drop_column("writing_minutes")

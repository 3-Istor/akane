"""english: translated content columns and the learner's language

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-02

Nullable columns only: the previous release never reads them, and its inserts
leave them empty.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: Union[str, Sequence[str], None] = "0007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("language", sa.String(2), nullable=True))
    op.add_column("items", sa.Column("meaning_en", sa.String(255), nullable=True))
    op.add_column("items", sa.Column("example_en", sa.Text(), nullable=True))
    op.add_column("stories", sa.Column("title_en", sa.String(255), nullable=True))
    op.add_column("stories", sa.Column("translation_en", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("stories") as batch:
        batch.drop_column("translation_en")
        batch.drop_column("title_en")
    with op.batch_alter_table("items") as batch:
        batch.drop_column("example_en")
        batch.drop_column("meaning_en")
    with op.batch_alter_table("users") as batch:
        batch.drop_column("language")

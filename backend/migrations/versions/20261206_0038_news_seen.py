"""users.news_seen: the ids of the entries of Les nouveautés already seen, so the count of new ones follows the learner
across devices (docs/superpowers/specs/2026-12-06-nouveautes-design.md)

Revision ID: 0038
Revises: 0037
Create Date: 2026-12-06

Additive: one nullable column, which the previous release never reads. Chained onto 0037 (les débutants).
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0038"
down_revision: Union[str, Sequence[str], None] = "0037"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("news_seen", sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.drop_column("news_seen")

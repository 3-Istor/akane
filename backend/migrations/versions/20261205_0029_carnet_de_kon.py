"""le carnet de Kon: what the night agent noticed, checked and counted by the server, kept with its plan

Revision ID: 0029
Revises: 0028
Create Date: 2026-12-05

Additive: one nullable column, which the previous release never reads (its save_plan leaves it null).
Chained onto 0028 (le monde, premiers pas).
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0029"
down_revision: Union[str, Sequence[str], None] = "0028"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("night_plans", sa.Column("findings", sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column("night_plans", "findings")

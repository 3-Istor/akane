"""users.map_focus: "Découvrir des mots d'ici" and "Raviver" on the map of districts (Les quartiers du sanctuaire)

Revision ID: 0030
Revises: 0028
Create Date: 2026-12-05

JSON, null by default: {"discover": {"theme", "tier", "until"}, "revive": {"theme", "day"}}, read by
POST /api/session/start (new words of that district first within the quota; its due cards first, never a card that
is not due). Additive: a nullable column the previous release never reads. Chained on 0028; rechain on 0029 if the
`carnet` branch lands first.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0030"
down_revision: Union[str, Sequence[str], None] = "0028"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("map_focus", sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.drop_column("map_focus")

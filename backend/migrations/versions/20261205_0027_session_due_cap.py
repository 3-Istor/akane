"""users.session_due_cap: the day's due cards served at most (30, 60, 100, or 0 for no limit), 60 by default

Revision ID: 0027
Revises: 0026
Create Date: 2026-12-05

After a break the session served up to 200 due cards ("1 / 71"): about 15 minutes is the promise, so the day's
due cards are capped and the rest stays due for the next days (FSRS is not touched). Additive: one column with a
server default, which the previous release never reads.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0027"
down_revision: Union[str, Sequence[str], None] = "0026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("session_due_cap", sa.Integer(), nullable=False, server_default="60"))


def downgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.drop_column("session_due_cap")

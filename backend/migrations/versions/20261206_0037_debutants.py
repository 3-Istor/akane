"""débutants: where a learner stands with the kana (users.kana_level, level_set_at, level_offer) and the cards of the
chemin des kana (kana_cards) (docs/superpowers/specs/2026-12-06-debutants-design.md)

Revision ID: 0037
Revises: 0036
Create Date: 2026-12-06

Three nullable columns and a new table: the previous release never reads them. Every existing account that finished
the placement is backfilled "kana" (they read kana, as Brian does) with level_set_at left empty: none is ever shown the
onboarding, and only those with little history are offered it gently. An account left before the end of its
placement (a beginner stopped by it) keeps no level and gets the onboarding. An account with 100 reviews or more is
marked past the offer (level_offer 'past'), so its GET /api/me never counts them. Chained onto 0036 (atelier des
composants); rechain if another 0037 lands first.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0037"
down_revision: Union[str, Sequence[str], None] = "0036"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("kana_level", sa.String(8), nullable=True))
        batch.add_column(sa.Column("level_set_at", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("level_offer", sa.String(10), nullable=True))
    op.execute(sa.text("UPDATE users SET kana_level = 'kana' WHERE placement_done = :done").bindparams(done=True))
    # Past the offer (100 reviews or more, as kana_path.OFFER_MAX_REVIEWS): GET /api/me never counts their reviews.
    op.execute("UPDATE users SET level_offer = 'past' WHERE (SELECT COUNT(*) FROM review_logs "
               "WHERE review_logs.user_id = users.id) >= 100")
    op.create_table(
        "kana_cards",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("char", sa.String(8), nullable=False),
        sa.Column("mode", sa.String(8), nullable=False),
        sa.Column("state", sa.Integer(), nullable=False),
        sa.Column("step", sa.Integer(), nullable=True),
        sa.Column("stability", sa.Float(), nullable=True),
        sa.Column("difficulty", sa.Float(), nullable=True),
        sa.Column("due", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_review", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviews", sa.Integer(), nullable=False),
        sa.Column("lapses", sa.Integer(), nullable=False),
        sa.Column("introduced_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "char", "mode", name="uq_kana_cards_user_id_char_mode"),
    )


def downgrade() -> None:
    op.drop_table("kana_cards")
    with op.batch_alter_table("users") as batch:
        batch.drop_column("level_offer")
        batch.drop_column("level_set_at")
        batch.drop_column("kana_level")

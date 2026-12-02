# ===== Yeh file kya karti hai =====
# Migration 10: coding_problems ab ek SHARED, verified problem bank hai (app/coding_bank se seed hota hai):
#   origin = 'authentic' (LeetCode/GfG classic, source link ke saath) ya 'ai_generated' (AI ka original problem).
#   examples (explanation ke saath), hints, tags, source_name/source_url naye columns.
# Purane per-user template-generated problems (owner_user_id wale) hata diye - unke statements kamzor the.
# coding_set_items ab seedha bank ki problems ko point karta hai (har set = 25 authentic + 25 AI-generated).

"""Shared verified coding bank: origin/source/examples/hints; drop per-user generated problems.

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-02
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Old template-generated problems (one copy per user) and every set built from them.
    op.execute("DELETE FROM coding_set_items")
    op.execute("DELETE FROM coding_problems WHERE owner_user_id IS NOT NULL")
    op.drop_index("ix_coding_problems_owner_user_id", table_name="coding_problems")
    op.drop_column("coding_problems", "generator")
    op.drop_column("coding_problems", "owner_user_id")

    op.add_column("coding_problems", sa.Column("origin", sa.Text, nullable=False, server_default="ai_generated"))
    op.add_column("coding_problems", sa.Column("source_name", sa.Text, nullable=True))
    op.add_column("coding_problems", sa.Column("source_url", sa.Text, nullable=True))
    op.add_column("coding_problems", sa.Column("examples", pg.JSONB, nullable=False, server_default="[]"))
    op.add_column("coding_problems", sa.Column("hints", pg.JSONB, nullable=False, server_default="[]"))
    op.add_column("coding_problems", sa.Column("tags", pg.JSONB, nullable=False, server_default="[]"))
    op.create_check_constraint("ck_coding_problems_origin", "coding_problems", "origin IN ('authentic', 'ai_generated')")
    op.create_index("ix_coding_problems_origin_difficulty", "coding_problems", ["origin", "difficulty"])


def downgrade() -> None:
    op.drop_index("ix_coding_problems_origin_difficulty", table_name="coding_problems")
    op.drop_constraint("ck_coding_problems_origin", "coding_problems", type_="check")
    for col in ("tags", "hints", "examples", "source_url", "source_name", "origin"):
        op.drop_column("coding_problems", col)
    op.add_column(
        "coding_problems",
        sa.Column("owner_user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
    )
    op.add_column("coding_problems", sa.Column("generator", pg.JSONB, nullable=True))
    op.create_index("ix_coding_problems_owner_user_id", "coding_problems", ["owner_user_id"])

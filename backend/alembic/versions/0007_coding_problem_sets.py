# ===== Yeh file kya karti hai =====
# Migration 7: har user ke liye generated coding problems ke SETS (50-50 ke).
# coding_problems.owner_user_id = jis user ke liye problem bani (NULL = sabke liye curated problem).
# coding_problems.generator = {family, seed, version} - isi se tests dobara bante hain (DB me store nahi hote).
# coding_set_items = user ke set number N me kaunsi problem kis position pe hai.

"""Per-user generated coding problem sets.

Revision ID: 0007
Revises: 0006
Create Date: 2026-11-29
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "coding_problems",
        sa.Column("owner_user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
    )
    op.add_column("coding_problems", sa.Column("generator", pg.JSONB, nullable=True))
    op.create_index("ix_coding_problems_owner_user_id", "coding_problems", ["owner_user_id"])
    op.create_table(
        "coding_set_items",
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("set_number", sa.Integer, primary_key=True),
        sa.Column("position", sa.Integer, primary_key=True),
        sa.Column("problem_id", sa.Integer, sa.ForeignKey("coding_problems.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("coding_set_items")
    op.drop_index("ix_coding_problems_owner_user_id", table_name="coding_problems")
    op.drop_column("coding_problems", "generator")
    op.drop_column("coding_problems", "owner_user_id")

# ===== Yeh file kya karti hai =====
# Migration 12: admin ke AI coding generator ke liye. Generated problem pehle DRAFT (published = false) hota hai;
# admin preview karke publish karta hai. generation_meta = kisne banaya, kaunse checks pass hue.

"""Coding problem drafts from the admin AI generator.

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-02
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("coding_problems", sa.Column("published", sa.Boolean, nullable=False, server_default=sa.true()))
    op.add_column("coding_problems", sa.Column("generation_meta", pg.JSONB, nullable=True))


def downgrade() -> None:
    op.drop_column("coding_problems", "generation_meta")
    op.drop_column("coding_problems", "published")

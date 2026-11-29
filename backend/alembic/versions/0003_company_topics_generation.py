# ===== Yeh file kya karti hai =====
# Migration 3: company ka topic map, question pe "similar to" label, aur
# generated questions ke checks ka record. Seed questions ko honest label dena.

"""Company topic maps, 'similar to' labels, generation check records, honest seed labels.

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-26
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Company ka topic map: {"test_name", "sources_note", "sections": [{"name","category","topics":[...]}]}
    op.add_column("companies", sa.Column("topic_map", pg.JSONB))
    # Jaise "TCS NQT · Time and work" - matlab is TYPE ka question, exact question nahi.
    op.add_column("questions", sa.Column("similar_to", sa.Text))
    # Generator + har check ka result (structure, AI solve 1, AI solve 2, numeric check, duplicate check)
    op.add_column("questions", sa.Column("generation_meta", pg.JSONB))

    # Seed questions AI (Claude) ne likhe the aur kisi insaan ne review nahi kiye - honest label.
    op.execute(
        """
        UPDATE questions
        SET source_type = 'ai_generated',
            verification_status = 'unverified',
            license_note = 'AI-written practice question (PrepForge seed). Not a past recruitment question.'
        WHERE license_note = 'Original PrepForge AI practice content'
        """
    )


def downgrade() -> None:
    op.execute(
        """
        UPDATE questions
        SET source_type = 'original_practice',
            verification_status = 'verified',
            license_note = 'Original PrepForge AI practice content'
        WHERE license_note = 'AI-written practice question (PrepForge seed). Not a past recruitment question.'
        """
    )
    op.drop_column("questions", "generation_meta")
    op.drop_column("questions", "similar_to")
    op.drop_column("companies", "topic_map")

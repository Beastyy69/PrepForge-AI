# ===== Yeh file kya karti hai =====
# Migration 1: purani 'questions' table. IF NOT EXISTS - pehle se ho to kuch nahi badalta.

"""Baseline: the hand-made `questions` table from the pre-Alembic phase.

Uses CREATE TABLE IF NOT EXISTS so it is safe on databases that already
have this table (existing rows are untouched) and on empty databases.

Revision ID: 0001
Revises:
Create Date: 2026-11-25
"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS questions (
            id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            question_text text NOT NULL,
            topic text NOT NULL,
            difficulty text NOT NULL,
            source_type text NOT NULL,
            company text,
            recruitment_round text,
            source_url text,
            explanation text
        )
        """
    )


# User ka data ho sakta hai, isliye table kabhi auto-delete nahi karte.
def downgrade() -> None:
    # Never drop the baseline table automatically (it may hold user data).
    pass

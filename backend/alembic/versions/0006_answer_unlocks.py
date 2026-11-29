# ===== Yeh file kya karti hai =====
# Migration 6: student ne question ka answer submit kiya tabhi uska answer/explanation khulta hai.
# question_answer_unlocks = (user, question) jinke answer user dekh sakta hai.

"""Answer unlocks: a candidate sees a question's answer only after submitting an answer.

Revision ID: 0006
Revises: 0005
Create Date: 2026-11-29
"""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "question_answer_unlocks",
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("question_id", sa.Integer, sa.ForeignKey("questions.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("unlocked_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("question_answer_unlocks")

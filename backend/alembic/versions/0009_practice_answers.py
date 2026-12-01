# ===== Yeh file kya karti hai =====
# Migration 9: practice_answers.
# Question bank aur company topic practice me diya gaya har answer (sahi/galat) yahan save hota hai.
#   - analytics me "Practice" block isi se banta hai
#   - question "used" maana jaata hai (batch utilization) jab woh kisi test me diya gaya YA practice me answer hua
# question_id NULL = code-template variant (question table me save nahi hota), topic/category phir bhi rehte hain.

"""Practice answers from the question bank and company topic practice.

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-01
"""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "practice_answers",
        sa.Column("id", sa.Integer, sa.Identity(always=True), primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_id", sa.Integer, sa.ForeignKey("questions.id", ondelete="SET NULL")),
        sa.Column("context", sa.Text, nullable=False),
        sa.Column("topic", sa.Text, nullable=False),
        sa.Column("category", sa.Text, nullable=False),
        sa.Column("is_correct", sa.Boolean, nullable=False),
        sa.Column("answered_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("context IN ('bank','practice')", name="ck_practice_answers_context"),
    )
    op.create_index("ix_practice_answers_user_id", "practice_answers", ["user_id"])
    op.create_index("ix_practice_answers_question_id", "practice_answers", ["question_id"])


def downgrade() -> None:
    op.drop_index("ix_practice_answers_question_id", table_name="practice_answers")
    op.drop_index("ix_practice_answers_user_id", table_name="practice_answers")
    op.drop_table("practice_answers")

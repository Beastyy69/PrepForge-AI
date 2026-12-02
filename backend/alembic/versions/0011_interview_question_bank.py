# ===== Yeh file kya karti hai =====
# Migration 11: INTERVIEW ke liye alag question bank (MCQ `questions` table se alag).
#   interview_questions: har sawal (category = technical/hr/behavioural/managerial/ui_ux_design), origin
#       'authentic' (source link) ya 'ai_generated', key points, status reserve/active/retired, batch_id.
#   interview_question_batches: har category ka apna batch; target 60% AI / 40% authentic; ek category me ek
#       hi active batch. 90% sawal use ho jaayein to naya batch.
#   interview_question_uses: kaunsa sawal kis interview me kis user ko kab poocha gaya (usage + "already seen").

"""Separate interview question bank with per-category 60:40 batches and usage tracking.

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-02
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "interview_question_batches",
        sa.Column("id", sa.Integer, sa.Identity(always=True), primary_key=True),
        sa.Column("category", sa.Text, nullable=False),
        sa.Column("batch_number", sa.Integer, nullable=False),
        sa.Column("status", sa.Text, nullable=False, server_default="active"),
        sa.Column("size_target", sa.Integer, nullable=False),
        sa.Column("ai_ratio", sa.Float, nullable=False, server_default="0.6"),
        sa.Column("threshold", sa.Float, nullable=False, server_default="0.9"),
        sa.Column("size", sa.Integer, nullable=False, server_default="0"),
        sa.Column("ai_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("authentic_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("used_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("meta", pg.JSONB, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('active', 'completed')", name="ck_interview_batches_status"),
        sa.UniqueConstraint("category", "batch_number", name="uq_interview_batches_category_number"),
    )
    op.create_index("uq_interview_batches_one_active", "interview_question_batches", ["category"], unique=True,
                    postgresql_where=sa.text("status = 'active'"))

    op.create_table(
        "interview_questions",
        sa.Column("id", sa.Integer, sa.Identity(always=True), primary_key=True),
        sa.Column("category", sa.Text, nullable=False),
        sa.Column("topic", sa.Text, nullable=False),
        sa.Column("difficulty", sa.Text, nullable=False, server_default="medium"),
        sa.Column("question_text", sa.Text, nullable=False),
        sa.Column("text_key", sa.Text, nullable=False, unique=True),  # normalised text, blocks duplicates
        sa.Column("key_points", sa.Text, nullable=True),
        sa.Column("origin", sa.Text, nullable=False),
        sa.Column("source_name", sa.Text, nullable=True),
        sa.Column("source_url", sa.Text, nullable=True),
        sa.Column("generated_by", sa.Text, nullable=True),
        sa.Column("company_id", sa.Integer, sa.ForeignKey("companies.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", sa.Text, nullable=False, server_default="reserve"),
        sa.Column("batch_id", sa.Integer, sa.ForeignKey("interview_question_batches.id", ondelete="SET NULL"), nullable=True),
        sa.Column("times_used", sa.Integer, nullable=False, server_default="0"),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("origin IN ('authentic', 'ai_generated')", name="ck_interview_questions_origin"),
        sa.CheckConstraint("status IN ('reserve', 'active', 'retired')", name="ck_interview_questions_status"),
        sa.CheckConstraint("difficulty IN ('easy', 'medium', 'hard')", name="ck_interview_questions_difficulty"),
    )
    op.create_index("ix_interview_questions_category_status", "interview_questions", ["category", "status", "origin"])
    op.create_index("ix_interview_questions_batch_id", "interview_questions", ["batch_id"])

    op.create_table(
        "interview_question_uses",
        sa.Column("id", sa.Integer, sa.Identity(always=True), primary_key=True),
        sa.Column("question_id", sa.Integer, sa.ForeignKey("interview_questions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("batch_id", sa.Integer, sa.ForeignKey("interview_question_batches.id", ondelete="SET NULL"), nullable=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", sa.Integer, sa.ForeignKey("interview_sessions.id", ondelete="CASCADE"), nullable=True),
        sa.Column("used_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_interview_question_uses_user", "interview_question_uses", ["user_id", "question_id"])
    op.create_index("ix_interview_question_uses_batch", "interview_question_uses", ["batch_id", "question_id"])


def downgrade() -> None:
    op.drop_table("interview_question_uses")
    op.drop_table("interview_questions")
    op.drop_table("interview_question_batches")

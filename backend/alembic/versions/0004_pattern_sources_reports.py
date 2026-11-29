# ===== Yeh file kya karti hai =====
# Migration 4: pattern evidence (sources), question <-> source link, user ne kya dekha,
# "galat answer" reports, notifications, aur question pe answer_check + is_hidden.

"""Pattern sources, seen-question tracking, wrong-answer reports, notifications.

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-26
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "pattern_sources",
        sa.Column("id", sa.Integer, sa.Identity(always=True), primary_key=True),
        sa.Column("company_id", sa.Integer, sa.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("topic", sa.Text),
        sa.Column("section", sa.Text),
        sa.Column("source_url", sa.Text, nullable=False),
        sa.Column("source_title", sa.Text, nullable=False),
        sa.Column("date_accessed", sa.Date, nullable=False),
        sa.Column("summary", sa.Text, nullable=False),
        sa.Column("confidence", sa.Text, nullable=False),
        sa.Column("observed", pg.JSONB),
        sa.Column("created_at", TS, server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "confidence IN ('official','multiple_reports','single_report')", name="ck_pattern_sources_confidence"
        ),
    )
    op.create_index("ix_pattern_sources_company_id", "pattern_sources", ["company_id"])

    op.create_table(
        "question_pattern_sources",
        sa.Column("question_id", sa.Integer, sa.ForeignKey("questions.id", ondelete="CASCADE"), primary_key=True),
        sa.Column(
            "pattern_source_id", sa.Integer, sa.ForeignKey("pattern_sources.id", ondelete="CASCADE"), primary_key=True
        ),
    )

    op.create_table(
        "user_seen_questions",
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("question_id", sa.Integer, sa.ForeignKey("questions.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("context", sa.Text, nullable=False, server_default="assessment"),
        sa.Column("seen_at", TS, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "question_reports",
        sa.Column("id", sa.Integer, sa.Identity(always=True), primary_key=True),
        sa.Column("question_id", sa.Integer, sa.ForeignKey("questions.id", ondelete="CASCADE")),
        sa.Column("attempt_item_id", sa.Integer, sa.ForeignKey("attempt_items.id", ondelete="SET NULL")),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("kind", sa.Text, nullable=False, server_default="user"),
        sa.Column("reason", sa.Text, nullable=False),
        sa.Column("suggested_answer", sa.Text),
        sa.Column("question_snapshot", pg.JSONB),
        sa.Column("status", sa.Text, nullable=False, server_default="open"),
        sa.Column("resolution_note", sa.Text),
        sa.Column("resolved_by", sa.Integer, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("resolved_at", TS),
        sa.Column("created_at", TS, server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status IN ('open','resolved','dismissed')", name="ck_question_reports_status"),
        sa.CheckConstraint("kind IN ('user','source_conflict')", name="ck_question_reports_kind"),
    )
    op.create_index("ix_question_reports_question_id", "question_reports", ["question_id"])
    op.create_index(
        "uq_question_reports_open_per_user",
        "question_reports",
        ["question_id", "user_id"],
        unique=True,
        postgresql_where=sa.text("status = 'open' AND user_id IS NOT NULL AND question_id IS NOT NULL"),
    )

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer, sa.Identity(always=True), primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("message", sa.Text, nullable=False),
        sa.Column("link", sa.Text),
        sa.Column("read_at", TS),
        sa.Column("created_at", TS, server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])

    op.add_column("questions", sa.Column("answer_check", sa.Text))
    op.add_column("questions", sa.Column("is_hidden", sa.Boolean, nullable=False, server_default=sa.false()))
    op.create_check_constraint(
        "ck_questions_answer_check",
        "questions",
        "answer_check IS NULL OR answer_check IN "
        "('code_computed','code_executed','published_source','ai_checked','admin_verified')",
    )
    # Pehle se generated questions ka label unke check record se bharo.
    op.execute(
        """
        UPDATE questions SET answer_check = 'code_computed'
        WHERE generation_meta -> 'checks' ? 'computed_answer'
        """
    )
    op.execute(
        """
        UPDATE questions SET answer_check = 'ai_checked'
        WHERE answer_check IS NULL AND generation_meta -> 'checks' ->> 'independent_solve_1' = 'pass'
          AND generation_meta -> 'checks' ->> 'independent_solve_2' = 'pass'
        """
    )


def downgrade() -> None:
    op.drop_constraint("ck_questions_answer_check", "questions", type_="check")
    op.drop_column("questions", "is_hidden")
    op.drop_column("questions", "answer_check")
    op.drop_index("ix_notifications_user_id", table_name="notifications")
    op.drop_table("notifications")
    op.drop_index("uq_question_reports_open_per_user", table_name="question_reports")
    op.drop_index("ix_question_reports_question_id", table_name="question_reports")
    op.drop_table("question_reports")
    op.drop_table("user_seen_questions")
    op.drop_table("question_pattern_sources")
    op.drop_index("ix_pattern_sources_company_id", table_name="pattern_sources")
    op.drop_table("pattern_sources")

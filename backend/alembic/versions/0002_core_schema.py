# ===== Yeh file kya karti hai =====
# Migration 2: baaki saare tables + questions me naye columns.
# Purana data bachaya jaata hai (company text -> companies table).

"""Core schema: users, companies, richer questions, assessments, interviews,
resumes, coding. Additive only; legacy `questions.company` text values are
moved into `companies` before that column is dropped.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-25
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)


def _id() -> sa.Column:
    return sa.Column("id", sa.Integer, sa.Identity(always=True), primary_key=True)


def _created() -> sa.Column:
    return sa.Column("created_at", TS, server_default=sa.func.now(), nullable=False)


# Database ko naye version pe le jao.
def upgrade() -> None:
    op.create_table(
        "users",
        _id(),
        sa.Column("email", sa.String(320), nullable=False, unique=True),
        sa.Column("full_name", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(200), nullable=False),
        sa.Column("role", sa.String(20), nullable=False, server_default="candidate"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        _created(),
        sa.CheckConstraint("role IN ('candidate','admin')", name="ck_users_role"),
    )

    op.create_table(
        "companies",
        _id(),
        sa.Column("slug", sa.String(60), nullable=False, unique=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("official_careers_url", sa.Text),
        sa.Column("pattern_notes", sa.Text),
        sa.Column("pattern_verified", sa.Boolean, nullable=False, server_default=sa.false()),
        _created(),
    )

    # --- questions: extend the legacy table ---
    op.add_column("questions", sa.Column("company_id", sa.Integer, sa.ForeignKey("companies.id", ondelete="SET NULL")))
    op.add_column("questions", sa.Column("category", sa.Text, nullable=False, server_default="general"))
    op.add_column("questions", sa.Column("question_type", sa.Text, nullable=False, server_default="subjective"))
    op.add_column("questions", sa.Column("options", pg.JSONB))
    op.add_column("questions", sa.Column("correct_option_index", sa.Integer))
    op.add_column("questions", sa.Column("numeric_answer", sa.Float))
    op.add_column("questions", sa.Column("numeric_tolerance", sa.Float))
    op.add_column("questions", sa.Column("year", sa.Integer))
    op.add_column("questions", sa.Column("verification_status", sa.Text, nullable=False, server_default="unverified"))
    op.add_column("questions", sa.Column("license_note", sa.Text))
    op.add_column("questions", sa.Column("tags", pg.ARRAY(sa.Text), nullable=False, server_default="{}"))
    op.add_column("questions", sa.Column("created_by", sa.Integer, sa.ForeignKey("users.id", ondelete="SET NULL")))
    op.add_column("questions", sa.Column("created_at", TS, nullable=False, server_default=sa.func.now()))
    op.add_column("questions", sa.Column("updated_at", TS, nullable=False, server_default=sa.func.now()))
    op.add_column(
        "questions",
        sa.Column(
            "search_vector",
            pg.TSVECTOR,
            sa.Computed(
                "to_tsvector('english'::regconfig, coalesce(question_text,'') || ' ' || "
                "coalesce(topic,'') || ' ' || coalesce(explanation,''))",
                persisted=True,
            ),
        ),
    )

    # Purani 'company' column ki values ko nayi companies table me shift karo.
    # Data migration: legacy free-text company -> companies table (preserves values).
    op.execute(
        """
        INSERT INTO companies (slug, name)
        SELECT DISTINCT
            trim(both '-' from regexp_replace(lower(trim(company)), '[^a-z0-9]+', '-', 'g')),
            trim(company)
        FROM questions
        WHERE company IS NOT NULL AND trim(company) <> ''
        ON CONFLICT (slug) DO NOTHING
        """
    )
    op.execute(
        """
        UPDATE questions q SET company_id = c.id
        FROM companies c
        WHERE q.company IS NOT NULL
          AND c.slug = trim(both '-' from regexp_replace(lower(trim(q.company)), '[^a-z0-9]+', '-', 'g'))
        """
    )
    op.drop_column("questions", "company")

    op.create_check_constraint("ck_questions_difficulty", "questions", "difficulty IN ('easy','medium','hard')")
    op.create_check_constraint(
        "ck_questions_source_type",
        "questions",
        "source_type IN ('original_practice','official_sample','ai_generated','unverified')",
    )
    op.create_check_constraint(
        "ck_questions_verification", "questions", "verification_status IN ('unverified','verified','rejected')"
    )
    op.create_check_constraint(
        "ck_questions_type", "questions", "question_type IN ('mcq','numeric','subjective','coding')"
    )
    # Only official samples or user-reported (unverified) questions may carry a
    # recruitment year/round. Original and AI-generated questions must never look
    # like authentic past recruitment questions. NOT VALID = legacy rows unchecked.
    op.execute(
        "ALTER TABLE questions ADD CONSTRAINT ck_questions_provenance_claims CHECK ("
        "(year IS NULL AND recruitment_round IS NULL) "
        "OR source_type IN ('official_sample','unverified')) NOT VALID"
    )
    op.create_index("ix_questions_search_vector", "questions", ["search_vector"], postgresql_using="gin")
    op.create_index("ix_questions_category_difficulty", "questions", ["category", "difficulty"])

    # --- assessments ---
    op.create_table(
        "assessment_templates",
        _id(),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("company_id", sa.Integer, sa.ForeignKey("companies.id", ondelete="SET NULL")),
        sa.Column("sections", pg.JSONB, nullable=False),
        sa.Column("marks_correct", sa.Float, nullable=False),
        sa.Column("negative_marks", sa.Float, nullable=False),
        sa.Column("pattern_verified", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("created_by", sa.Integer, sa.ForeignKey("users.id", ondelete="SET NULL")),
        _created(),
    )
    op.create_table(
        "assessment_attempts",
        _id(),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("template_id", sa.Integer, sa.ForeignKey("assessment_templates.id", ondelete="SET NULL")),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("marks_correct", sa.Float, nullable=False),
        sa.Column("negative_marks", sa.Float, nullable=False),
        sa.Column("selection_seed", sa.Integer, nullable=False),
        sa.Column("started_at", TS, nullable=False),
        sa.Column("deadline_at", TS, nullable=False),
        sa.Column("submitted_at", TS),
        sa.Column("current_section_index", sa.Integer, nullable=False),
        sa.Column("viewing_item_id", sa.Integer),
        sa.Column("viewing_since", TS),
        sa.Column("score", sa.Float),
        sa.Column("max_score", sa.Float),
        sa.Column("correct_count", sa.Integer),
        sa.Column("wrong_count", sa.Integer),
        sa.Column("unanswered_count", sa.Integer),
        sa.CheckConstraint("status IN ('in_progress','submitted','auto_submitted')", name="ck_attempt_status"),
    )
    op.create_table(
        "attempt_sections",
        _id(),
        sa.Column(
            "attempt_id", sa.Integer, sa.ForeignKey("assessment_attempts.id", ondelete="CASCADE"),
            nullable=False, index=True,
        ),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("category", sa.Text, nullable=False),
        sa.Column("duration_seconds", sa.Integer, nullable=False),
        sa.Column("started_at", TS),
        sa.Column("ended_at", TS),
    )
    op.create_table(
        "attempt_items",
        _id(),
        sa.Column(
            "attempt_id", sa.Integer, sa.ForeignKey("assessment_attempts.id", ondelete="CASCADE"),
            nullable=False, index=True,
        ),
        sa.Column("section_id", sa.Integer, sa.ForeignKey("attempt_sections.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_id", sa.Integer, sa.ForeignKey("questions.id", ondelete="SET NULL")),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("snapshot", pg.JSONB, nullable=False),
        sa.Column("selected_option", sa.Integer),
        sa.Column("numeric_response", sa.Float),
        sa.Column("marked_for_review", sa.Boolean, nullable=False),
        sa.Column("visited", sa.Boolean, nullable=False),
        sa.Column("time_spent_seconds", sa.Float, nullable=False),
        sa.Column("is_correct", sa.Boolean),
        sa.Column("marks_awarded", sa.Float),
        sa.Column("answered_at", TS),
    )

    # --- resumes & interviews ---
    op.create_table(
        "resumes",
        _id(),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("size_bytes", sa.Integer, nullable=False),
        sa.Column("page_count", sa.Integer, nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("status_message", sa.Text),
        sa.Column("extracted_text", sa.Text),
        sa.Column("parsed", pg.JSONB),
        _created(),
    )
    op.create_table(
        "interview_sessions",
        _id(),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("interview_type", sa.String(30), nullable=False),
        sa.Column("mode", sa.String(20), nullable=False),
        sa.Column("input_mode", sa.String(20), nullable=False),
        sa.Column("company_id", sa.Integer, sa.ForeignKey("companies.id", ondelete="SET NULL")),
        sa.Column("role_title", sa.String(120)),
        sa.Column("difficulty", sa.String(10), nullable=False),
        sa.Column("resume_id", sa.Integer, sa.ForeignKey("resumes.id", ondelete="SET NULL")),
        sa.Column("max_questions", sa.Integer, nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("provider", sa.String(60), nullable=False),
        sa.Column("camera_consent", sa.Boolean, nullable=False),
        sa.Column("microphone_consent", sa.Boolean, nullable=False),
        _created(),
        sa.Column("ended_at", TS),
    )
    op.create_table(
        "interview_turns",
        _id(),
        sa.Column(
            "session_id", sa.Integer, sa.ForeignKey("interview_sessions.id", ondelete="CASCADE"),
            nullable=False, index=True,
        ),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("question_text", sa.Text, nullable=False),
        sa.Column("topic", sa.Text),
        sa.Column("sources", pg.JSONB),
        sa.Column("answer_text", sa.Text),
        sa.Column("answer_source", sa.String(10)),
        sa.Column("speech_metrics", pg.JSONB),
        sa.Column("evaluation", pg.JSONB),
        sa.Column("generated_by", sa.String(80)),
        sa.Column("asked_at", TS, server_default=sa.func.now(), nullable=False),
        sa.Column("answered_at", TS),
    )
    op.create_table(
        "interview_reports",
        _id(),
        sa.Column(
            "session_id", sa.Integer, sa.ForeignKey("interview_sessions.id", ondelete="CASCADE"),
            nullable=False, unique=True,
        ),
        sa.Column("technical", pg.JSONB, nullable=False),
        sa.Column("communication", pg.JSONB, nullable=False),
        sa.Column("improvement_plan", pg.JSONB, nullable=False),
        sa.Column("generated_by", sa.String(80), nullable=False),
        _created(),
    )
    op.create_table(
        "camera_observations",
        _id(),
        sa.Column(
            "session_id", sa.Integer, sa.ForeignKey("interview_sessions.id", ondelete="CASCADE"),
            nullable=False, unique=True,
        ),
        sa.Column("metrics", pg.JSONB, nullable=False),
        _created(),
    )

    # --- coding ---
    op.create_table(
        "coding_problems",
        _id(),
        sa.Column("slug", sa.String(120), nullable=False, unique=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("statement", sa.Text, nullable=False),
        sa.Column("input_format", sa.Text),
        sa.Column("output_format", sa.Text),
        sa.Column("constraints", sa.Text),
        sa.Column("difficulty", sa.String(10), nullable=False),
        sa.Column("topic", sa.Text, nullable=False),
        sa.Column("company_id", sa.Integer, sa.ForeignKey("companies.id", ondelete="SET NULL")),
        sa.Column("source_type", sa.Text, nullable=False),
        sa.Column("starter_code", pg.JSONB, nullable=False),
        sa.Column("time_limit_seconds", sa.Float, nullable=False),
        sa.Column("memory_limit_kb", sa.Integer, nullable=False),
        _created(),
    )
    op.create_table(
        "coding_test_cases",
        _id(),
        sa.Column(
            "problem_id", sa.Integer, sa.ForeignKey("coding_problems.id", ondelete="CASCADE"),
            nullable=False, index=True,
        ),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("input_data", sa.Text, nullable=False),
        sa.Column("expected_output", sa.Text, nullable=False),
        sa.Column("is_hidden", sa.Boolean, nullable=False),
    )
    op.create_table(
        "coding_submissions",
        _id(),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("problem_id", sa.Integer, sa.ForeignKey("coding_problems.id", ondelete="CASCADE"), nullable=False),
        sa.Column("language", sa.String(20), nullable=False),
        sa.Column("source_code", sa.Text, nullable=False),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("status", sa.String(40), nullable=False),
        sa.Column("passed", sa.Integer, nullable=False),
        sa.Column("total", sa.Integer, nullable=False),
        sa.Column("results", pg.JSONB, nullable=False),
        _created(),
    )


# Wapas purane version pe le jao (ulta kaam).
def downgrade() -> None:
    for table in (
        "coding_submissions",
        "coding_test_cases",
        "coding_problems",
        "camera_observations",
        "interview_reports",
        "interview_turns",
        "interview_sessions",
        "resumes",
        "attempt_items",
        "attempt_sections",
        "assessment_attempts",
        "assessment_templates",
    ):
        op.drop_table(table)
    op.add_column("questions", sa.Column("company", sa.Text))
    op.execute("UPDATE questions q SET company = c.name FROM companies c WHERE q.company_id = c.id")
    for name in (
        "ck_questions_provenance_claims",
        "ck_questions_type",
        "ck_questions_verification",
        "ck_questions_source_type",
        "ck_questions_difficulty",
    ):
        op.drop_constraint(name, "questions", type_="check")
    op.drop_index("ix_questions_category_difficulty", "questions")
    op.drop_index("ix_questions_search_vector", "questions")
    for col in (
        "search_vector", "updated_at", "created_at", "created_by", "tags", "license_note",
        "verification_status", "year", "numeric_tolerance", "numeric_answer",
        "correct_option_index", "options", "question_type", "category", "company_id",
    ):
        op.drop_column("questions", col)
    op.drop_table("companies")
    op.drop_table("users")

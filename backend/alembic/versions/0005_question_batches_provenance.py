# ===== Yeh file kya karti hai =====
# Migration 5: question pool ke batches + provenance.
#   - question_batches table (batch 1, 2, ... ; building -> active -> completed)
#   - question_pool_audit table (batch generation ka log)
#   - questions: batch_id, is_active, source_name, source_reference
#   - source_type sirf 'ai_generated' | 'authentic'; verification me 'reviewed' bhi
#   - bina company wale questions ko sahi company (topic/category se); company_id ab NOT NULL
# Koi row delete nahi hoti.

"""Question batches, pool audit log, provenance fields, required company.

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-28
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)


def _assign_blank_companies(bind) -> None:
    """Give every company-less question the most relevant company (see company_mapping.py)."""
    from app.services.questions.company_mapping import assign_companies

    blanks = [dict(r._mapping) for r in bind.execute(
        sa.text("SELECT id, topic, category FROM questions WHERE company_id IS NULL"))]
    if not blanks:
        return
    companies = [dict(r._mapping) for r in bind.execute(sa.text("SELECT id, slug, topic_map FROM companies"))]
    counts = {r.company_id: r.n for r in bind.execute(
        sa.text("SELECT company_id, count(*) AS n FROM questions WHERE company_id IS NOT NULL GROUP BY 1"))}
    mapping = assign_companies(blanks, companies, counts)
    for qid, cid in mapping.items():
        bind.execute(
            sa.text("""
                UPDATE questions
                SET company_id = :cid,
                    tags = array_append(array_remove(tags, 'company-backfilled'), 'company-backfilled'),
                    generation_meta = coalesce(generation_meta, '{}'::jsonb)
                        || jsonb_build_object('company_backfill', 'migration 0005: mapped from topic/category')
                WHERE id = :qid
            """),
            {"cid": cid, "qid": qid},
        )
    left = bind.execute(sa.text("SELECT count(*) FROM questions WHERE company_id IS NULL")).scalar()
    if left:
        raise RuntimeError(
            f"{left} questions have no company and no company exists to map them to. "
            "Seed the companies first (python -m app.seed.seed on revision 0004), then re-run the migration."
        )


def upgrade() -> None:
    bind = op.get_bind()

    op.create_table(
        "question_batches",
        sa.Column("id", sa.Integer, sa.Identity(always=True), primary_key=True),
        sa.Column("batch_number", sa.Integer, nullable=False, unique=True),
        sa.Column("status", sa.Text, nullable=False, server_default="building"),
        sa.Column("size_target", sa.Integer, nullable=False),
        sa.Column("target_ai_ratio", sa.Float, nullable=False, server_default="0.7"),
        sa.Column("utilization_threshold", sa.Float, nullable=False, server_default="0.9"),
        # Filled when the batch is activated / completed (live numbers come from the questions table).
        sa.Column("size", sa.Integer, nullable=False, server_default="0"),
        sa.Column("ai_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("authentic_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("served_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("utilization", sa.Float, nullable=False, server_default="0"),
        sa.Column("meta", pg.JSONB),
        sa.Column("created_at", TS, server_default=sa.func.now(), nullable=False),
        sa.Column("activated_at", TS),
        sa.Column("completed_at", TS),
        sa.CheckConstraint("status IN ('building','active','completed','failed')", name="ck_question_batches_status"),
    )
    # At most one active batch at any time.
    op.create_index("uq_question_batches_one_active", "question_batches", ["status"], unique=True,
                    postgresql_where=sa.text("status = 'active'"))

    op.create_table(
        "question_pool_audit",
        sa.Column("id", sa.Integer, sa.Identity(always=True), primary_key=True),
        sa.Column("batch_id", sa.Integer, sa.ForeignKey("question_batches.id", ondelete="SET NULL")),
        sa.Column("action", sa.Text, nullable=False),
        sa.Column("status", sa.Text, nullable=False),
        sa.Column("message", sa.Text),
        sa.Column("details", pg.JSONB),
        sa.Column("created_at", TS, server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_question_pool_audit_batch_id", "question_pool_audit", ["batch_id"])

    op.add_column("questions", sa.Column("batch_id", sa.Integer,
                                         sa.ForeignKey("question_batches.id", ondelete="SET NULL")))
    op.add_column("questions", sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()))
    op.add_column("questions", sa.Column("source_name", sa.Text))
    op.add_column("questions", sa.Column("source_reference", sa.Text))
    op.create_index("ix_questions_batch_active", "questions", ["batch_id", "is_active"])
    op.create_index("ix_questions_company_id", "questions", ["company_id"])
    op.create_index("ix_attempt_items_question_id", "attempt_items", ["question_id"])

    # ---- provenance backfill: nothing here has a reliable external source -> AI-generated ----
    op.drop_constraint("ck_questions_provenance_claims", "questions", type_="check")
    op.drop_constraint("ck_questions_source_type", "questions", type_="check")
    op.drop_constraint("ck_questions_verification", "questions", type_="check")
    op.execute("""
        UPDATE questions SET
            source_type = CASE
                WHEN source_type = 'official_sample' AND source_url IS NOT NULL THEN 'authentic'
                ELSE 'ai_generated' END,
            source_name = coalesce(source_name, CASE
                WHEN generation_meta ->> 'generator' LIKE 'template:%' THEN 'PrepForge code template'
                WHEN generation_meta ->> 'generator' LIKE 'nvidia:%' THEN 'PrepForge AI generator (NVIDIA)'
                WHEN source_type = 'official_sample' AND source_url IS NOT NULL THEN 'Official sample'
                ELSE 'PrepForge seed (AI-written)' END)
    """)
    op.execute("""
        UPDATE questions SET is_active = false
        WHERE verification_status = 'rejected'
    """)
    op.create_check_constraint("ck_questions_source_type", "questions",
                               "source_type IN ('ai_generated','authentic')")
    op.create_check_constraint("ck_questions_verification", "questions",
                               "verification_status IN ('unverified','reviewed','verified','rejected')")
    # Authentic questions always carry their attribution.
    op.create_check_constraint(
        "ck_questions_authentic_source", "questions",
        "source_type <> 'authentic' OR (source_url IS NOT NULL AND source_name IS NOT NULL)",
    )
    # A recruitment year/round may only be claimed by an authentic (sourced) question.
    op.execute(
        "ALTER TABLE questions ADD CONSTRAINT ck_questions_provenance_claims CHECK ("
        "(year IS NULL AND recruitment_round IS NULL) OR source_type = 'authentic') NOT VALID"
    )

    # ---- blank companies -> mapped company; then company is required ----
    _assign_blank_companies(bind)
    op.drop_constraint("questions_company_id_fkey", "questions", type_="foreignkey")
    op.create_foreign_key("questions_company_id_fkey", "questions", "companies", ["company_id"], ["id"],
                          ondelete="RESTRICT")
    op.alter_column("questions", "company_id", nullable=False)

    # ---- batch 1 = everything that exists today (the pool-rebalance command curates it) ----
    has_questions = bind.execute(sa.text("SELECT count(*) FROM questions")).scalar()
    if has_questions:
        bind.execute(sa.text("""
            INSERT INTO question_batches (batch_number, status, size_target, activated_at, meta)
            VALUES (1, 'active', 675, now(), '{"origin": "migration 0005 backfill"}'::jsonb)
        """))
        bind.execute(sa.text("""
            UPDATE questions SET batch_id = (SELECT id FROM question_batches WHERE batch_number = 1)
            WHERE is_active
        """))
        bind.execute(sa.text("""
            INSERT INTO question_pool_audit (batch_id, action, status, message)
            SELECT id, 'backfill', 'ok', 'Existing questions tagged ai_generated and placed in batch 1'
            FROM question_batches WHERE batch_number = 1
        """))


def downgrade() -> None:
    op.alter_column("questions", "company_id", nullable=True)
    op.drop_constraint("questions_company_id_fkey", "questions", type_="foreignkey")
    op.create_foreign_key("questions_company_id_fkey", "questions", "companies", ["company_id"], ["id"],
                          ondelete="SET NULL")
    op.drop_constraint("ck_questions_provenance_claims", "questions", type_="check")
    op.drop_constraint("ck_questions_authentic_source", "questions", type_="check")
    op.drop_constraint("ck_questions_verification", "questions", type_="check")
    op.drop_constraint("ck_questions_source_type", "questions", type_="check")
    op.execute("UPDATE questions SET verification_status = 'unverified' WHERE verification_status = 'reviewed'")
    op.execute("UPDATE questions SET source_type = 'official_sample' WHERE source_type = 'authentic'")
    op.create_check_constraint("ck_questions_source_type", "questions",
                               "source_type IN ('original_practice','official_sample','ai_generated','unverified')")
    op.create_check_constraint("ck_questions_verification", "questions",
                               "verification_status IN ('unverified','verified','rejected')")
    op.execute(
        "ALTER TABLE questions ADD CONSTRAINT ck_questions_provenance_claims CHECK ("
        "(year IS NULL AND recruitment_round IS NULL) OR source_type IN ('official_sample','unverified')) NOT VALID"
    )
    op.drop_index("ix_attempt_items_question_id", table_name="attempt_items")
    op.drop_index("ix_questions_company_id", table_name="questions")
    op.drop_index("ix_questions_batch_active", table_name="questions")
    for col in ("source_reference", "source_name", "is_active", "batch_id"):
        op.drop_column("questions", col)
    op.drop_index("ix_question_pool_audit_batch_id", table_name="question_pool_audit")
    op.drop_table("question_pool_audit")
    op.drop_index("uq_question_batches_one_active", table_name="question_batches")
    op.drop_table("question_batches")

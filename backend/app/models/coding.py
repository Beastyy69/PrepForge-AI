# ===== Yeh file kya karti hai =====
# Coding practice ke tables: problems, test cases, submissions.
# Hidden test cases candidate ko kabhi nahi dikhaye jaate.

"""Coding problems, test cases and submissions.

Hidden test inputs/outputs are never returned to candidates.
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Identity, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


# Ek coding question: statement, starter code, time/memory limit.
class CodingProblem(Base):
    __tablename__ = "coding_problems"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True)
    title: Mapped[str] = mapped_column(String(200))
    statement: Mapped[str] = mapped_column(Text)
    input_format: Mapped[str | None] = mapped_column(Text)
    output_format: Mapped[str | None] = mapped_column(Text)
    constraints: Mapped[str | None] = mapped_column(Text)
    difficulty: Mapped[str] = mapped_column(String(10))
    topic: Mapped[str] = mapped_column(Text)
    company_id: Mapped[int | None] = mapped_column(ForeignKey("companies.id", ondelete="SET NULL"))
    source_type: Mapped[str] = mapped_column(Text, default="original_practice")
    starter_code: Mapped[dict] = mapped_column(JSONB, default=dict)  # {language: code}
    time_limit_seconds: Mapped[float] = mapped_column(default=2.0)
    memory_limit_kb: Mapped[int] = mapped_column(Integer, default=128000)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # 'authentic' = classic LeetCode/GfG problem (source link); 'ai_generated' = original problem written by AI.
    # Both come from app/coding_bank and are verified (reference solution + brute-force cross-check).
    origin: Mapped[str] = mapped_column(Text, default="ai_generated")
    source_name: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(Text)
    examples: Mapped[list] = mapped_column(JSONB, default=list)  # [{input, output, explanation}]
    hints: Mapped[list] = mapped_column(JSONB, default=list)
    tags: Mapped[list] = mapped_column(JSONB, default=list)
    # Admin AI generator: drafts stay unpublished until an admin reviews them (migration 0012).
    published: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    generation_meta: Mapped[dict | None] = mapped_column(JSONB)

    test_cases: Mapped[list["CodingTestCase"]] = relationship(
        order_by="CodingTestCase.position", cascade="all, delete-orphan"
    )


# Input + expected output. is_hidden=True wale submit pe hi chalte hain.
class CodingTestCase(Base):
    __tablename__ = "coding_test_cases"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    problem_id: Mapped[int] = mapped_column(ForeignKey("coding_problems.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    input_data: Mapped[str] = mapped_column(Text)
    expected_output: Mapped[str] = mapped_column(Text)
    is_hidden: Mapped[bool] = mapped_column(Boolean, default=False)


# User ka run/submit aur uska result.
class CodingSubmission(Base):
    __tablename__ = "coding_submissions"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    problem_id: Mapped[int] = mapped_column(ForeignKey("coding_problems.id", ondelete="CASCADE"))
    language: Mapped[str] = mapped_column(String(20))
    source_code: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(String(10))  # run | submit
    status: Mapped[str] = mapped_column(String(40))  # accepted | wrong_answer | error ...
    passed: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[int] = mapped_column(Integer, default=0)
    # Candidate-safe results only (hidden cases reduced to pass/fail).
    results: Mapped[list] = mapped_column(JSONB, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# User ke coding set N me kaunsi bank problem kis position pe hai (har set = 25 authentic + 25 AI-generated).
class CodingSetItem(Base):
    __tablename__ = "coding_set_items"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    set_number: Mapped[int] = mapped_column(Integer, primary_key=True)
    position: Mapped[int] = mapped_column(Integer, primary_key=True)
    problem_id: Mapped[int] = mapped_column(ForeignKey("coding_problems.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

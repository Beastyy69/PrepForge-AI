# ===== Yeh file kya karti hai =====
# Database tables: users, companies aur questions.
# Har class = ek table, har mapped_column = ek column.

"""Users, companies and the question bank."""

from datetime import datetime

from sqlalchemy import (
    ARRAY,
    Boolean,
    CheckConstraint,
    Computed,
    DateTime,
    Float,
    ForeignKey,
    Identity,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base

# Allowed values / labels ab app/core/constants.py me hain (yahan re-export, purane imports chalte rahein).
from app.core.constants import (  # noqa: F401
    ANSWER_CHECK_LABELS,
    ANSWER_CHECKS,
    CATEGORIES,
    DIFFICULTIES,
    OBJECTIVE_TYPES,
    QUESTION_TYPES,
    ROLES,
    SOURCE_TYPES,
    VERIFICATION_STATUSES,
)


# users table: login karne wale log (candidate ya admin).
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)  # stored lower-case
    full_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(20), default="candidate", server_default="candidate")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    # Migration 0008: OTP se email confirm hua ya nahi.
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Migration 0013: tokens issued before this moment are rejected (set on password reset).
    password_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (CheckConstraint("role IN ('candidate','admin')", name="ck_users_role"),)


# Migration 0013: one-time password reset links. Only the SHA-256 of the token is stored.
class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by_admin_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))


# Migration 0013: small key/value store (e.g. the coding bank fingerprint).
class AppMeta(Base):
    __tablename__ = "app_meta"

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# companies table: TCS, Infosys, Accenture jaisi companies.
class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    slug: Mapped[str] = mapped_column(String(60), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str | None] = mapped_column(Text)
    official_careers_url: Mapped[str | None] = mapped_column(Text)
    # Practice pattern notes. pattern_verified=False means "practice pattern, not official".
    pattern_notes: Mapped[str | None] = mapped_column(Text)
    pattern_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    # Test ke sections aur topics (migration 0003). Database me hai - code me hardcoded nahi.
    topic_map: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# questions table: question bank. Answer key bhi yahin hai (candidate ko nahi dikhti).
class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    question_text: Mapped[str] = mapped_column(Text)
    topic: Mapped[str] = mapped_column(Text)
    difficulty: Mapped[str] = mapped_column(Text)
    source_type: Mapped[str] = mapped_column(Text)
    recruitment_round: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(Text)
    explanation: Mapped[str | None] = mapped_column(Text)

    # Added in migration 0002
    # Neeche ke columns migration 0002 me add hue.
    # Migration 0005: har question ki company zaroori hai (blank/general company nahi).
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="RESTRICT"), index=True)
    category: Mapped[str] = mapped_column(Text, default="general", server_default="general")
    question_type: Mapped[str] = mapped_column(Text, default="subjective", server_default="subjective")
    options: Mapped[list[str] | None] = mapped_column(JSONB)
    correct_option_index: Mapped[int | None] = mapped_column(Integer)
    numeric_answer: Mapped[float | None] = mapped_column(Float)
    numeric_tolerance: Mapped[float | None] = mapped_column(Float)
    year: Mapped[int | None] = mapped_column(Integer)
    verification_status: Mapped[str] = mapped_column(Text, default="unverified", server_default="unverified")
    license_note: Mapped[str | None] = mapped_column(Text)
    tags: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list, server_default="{}")
    # "TCS NQT Â· Time and work" - is type ka question (exact past question ka claim nahi). Migration 0003.
    similar_to: Mapped[str | None] = mapped_column(Text)
    # Generated question ke checks ka record (kaun sa check pass hua). Migration 0003.
    generation_meta: Mapped[dict | None] = mapped_column(JSONB)
    # code_computed | code_executed | published_source | ai_checked | admin_verified (migration 0004)
    answer_check: Mapped[str | None] = mapped_column(Text)
    # 3+ alag users ne report kiya -> admin review tak chhupa hua (migration 0004)
    is_hidden: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    # Migration 0005: kis batch ka hai, abhi pool me active hai ya nahi, aur source ki attribution.
    batch_id: Mapped[int | None] = mapped_column(ForeignKey("question_batches.id", ondelete="SET NULL"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    source_name: Mapped[str | None] = mapped_column(Text)
    source_reference: Mapped[str | None] = mapped_column(Text)  # attribution / provenance notes
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    # Full-text search ke liye column. PostgreSQL khud bharta hai (auto generated).
    search_vector = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('english'::regconfig, coalesce(question_text,'') || ' ' || "
            "coalesce(topic,'') || ' ' || coalesce(explanation,''))",
            persisted=True,
        ),
    )

    company: Mapped[Company] = relationship(lazy="joined")
    # Yeh question kis pattern evidence pe based hai.
    pattern_sources: Mapped[list["PatternSource"]] = relationship(  # noqa: F821
        secondary="question_pattern_sources", lazy="selectin", order_by="PatternSource.id"
    )

    @property
    def check_summary(self) -> str | None:
        """Students ko dikhane layak chhota summary ki answer kaise check hua."""
        checks = (self.generation_meta or {}).get("checks") or {}
        if self.answer_check == "admin_verified":
            return "Answer corrected and verified by an admin"
        if self.answer_check == "code_executed":
            return "Answer is the real output of running the code in a sandbox"
        if self.answer_check == "published_source":
            return "Answer matches a published source"
        if not checks:
            return None
        if "computed_answer" in checks:
            return "Answer calculated exactly by code"
        solves = [k for k in checks if k.startswith("independent_solve") and checks[k] == "pass"]
        if len(solves) >= 2:
            return f"Answer auto-checked: {len(solves)} independent AI solves agreed"
        return None

    @property
    def answer_check_label(self) -> str | None:
        """'Calculated by code' / 'Verified by running code' / 'Matches published source' / 'Checked by AI'."""
        return ANSWER_CHECK_LABELS.get(self.answer_check or "")

    @property
    def answer_source(self) -> dict | None:
        """Published source jisse answer key liya gaya: {"title", "url"}."""
        src = (self.generation_meta or {}).get("answer_source")
        return {"title": src["title"], "url": src["url"]} if src else None

    @property
    def pattern_basis(self) -> list[dict]:
        """UI line: 'Pattern based on: <source> · <company test> · <topic>'."""
        test = ((self.company.topic_map or {}).get("test_name") if self.company else None) or (
            self.company.name if self.company else None
        )
        return [
            {
                "source_title": ps.source_title,
                "source_url": ps.source_url,
                "confidence": ps.confidence,
                "test_name": test,
                "topic": ps.topic or self.topic,
            }
            for ps in self.pattern_sources
        ]

    __table_args__ = (
        Index("ix_questions_search_vector", "search_vector", postgresql_using="gin"),
        Index("ix_questions_category_difficulty", "category", "difficulty"),
        Index("ix_questions_batch_active", "batch_id", "is_active"),
    )

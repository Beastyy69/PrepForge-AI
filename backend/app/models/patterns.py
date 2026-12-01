# ===== Yeh file kya karti hai =====
# Company test pattern ke "saboot" (sources), user ne kaunse question dekh liye,
# "galat answer" reports aur user notifications ke tables. Migration 0004.

"""Pattern evidence, per-user seen tracking, wrong-answer reports and notifications."""

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base

CONFIDENCE_LEVELS = ("official", "multiple_reports", "single_report")
REPORT_STATUSES = ("open", "resolved", "dismissed")
REPORT_KINDS = ("user", "source_conflict")


# Ek public source se dekha gaya PATTERN (sections, topics, time, format) - apne shabdon me.
# Kabhi bhi source ka question text yahan save nahi hota.
class PatternSource(Base):
    __tablename__ = "pattern_sources"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    topic: Mapped[str | None] = mapped_column(Text)  # None = poore test ka pattern
    section: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str] = mapped_column(Text)
    source_title: Mapped[str] = mapped_column(Text)
    date_accessed: Mapped[date] = mapped_column(Date)
    summary: Mapped[str] = mapped_column(Text)  # observed pattern, in our own words
    confidence: Mapped[str] = mapped_column(Text)
    # {"num_questions", "duration_minutes", "difficulty", "format", "frequency"} - jo pata ho
    observed: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "confidence IN ('official','multiple_reports','single_report')", name="ck_pattern_sources_confidence"
        ),
    )


# Question kis pattern source pe based hai (many-to-many).
class QuestionPatternSource(Base):
    __tablename__ = "question_pattern_sources"

    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), primary_key=True)
    pattern_source_id: Mapped[int] = mapped_column(
        ForeignKey("pattern_sources.id", ondelete="CASCADE"), primary_key=True
    )


# User ne yeh question dekh liya - pool khatam hone tak dobara nahi milega.
class UserSeenQuestion(Base):
    __tablename__ = "user_seen_questions"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), primary_key=True)
    context: Mapped[str] = mapped_column(Text, default="assessment")
    seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# "Answer galat hai" report. question_id ya attempt_item_id (template variant ke liye).
class QuestionReport(Base):
    __tablename__ = "question_reports"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    question_id: Mapped[int | None] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), index=True)
    attempt_item_id: Mapped[int | None] = mapped_column(ForeignKey("attempt_items.id", ondelete="SET NULL"))
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))  # None = system
    kind: Mapped[str] = mapped_column(Text, default="user")
    reason: Mapped[str] = mapped_column(Text)
    suggested_answer: Mapped[str | None] = mapped_column(Text)
    # Student ko jo dikha tha (shuffled options ke saath) - admin ko wahi dikhana hai.
    question_snapshot: Mapped[dict | None] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(Text, default="open")
    resolution_note: Mapped[str | None] = mapped_column(Text)
    resolved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint("status IN ('open','resolved','dismissed')", name="ck_question_reports_status"),
        CheckConstraint("kind IN ('user','source_conflict')", name="ck_question_reports_kind"),
        # Ek user ek question pe ek hi open report.
        Index(
            "uq_question_reports_open_per_user",
            "question_id",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'open' AND user_id IS NOT NULL AND question_id IS NOT NULL"),
        ),
    )


# User ke liye chhota sandesh (jaise "aapka report fix ho gaya").
class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    message: Mapped[str] = mapped_column(Text)
    link: Mapped[str | None] = mapped_column(Text)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# Question bank / topic practice me diya answer (migration 0009). question_id NULL = template variant.
class PracticeAnswer(Base):
    __tablename__ = "practice_answers"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    question_id: Mapped[int | None] = mapped_column(ForeignKey("questions.id", ondelete="SET NULL"), index=True)
    context: Mapped[str] = mapped_column(Text)
    topic: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(Text)
    is_correct: Mapped[bool] = mapped_column(Boolean)
    answered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (CheckConstraint("context IN ('bank','practice')", name="ck_practice_answers_context"),)


# Student ne answer submit kar diya -> ab is question ka answer/explanation dekh sakta hai (migration 0006).
class QuestionAnswerUnlock(Base):
    __tablename__ = "question_answer_unlocks"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), primary_key=True)
    unlocked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

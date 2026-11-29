# ===== Yeh file kya karti hai =====
# Timed test (assessment) ke tables. Saari timing server pe hoti hai, browser sirf dikhata hai.

"""Assessment templates and timed attempts.

All timing is server-side: deadlines are stored here and the client timer is
only a display of these values.
"""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Identity,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


# Test ka design: kaunse sections, kitne questions, kitna time, marking.
class AssessmentTemplate(Base):
    __tablename__ = "assessment_templates"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text)
    company_id: Mapped[int | None] = mapped_column(ForeignKey("companies.id", ondelete="SET NULL"))
    # [{"name", "category", "num_questions", "duration_seconds", "difficulty"?}]
    sections: Mapped[list[dict]] = mapped_column(JSONB)
    marks_correct: Mapped[float] = mapped_column(Float, default=1.0)
    negative_marks: Mapped[float] = mapped_column(Float, default=0.0)
    # True only if verified against an official published source.
    pattern_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# Ek user ka ek test attempt: kab shuru, deadline, score, status.
class AssessmentAttempt(Base):
    __tablename__ = "assessment_attempts"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    template_id: Mapped[int | None] = mapped_column(ForeignKey("assessment_templates.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(30), default="in_progress")
    marks_correct: Mapped[float] = mapped_column(Float)
    negative_marks: Mapped[float] = mapped_column(Float)
    selection_seed: Mapped[int] = mapped_column(Integer)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    deadline_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    current_section_index: Mapped[int] = mapped_column(Integer, default=0)
    # Server-measured time-on-question tracking
    # Abhi kaunsa question screen pe hai - isse har question ka time napte hain.
    viewing_item_id: Mapped[int | None] = mapped_column(Integer)
    viewing_since: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    score: Mapped[float | None] = mapped_column(Float)
    max_score: Mapped[float | None] = mapped_column(Float)
    correct_count: Mapped[int | None] = mapped_column(Integer)
    wrong_count: Mapped[int | None] = mapped_column(Integer)
    unanswered_count: Mapped[int | None] = mapped_column(Integer)

    sections: Mapped[list["AttemptSection"]] = relationship(
        back_populates="attempt", order_by="AttemptSection.position", cascade="all, delete-orphan"
    )
    items: Mapped[list["AttemptItem"]] = relationship(
        back_populates="attempt", order_by="AttemptItem.position", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('in_progress','submitted','auto_submitted')", name="ck_attempt_status"
        ),
    )


# Attempt ke andar ek section (jaise Quant) aur uska apna timer.
class AttemptSection(Base):
    __tablename__ = "attempt_sections"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    attempt_id: Mapped[int] = mapped_column(ForeignKey("assessment_attempts.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(Text)
    duration_seconds: Mapped[int] = mapped_column(Integer)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    attempt: Mapped[AssessmentAttempt] = relationship(back_populates="sections")


# Attempt ka ek question + user ka answer + marks.
class AttemptItem(Base):
    __tablename__ = "attempt_items"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    attempt_id: Mapped[int] = mapped_column(ForeignKey("assessment_attempts.id", ondelete="CASCADE"), index=True)
    section_id: Mapped[int] = mapped_column(ForeignKey("attempt_sections.id", ondelete="CASCADE"))
    question_id: Mapped[int | None] = mapped_column(ForeignKey("questions.id", ondelete="SET NULL"))
    position: Mapped[int] = mapped_column(Integer)
    # Snapshot so later question edits don't change past results.
    # Question ki copy - baad me question edit ho to bhi purana result na badle.
    snapshot: Mapped[dict] = mapped_column(JSONB)
    selected_option: Mapped[int | None] = mapped_column(Integer)
    numeric_response: Mapped[float | None] = mapped_column(Float)
    marked_for_review: Mapped[bool] = mapped_column(Boolean, default=False)
    visited: Mapped[bool] = mapped_column(Boolean, default=False)
    time_spent_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    is_correct: Mapped[bool | None] = mapped_column(Boolean)
    marks_awarded: Mapped[float | None] = mapped_column(Float)
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    attempt: Mapped[AssessmentAttempt] = relationship(back_populates="items")
    section: Mapped[AttemptSection] = relationship()

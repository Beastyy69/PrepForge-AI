# ===== Yeh file kya karti hai =====
# Interview se jude tables: resume, interview session, har sawal-jawab, report, camera summary.
# Camera data alag table me hai aur kabhi score me use nahi hota.

"""Resumes, interview sessions, turns, reports and camera observations.

Camera observations live in their own table and are never joined into scores.
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Identity, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


# Resume ka nikala hua text aur sections. PDF file khud save nahi hoti.
class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    original_filename: Mapped[str] = mapped_column(String(255))
    size_bytes: Mapped[int] = mapped_column(Integer)
    page_count: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    # parsed | no_text (scanned/image PDF) | failed
    status: Mapped[str] = mapped_column(String(20))
    status_message: Mapped[str | None] = mapped_column(Text)
    # The raw PDF is NOT stored; only extracted text + structured fields.
    extracted_text: Mapped[str | None] = mapped_column(Text)
    parsed: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# Ek interview: type, mode (practice/realistic), text/voice/video, consent.
class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    interview_type: Mapped[str] = mapped_column(String(30))
    mode: Mapped[str] = mapped_column(String(20))  # practice | realistic
    input_mode: Mapped[str] = mapped_column(String(20), default="text")  # text | voice
    company_id: Mapped[int | None] = mapped_column(ForeignKey("companies.id", ondelete="SET NULL"))
    role_title: Mapped[str | None] = mapped_column(String(120))
    difficulty: Mapped[str] = mapped_column(String(10), default="medium")
    resume_id: Mapped[int | None] = mapped_column(ForeignKey("resumes.id", ondelete="SET NULL"))
    max_questions: Mapped[int] = mapped_column(Integer, default=6)
    status: Mapped[str] = mapped_column(String(20), default="active")  # active | completed
    provider: Mapped[str] = mapped_column(String(60))
    camera_consent: Mapped[bool] = mapped_column(default=False)
    microphone_consent: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    turns: Mapped[list["InterviewTurn"]] = relationship(
        back_populates="session", order_by="InterviewTurn.position", cascade="all, delete-orphan"
    )


# Ek sawal + uska jawab + AI feedback (evaluation).
class InterviewTurn(Base):
    __tablename__ = "interview_turns"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("interview_sessions.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(20))  # main | follow_up
    question_text: Mapped[str] = mapped_column(Text)
    topic: Mapped[str | None] = mapped_column(Text)
    # Where the question came from: [{question_id, source_type, ...}] or generator info.
    sources: Mapped[list | None] = mapped_column(JSONB)
    answer_text: Mapped[str | None] = mapped_column(Text)
    answer_source: Mapped[str | None] = mapped_column(String(10))  # text | voice
    speech_metrics: Mapped[dict | None] = mapped_column(JSONB)
    evaluation: Mapped[dict | None] = mapped_column(JSONB)
    generated_by: Mapped[str | None] = mapped_column(String(80))
    asked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    session: Mapped[InterviewSession] = relationship(back_populates="turns")


# Interview khatam hone pe bani final report.
class InterviewReport(Base):
    __tablename__ = "interview_reports"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("interview_sessions.id", ondelete="CASCADE"), unique=True
    )
    technical: Mapped[dict] = mapped_column(JSONB)
    communication: Mapped[dict] = mapped_column(JSONB)
    improvement_plan: Mapped[list] = mapped_column(JSONB)
    generated_by: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# Camera ki sirf summary numbers (face dikha %, lighting...). Video/photo nahi.
class CameraObservation(Base):
    """Aggregated, observable setup conditions only (computed in the browser).

    No video, images or face landmarks/templates are stored.
    """

    __tablename__ = "camera_observations"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("interview_sessions.id", ondelete="CASCADE"), unique=True
    )
    metrics: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

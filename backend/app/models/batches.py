# ===== Yeh file kya karti hai =====
# Question pool ke batches aur unka audit log (migration 0005).
#   question_batches: batch 1, 2, ... (building -> active -> completed). Ek time pe ek hi active.
#   question_pool_audit: har rebalance / utilization check / batch generation ka record.

"""Question batches and the pool audit log."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Identity, Index, Integer, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class QuestionBatch(Base):
    __tablename__ = "question_batches"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    batch_number: Mapped[int] = mapped_column(Integer, unique=True)
    status: Mapped[str] = mapped_column(Text, default="building", server_default="building")
    size_target: Mapped[int] = mapped_column(Integer)
    target_ai_ratio: Mapped[float] = mapped_column(Float, default=0.7, server_default="0.7")
    utilization_threshold: Mapped[float] = mapped_column(Float, default=0.9, server_default="0.9")
    size: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    ai_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    authentic_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    served_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    utilization: Mapped[float] = mapped_column(Float, default=0.0, server_default="0")
    meta: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint("status IN ('building','active','completed','failed')", name="ck_question_batches_status"),
        Index("uq_question_batches_one_active", "status", unique=True, postgresql_where=text("status = 'active'")),
    )


class QuestionPoolAudit(Base):
    __tablename__ = "question_pool_audit"

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    batch_id: Mapped[int | None] = mapped_column(ForeignKey("question_batches.id", ondelete="SET NULL"), index=True)
    action: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    message: Mapped[str | None] = mapped_column(Text)
    details: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

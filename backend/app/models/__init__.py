# ===== Yeh file kya karti hai =====
# Saare models ek jagah import - taaki Alembic ko saare tables dikh jaayein.

"""Import every model so Alembic and SQLAlchemy see the full schema."""

from app.models.assessment import AssessmentAttempt, AssessmentTemplate, AttemptItem, AttemptSection
from app.models.batches import QuestionBatch, QuestionPoolAudit
from app.models.coding import CodingProblem, CodingSetItem, CodingSubmission, CodingTestCase
from app.models.core import AppMeta, Company, PasswordResetToken, Question, User
from app.models.patterns import (
    Notification,
    PatternSource,
    PracticeAnswer,
    QuestionAnswerUnlock,
    QuestionPatternSource,
    QuestionReport,
    UserSeenQuestion,
)
from app.models.interview import (
    CameraObservation,
    InterviewReport,
    InterviewSession,
    InterviewTurn,
    Resume,
)

__all__ = [
    "AppMeta",
    "PasswordResetToken",
    "AssessmentAttempt",
    "AssessmentTemplate",
    "AttemptItem",
    "AttemptSection",
    "CameraObservation",
    "CodingProblem",
    "CodingSubmission",
    "CodingSetItem",
    "CodingTestCase",
    "Company",
    "InterviewReport",
    "InterviewSession",
    "InterviewTurn",
    "Notification",
    "PatternSource",
    "PracticeAnswer",
    "Question",
    "QuestionAnswerUnlock",
    "QuestionBatch",
    "QuestionPoolAudit",
    "QuestionPatternSource",
    "QuestionReport",
    "Resume",
    "User",
    "UserSeenQuestion",
]

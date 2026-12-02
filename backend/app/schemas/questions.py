# ===== Yeh file kya karti hai =====
# Question bank ke schemas. Candidate wale output me answer key nahi hoti.

"""Question bank schemas.

Candidate-facing output (QuestionPublic) never includes the answer key.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator

from app.schemas.common import ORMModel

Difficulty = Literal["easy", "medium", "hard"]
# Migration 0005: two source types. Old names are still accepted on input (mapped in QuestionCreate).
SourceType = Literal["ai_generated", "authentic"]
VerificationStatus = Literal["unverified", "reviewed", "verified", "rejected"]
QuestionType = Literal["mcq", "numeric", "subjective", "coding"]
Category = Literal[
    "numerical_ability",
    "quantitative_aptitude",
    "logical_reasoning",
    "verbal_ability",
    "data_interpretation",
    "programming_logic",
    "cs_fundamentals",
    "technical",
    "hr",
    "behavioural",
    "managerial",
    "ui_ux_design",
    "general",
]


# Naya question banane/edit karne ka input (admin).
class QuestionCreate(BaseModel):
    question_text: str = Field(min_length=1, max_length=4000)
    topic: str = Field(min_length=1, max_length=100)
    difficulty: Difficulty
    source_type: SourceType
    source_url: HttpUrl | None = None
    source_name: str | None = Field(default=None, max_length=200)
    source_reference: str | None = Field(default=None, max_length=2000)  # attribution / provenance notes
    explanation: str | None = Field(default=None, max_length=8000)
    category: Category = "general"
    question_type: QuestionType = "subjective"
    options: list[str] | None = Field(default=None, max_length=8)
    correct_option_index: int | None = Field(default=None, ge=0)
    numeric_answer: float | None = None
    numeric_tolerance: float | None = Field(default=None, ge=0)
    company_id: int  # required: every question belongs to a company (no blank/general)
    year: int | None = Field(default=None, ge=1990, le=2100)
    recruitment_round: str | None = Field(default=None, max_length=100)
    verification_status: VerificationStatus = "unverified"
    license_note: str | None = Field(default=None, max_length=500)
    tags: list[str] = Field(default_factory=list, max_length=20)
    similar_to: str | None = Field(default=None, max_length=200)

    # Purane naam: original_practice -> ai_generated, official_sample -> authentic.
    @field_validator("source_type", mode="before")
    @classmethod
    def map_legacy_source_type(cls, value):
        from app.core.constants import LEGACY_SOURCE_TYPES

        return LEGACY_SOURCE_TYPES.get(value, value) if isinstance(value, str) else value

    # Shuru aur end ke extra spaces hata do.
    @field_validator("question_text", "topic", mode="before")
    @classmethod
    def remove_extra_spaces(cls, value):
        # Validation se pehle shuru aur end ke spaces hatao.
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("options")
    @classmethod
    def clean_options(cls, value):
        if value is None:
            return value
        cleaned = [o.strip() for o in value]
        if any(not o or len(o) > 500 for o in cleaned):
            raise ValueError("Options must be 1-500 characters")
        if len(set(cleaned)) != len(cleaned):
            raise ValueError("Options must be unique")
        return cleaned

    # Rules check: official sample ko URL chahiye, MCQ ko options + sahi answer, etc.
    @model_validator(mode="after")
    def check_consistency(self):
        # Authentic question ke liye source URL + source name required hai.
        if self.source_type == "authentic":
            if self.source_url is None:
                raise ValueError("Authentic questions need a source_url")
            if not self.source_name:
                self.source_name = self.source_url.host or "Public source"
        # Generated questions must never look like authentic past papers.
        if (self.year is not None or self.recruitment_round) and self.source_type != "authentic":
            raise ValueError("Year/recruitment round can only be set for authentic (sourced) questions")
        if self.question_type == "mcq":
            if not self.options or len(self.options) < 2:
                raise ValueError("MCQ questions need at least 2 options")
            if self.correct_option_index is None or self.correct_option_index >= len(self.options):
                raise ValueError("MCQ questions need a valid correct_option_index")
        elif self.question_type == "numeric":
            if self.numeric_answer is None:
                raise ValueError("Numeric questions need numeric_answer")
        else:
            if self.options or self.correct_option_index is not None:
                raise ValueError("Only MCQ questions can have options")
        return self


class CompanyBrief(ORMModel):
    id: int
    slug: str
    name: str


# Candidate ko dikhne wala question (answer ke bina).
class QuestionPublic(ORMModel):
    """What candidates see in the question bank (no answer key)."""

    id: int
    question_text: str
    topic: str
    difficulty: str
    category: str
    question_type: str
    options: list[str] | None
    source_type: str
    source_url: str | None
    year: int | None
    recruitment_round: str | None
    verification_status: str
    license_note: str | None
    tags: list[str]
    company: CompanyBrief | None
    # Candidate ka apna haal (sirf question bank list me bhara jaata hai).
    seen: bool = False  # dekha / answer kiya kahin bhi (bank, practice, test)
    last_result: bool | None = None  # bank/practice me last answer sahi tha? None = abhi answer nahi kiya
    source_name: str | None = None
    source_reference: str | None = None
    batch_id: int | None = None
    is_active: bool = True
    created_at: datetime | None = None
    similar_to: str | None = None  # "TCS NQT · Time and work" - is type ka question
    check_summary: str | None = None  # generated question ke answer checks ka chhota summary
    answer_check: str | None = None  # code_computed | code_executed | published_source | ai_checked | admin_verified
    answer_check_label: str | None = None  # "Calculated by code" / "Matches published source" / ...
    answer_source: dict | None = None  # {"title", "url"} jab answer published source se mila
    pattern_basis: list[dict] = []  # "Pattern based on: <source> · <test> · <topic>"


# Answer + explanation ke saath (admin ya practice reveal).
class QuestionWithAnswer(QuestionPublic):
    """Explanations and answers (admins, or candidates in practice review)."""

    explanation: str | None
    correct_option_index: int | None
    numeric_answer: float | None
    numeric_tolerance: float | None
    generation_meta: dict | None = None  # admin ke liye: har check ka poora result
    is_hidden: bool = False
    answer_check: str | None = None  # how the key was verified: code_computed / code_executed / published_source / ai_checked / admin_verified


# Admin review: question ko verified (approve) ya rejected (students se chhupao) karo.
class ReviewRequest(BaseModel):
    verification_status: VerificationStatus


# Practice me user ka answer check karne ka input.
class PracticeCheckRequest(BaseModel):
    selected_option: int | None = Field(default=None, ge=0)
    numeric_response: float | None = Field(default=None, allow_inf_nan=False)
    shuffle: int | None = Field(default=None, ge=0, le=2**31 - 1)  # the bank's shuffle seed (option order)


class PracticeCheckResponse(BaseModel):
    is_correct: bool
    correct_option_index: int | None
    numeric_answer: float | None
    explanation: str | None

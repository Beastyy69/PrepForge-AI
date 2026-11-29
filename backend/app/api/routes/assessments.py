# ===== Yeh file kya karti hai =====
# Timed test routes: test shuru karo, answer do, section khatam, submit, result.
# Asli timer logic services/assessment_engine.py me hai.

"""Timed assessments: templates, attempts, answers, results."""

import random
from collections import defaultdict
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field, model_validator

from app.api.deps import AdminUser, CurrentUser
from app.api.deps import DB
from app.core.config import settings
from app.core.errors import AppError, not_found
from app.db.connection import Jsonb
from app.db.records import Record
from app.repositories import attempts as repo
from app.repositories.companies import get_company
from app.repositories.questions import get_question
from app.schemas.common import Page
from app.schemas.questions import Category, Difficulty
from app.services.assessments import assessment_engine as engine
from app.services.questions import reports
router = APIRouter(prefix="/assessments", tags=["assessments"])

# Har company pattern pe yeh label - kyunki yeh official test nahi hai.
PRACTICE_LABEL = (
    "Practice pattern inspired by publicly described formats. Not an official or verified "
    "company test; actual tests vary by year and role."
)
VERIFIED_LABEL = (
    "Section structure confirmed by the company's own published test page. Questions are original practice "
    "questions, not past papers."
)


# ---------- schemas ----------

# Ek section ka input: category, kitne questions, kitne seconds.
class SectionIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category: Category
    num_questions: int = Field(ge=1, le=100)
    duration_seconds: int = Field(ge=30, le=4 * 3600)
    difficulty: Difficulty | None = None
    topics: list[str] | None = Field(default=None, max_length=30)


class TemplateIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    company_id: int | None = None
    sections: list[SectionIn] = Field(min_length=1, max_length=10)
    marks_correct: float = Field(default=1.0, gt=0, le=100)
    negative_marks: float = Field(default=0.0, ge=0, le=100)
    pattern_verified: bool = False


class TemplateOut(BaseModel):
    id: int
    name: str
    description: str | None
    company: dict | None
    sections: list[dict]
    total_duration_seconds: int
    total_questions: int
    marks_correct: float
    negative_marks: float
    # True: each attempt randomly has no negative marking or -negative_marks_if_on per wrong answer
    negative_marks_random: bool = False
    negative_marks_if_on: float = 0.0
    pattern_verified: bool
    pattern_label: str


# Test shuru karne ka input: template_id YA apne sections.
class StartAttemptIn(BaseModel):
    template_id: int | None = None
    # Custom practice test (when no template_id)
    title: str | None = Field(default=None, max_length=160)
    sections: list[SectionIn] | None = Field(default=None, max_length=10)
    marks_correct: float = Field(default=1.0, gt=0, le=100)
    negative_marks: float = Field(default=0.0, ge=0, le=100)

    @model_validator(mode="after")
    def one_source(self):
        if (self.template_id is None) == (self.sections is None):
            raise ValueError("Provide either template_id or sections")
        return self


# Answer save karne ka input: option / number / clear / mark for review.
class AnswerIn(BaseModel):
    selected_option: int | None = Field(default=None, ge=0)
    numeric_response: float | None = Field(default=None, allow_inf_nan=False)
    clear: bool = False
    marked_for_review: bool | None = None


# ---------- helpers ----------

# Template ko response format me badlo.
TEMPLATE_COLUMNS = """
    id, name, description, company_id, sections, marks_correct, negative_marks, pattern_verified, is_active,
    created_by, created_at
"""


def _template_out(t: Record, company: Record | None) -> TemplateOut:
    return TemplateOut(
        id=t.id,
        name=t.name,
        description=t.description,
        company={"id": company.id, "slug": company.slug, "name": company.name} if company else None,
        sections=t.sections,
        total_duration_seconds=sum(s["duration_seconds"] for s in t.sections),
        total_questions=sum(s["num_questions"] for s in t.sections),
        marks_correct=t.marks_correct,
        negative_marks=t.negative_marks,
        negative_marks_random=settings.practice_random_negative_marking,
        negative_marks_if_on=attempt_negative_value(t.negative_marks),
        pattern_verified=t.pattern_verified,
        pattern_label=VERIFIED_LABEL if t.pattern_verified else PRACTICE_LABEL,
    )


def attempt_negative_value(template_negative: float) -> float:
    return template_negative if template_negative > 0 else settings.practice_negative_marks


def pick_negative_marks(template_negative: float, rng: random.Random | None = None) -> float:
    """Template/company test: every new attempt randomly has negative marking or not (shown before starting
    a question, stored on the attempt, and used for scoring and the result page)."""
    if not settings.practice_random_negative_marking:
        return template_negative
    rng = rng or random.SystemRandom()
    return attempt_negative_value(template_negative) if rng.random() < settings.practice_negative_marking_chance else 0.0


# Attempt lao. Kisi aur ka ho to 404 (taaki IDs guess na ho sakein).
def _load_attempt(db, attempt_id: int, user_id: int, lock: bool = False) -> Record:
    attempt = repo.load_attempt(db, attempt_id, lock=lock)  # lock=True -> SELECT ... FOR UPDATE
    # Same 404 for "missing" and "someone else's" so IDs can't be probed.
    if attempt is None or attempt.user_id != user_id:
        raise not_found("Attempt")
    return attempt


# Chalte test ki state user ko - sahi answer kabhi nahi bhejte.
def _state(attempt: Record, now: datetime) -> dict:
    """Candidate view of a running attempt. Never includes answer keys."""
    sections = []
    for s in attempt.sections:
        items = [i for i in attempt.items if i.section_id == s.id]
        if attempt.status != "in_progress" or s.ended_at is not None:
            state = "closed"
        elif s.position == attempt.current_section_index:
            state = "active"
        else:
            state = "locked"
        sections.append(
            {
                "position": s.position,
                "name": s.name,
                "category": s.category,
                "duration_seconds": s.duration_seconds,
                "status": state,
                "question_count": len(items),
                "answered_count": sum(1 for i in items if i.selected_option is not None or i.numeric_response is not None),
            }
        )
    body: dict = {
        "id": attempt.id,
        "title": attempt.title,
        "status": attempt.status,
        "server_time": now,
        "started_at": attempt.started_at,
        "deadline_at": attempt.deadline_at,
        "overall_remaining_seconds": engine.remaining_seconds(attempt.deadline_at, now)
        if attempt.status == "in_progress"
        else 0,
        "marks_correct": attempt.marks_correct,
        "negative_marks": attempt.negative_marks,
        "sections": sections,
        "current_section": None,
        "items": [],
    }
    if attempt.status == "in_progress":
        section = engine.current_section(attempt)
        deadline = engine.section_deadline(attempt, section)
        body["current_section"] = {
            "position": section.position,
            "name": section.name,
            "deadline_at": deadline,
            "remaining_seconds": engine.remaining_seconds(deadline, now),
        }
        body["items"] = [
            {
                "id": i.id,
                "position": i.position,
                "question_text": i.snapshot["question_text"],
                "question_type": i.snapshot["question_type"],
                "options": i.snapshot.get("options"),
                "topic": i.snapshot["topic"],
                "selected_option": i.selected_option,
                "numeric_response": i.numeric_response,
                "marked_for_review": i.marked_for_review,
                "visited": i.visited,
            }
            for i in attempt.items
            if i.section_id == section.id
        ]
    return body


# Attempt ka chhota summary (history list ke liye).
def _summary(a: Record) -> dict:
    return {
        "id": a.id,
        "title": a.title,
        "status": a.status,
        "started_at": a.started_at,
        "submitted_at": a.submitted_at,
        "score": a.score,
        "max_score": a.max_score,
        "percentage": round(100 * a.score / a.max_score, 1) if a.max_score else None,
        "correct_count": a.correct_count,
        "wrong_count": a.wrong_count,
        "unanswered_count": a.unanswered_count,
    }


# ---------- templates ----------

# Saare practice test templates.
@router.get("/templates", response_model=list[TemplateOut])
def list_templates(db: DB, _: CurrentUser):
    templates = [Record(r) for r in db.fetch_all(
        f"SELECT {TEMPLATE_COLUMNS} FROM assessment_templates WHERE is_active ORDER BY id"
    )]
    return [_template_out(t, get_company(db, t.company_id)) for t in templates]


# Naya template (admin).
@router.post("/templates", response_model=TemplateOut, status_code=201)
def create_template(body: TemplateIn, db: DB, admin: AdminUser):
    company = get_company(db, body.company_id)
    if body.company_id and company is None:
        raise AppError(422, "validation_error", "Unknown company_id")
    row = db.fetch_one(
        f"""
        INSERT INTO assessment_templates
            (name, description, company_id, sections, marks_correct, negative_marks, pattern_verified, created_by)
        VALUES (%(name)s, %(description)s, %(company_id)s, %(sections)s, %(marks_correct)s, %(negative_marks)s,
                %(pattern_verified)s, %(created_by)s)
        RETURNING {TEMPLATE_COLUMNS}
        """,
        {"name": body.name, "description": body.description, "company_id": body.company_id,
         "sections": Jsonb([s.model_dump() for s in body.sections]), "marks_correct": body.marks_correct,
         "negative_marks": body.negative_marks, "pattern_verified": body.pattern_verified, "created_by": admin.id},
    )
    db.commit()
    return _template_out(Record(row), company)


# ---------- attempts ----------

# Naya test shuru karo (questions randomly chune jaate hain).
@router.post("/attempts", status_code=201)
def start_attempt(body: StartAttemptIn, db: DB, user: CurrentUser):
    now = engine.utcnow()
    if body.template_id is not None:
        row = db.fetch_one(f"SELECT {TEMPLATE_COLUMNS} FROM assessment_templates WHERE id = %(id)s",
                           {"id": body.template_id})
        t = Record(row) if row else None
        if t is None or not t.is_active:
            raise not_found("Template")
        specs = [engine.SectionSpec(**s) for s in t.sections]
        attempt = engine.create_attempt(
            db, user, t.name, specs, t.marks_correct, pick_negative_marks(t.negative_marks), template=t,
            company_id=t.company_id, now=now,
        )
    else:
        specs = [engine.SectionSpec(**s.model_dump()) for s in body.sections or []]
        attempt = engine.create_attempt(
            db, user, body.title or "Custom practice test", specs, body.marks_correct, body.negative_marks, now=now
        )
    db.commit()
    return _state(attempt, now)


# User ki test history. Pehle expire hue tests auto-submit karo.
@router.get("/attempts", response_model=Page[dict])
def list_attempts(
    db: DB,
    user: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
):
    # Expire any stale in-progress attempts first so history is accurate. (No row lock here, as before.)
    now = engine.utcnow()
    params = {"user_id": user.id}
    for row in db.fetch_all(
        "SELECT id FROM assessment_attempts WHERE user_id = %(user_id)s AND status = 'in_progress'", params
    ):
        a = repo.load_attempt(db, row["id"])
        engine.refresh(a, now)
        repo.save_attempt(db, a)
    db.commit()
    total = db.fetch_value("SELECT count(*) FROM assessment_attempts WHERE user_id = %(user_id)s", params) or 0
    rows = db.fetch_all(
        f"""
        SELECT {repo.ATTEMPT_COLUMNS}
        FROM assessment_attempts
        WHERE user_id = %(user_id)s
        ORDER BY started_at DESC
        LIMIT %(limit)s OFFSET %(offset)s
        """,
        {**params, "limit": page_size, "offset": (page - 1) * page_size},
    )
    return Page(items=[_summary(Record(a)) for a in rows], total=total, page=page, page_size=page_size)


# Test ki current state. Time khatam ho gaya ho to yahin auto-submit hota hai.
@router.get("/attempts/{attempt_id}")
def get_attempt(attempt_id: int, db: DB, user: CurrentUser):
    now = engine.utcnow()
    attempt = _load_attempt(db, attempt_id, user.id, lock=True)
    engine.refresh(attempt, now)
    repo.save_attempt(db, attempt)
    db.commit()
    return _state(attempt, now)


# User ne ek question khola - isse time-per-question napte hain.
@router.post("/attempts/{attempt_id}/items/{item_id}/view")
def view_item(attempt_id: int, item_id: int, db: DB, user: CurrentUser):
    now = engine.utcnow()
    attempt = _load_attempt(db, attempt_id, user.id, lock=True)
    try:
        engine.view_item(attempt, item_id, now)
    finally:
        repo.save_attempt(db, attempt)  # keep any expiry that refresh() applied, even on an error
        db.commit()
    return _state(attempt, now)


# Answer save karo.
@router.put("/attempts/{attempt_id}/items/{item_id}")
def answer_item(attempt_id: int, item_id: int, body: AnswerIn, db: DB, user: CurrentUser):
    now = engine.utcnow()
    attempt = _load_attempt(db, attempt_id, user.id, lock=True)
    try:
        engine.save_answer(
            attempt,
            item_id,
            selected_option=body.selected_option,
            numeric_response=body.numeric_response,
            clear=body.clear,
            marked_for_review=body.marked_for_review,
            now=now,
        )
    finally:
        repo.save_attempt(db, attempt)
        db.commit()
    return _state(attempt, now)


# Section jaldi khatam karke agle section pe jao.
@router.post("/attempts/{attempt_id}/next-section")
def finish_section(attempt_id: int, db: DB, user: CurrentUser):
    now = engine.utcnow()
    attempt = _load_attempt(db, attempt_id, user.id, lock=True)
    try:
        engine.next_section(attempt, now)
    finally:
        repo.save_attempt(db, attempt)
        db.commit()
    return _state(attempt, now)


# Poora test submit.
@router.post("/attempts/{attempt_id}/submit")
def submit_attempt(attempt_id: int, db: DB, user: CurrentUser):
    now = engine.utcnow()
    attempt = _load_attempt(db, attempt_id, user.id, lock=True)
    engine.submit(attempt, now)
    repo.save_attempt(db, attempt)
    db.commit()
    return _summary(attempt)


# Result: score, sahi answers, explanation, topic-wise accuracy, time.
@router.get("/attempts/{attempt_id}/result")
def attempt_result(attempt_id: int, db: DB, user: CurrentUser):
    now = engine.utcnow()
    attempt = _load_attempt(db, attempt_id, user.id, lock=True)
    engine.refresh(attempt, now)
    repo.save_attempt(db, attempt)
    db.commit()
    if attempt.status == "in_progress":
        raise AppError(409, "attempt_in_progress", "Results are available after submission")

    by_topic: dict[str, dict] = defaultdict(lambda: {"attempted": 0, "correct": 0, "total": 0, "time_seconds": 0.0})
    by_section: dict[int, dict] = {}
    for s in attempt.sections:
        by_section[s.id] = {"name": s.name, "category": s.category, "score": 0.0, "correct": 0, "total": 0}
    items = []
    for i in attempt.items:
        snap = i.snapshot
        t = by_topic[snap["topic"]]
        t["total"] += 1
        t["time_seconds"] += i.time_spent_seconds
        if i.is_correct is not None:
            t["attempted"] += 1
        if i.is_correct:
            t["correct"] += 1
        sec = by_section[i.section_id]
        sec["score"] += i.marks_awarded or 0
        sec["total"] += 1
        sec["correct"] += 1 if i.is_correct else 0
        items.append(
            {
                "id": i.id,
                "position": i.position,
                "section": sec["name"],
                "question_text": snap["question_text"],
                "question_type": snap["question_type"],
                "options": snap.get("options"),
                "topic": snap["topic"],
                "difficulty": snap["difficulty"],
                "selected_option": i.selected_option,
                "numeric_response": i.numeric_response,
                "correct_option_index": snap.get("correct_option_index"),
                "numeric_answer": snap.get("numeric_answer"),
                "is_correct": i.is_correct,
                "marks_awarded": i.marks_awarded,
                "marked_for_review": i.marked_for_review,
                "time_spent_seconds": round(i.time_spent_seconds, 1),
                "explanation": snap.get("explanation"),
                "source_type": snap.get("source_type"),
                "answer_check_label": snap.get("answer_check_label"),
                "answer_source": snap.get("answer_source"),
                "pattern_basis": snap.get("pattern_basis") or [],
                "is_variant": bool(snap.get("variant")),
            }
        )
    topics = [
        {
            "topic": name,
            **v,
            "time_seconds": round(v["time_seconds"], 1),
            "accuracy": round(100 * v["correct"] / v["attempted"], 1) if v["attempted"] else None,
        }
        for name, v in sorted(by_topic.items())
    ]
    return {
        **_summary(attempt),
        "scoring_rules": {
            "marks_correct": attempt.marks_correct,
            "negative_marks": attempt.negative_marks,
            "note": "Objective, deterministic scoring. Unanswered questions score 0.",
        },
        "sections": list(by_section.values()),
        "topics": topics,
        "items": items,
    }


class ItemReportIn(BaseModel):
    reason: str = Field(min_length=5, max_length=1000)
    suggested_answer: str | None = Field(default=None, max_length=500)


# Attempt ke kisi question ka "answer galat hai" report (submit ke baad, result page se).
@router.post("/attempts/{attempt_id}/items/{item_id}/report", status_code=201)
def report_item(attempt_id: int, item_id: int, body: ItemReportIn, db: DB, user: CurrentUser):
    attempt = _load_attempt(db, attempt_id, user.id)
    item = repo.get_item(db, item_id)
    if item is None or item.attempt_id != attempt.id:
        raise not_found("Question")
    if attempt.status == "in_progress":
        raise AppError(409, "attempt_in_progress", "Report questions after submitting the test")
    reason, suggested = body.reason.strip(), (body.suggested_answer or "").strip() or None
    question = get_question(db, item.question_id) if item.question_id else None
    if question is not None:
        out = reports.report_question(db, user, question, reason, suggested, item.snapshot, item.id)
    else:
        out = reports.report_variant_item(db, user, item, reason, suggested)
    db.commit()
    return out

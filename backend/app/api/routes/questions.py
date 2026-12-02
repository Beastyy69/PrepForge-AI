# ===== Yeh file kya karti hai =====
# Question bank routes: list, search, filter, pagination, practice check.
# Create/edit/delete sirf admin kar sakta hai.

"""Question bank: search, filters, pagination. Writes are admin-only."""

import logging
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import AdminUser, CurrentUser
from app.api.deps import DB
from app.core.errors import AppError, not_found
from app.db.records import QuestionRecord
from app.repositories.companies import get_company
from app.repositories.questions import QUESTION_COLUMNS, fetch_questions, insert_question, save_question
from app.repositories.questions import get_question as load_question
from app.schemas.common import Message, Page
from app.schemas.questions import (
    Category,
    Difficulty,
    PracticeCheckRequest,
    PracticeCheckResponse,
    QuestionCreate,
    QuestionPublic,
    QuestionType,
    QuestionWithAnswer,
    ReviewRequest,
    SourceType,
    VerificationStatus,
)
from app.services.questions import hints
from app.services.questions import question_pool as pool
from app.services.assessments import scoring
router = APIRouter(prefix="/questions", tags=["questions"])
logger = logging.getLogger("prepforge.questions")


# Request body -> column values (company_id must exist).
def _values(body: QuestionCreate, db) -> dict:
    if body.company_id is not None and get_company(db, body.company_id) is None:
        raise AppError(422, "validation_error", "Unknown company_id")
    data = body.model_dump()
    data["source_url"] = str(body.source_url) if body.source_url else None
    return data


# Search index update karo. Fail ho jaye to bhi main kaam na ruke.
def _reindex(question: QuestionRecord) -> None:
    # Vector index is secondary; failures must never break the main write.
    try:
        from app.services.search.retrieval import get_retriever

        get_retriever().index_questions([question])
    except Exception:  # noqa: BLE001
        logger.warning("vector_index_failed", extra={"question_id": question.id})


# Candidate ko har question ke options apne (stable) order me dikhte hain; admin ko original order.
def _for_user(question: QuestionRecord, user, model=QuestionPublic, shuffle: int | None = None):
    out = model.model_validate(question)
    if user.role == "admin" or question.question_type != "mcq" or not question.options:
        return out
    order = pool.user_order(user.id, question.id, len(question.options), shuffle)
    out.options = [question.options[i] for i in order]
    if getattr(out, "correct_option_index", None) is not None:
        out.correct_option_index = order.index(question.correct_option_index)
    return out


def _maybe_next_batch(db) -> None:
    # Practice answers bhi utilization badhate hain -> threshold pahuncha to background me agla batch.
    from app.services.questions import batches

    try:
        batches.maybe_trigger(db)
    except Exception:  # noqa: BLE001 - pool bookkeeping must never break answering
        logger.exception("batch_trigger_failed")


def _visible(question: QuestionRecord | None, user) -> QuestionRecord:
    # 3+ reports -> hidden (admin review tak). Admin ko sab dikhta hai.
    if question is None or (question.is_hidden and user.role != "admin"):
        raise not_found("Question")
    return question


# Questions ki list: search (q), filters aur pages ke saath.
# Admins get the answer key, explanation and check results too (to judge approve / reject).
@router.get("", response_model=Page[QuestionWithAnswer] | Page[QuestionPublic])
def list_questions(
    db: DB,
    user: CurrentUser,
    q: Annotated[str | None, Query(max_length=200, description="Keyword search")] = None,
    topic: str | None = None,
    difficulty: Difficulty | None = None,
    category: Category | None = None,
    question_type: QuestionType | None = None,
    source_type: SourceType | None = None,
    verification_status: VerificationStatus | None = None,
    company: Annotated[str | None, Query(description="Company slug")] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    shuffle: Annotated[int | None, Query(ge=0, le=2**31 - 1, description="Per-visit shuffle seed")] = None,
):
    # Every filter is optional: a value of NULL (None in Python) switches that filter off.
    params = {
        "q": q or None,
        "q_like": f"%{q}%" if q else None,  # ILIKE pattern: text contains q (case-insensitive)
        "topic": topic.lower() if topic else None,
        "difficulty": difficulty or None,
        "category": category or None,
        "question_type": question_type or None,
        "source_type": source_type or None,
        "verification_status": verification_status or None,
        "company": company or None,
        "is_admin": user.role == "admin",
        "limit": page_size,
        "offset": (page - 1) * page_size,
    }
    if user.role != "admin":
        # Candidates: a personal, scrambled set of at most BANK_SIZE questions (authentic + AI mixed).
        matching = db.fetch_all(f"SELECT q.id, q.source_type FROM questions AS q WHERE {LIST_WHERE}", params)
        # Jo is user ne kahin bhi dekh/answer kar liye (bank, topic practice, test) woh set ke aakhir me.
        seen = pool.seen_ids(db, user.id, [r["id"] for r in matching])
        ids = pool.bank_selection(matching, user.id, shuffle=shuffle, seen=seen)
        page_ids = ids[params["offset"]: params["offset"] + page_size]
        rows = fetch_questions(db, f"SELECT {QUESTION_COLUMNS} FROM questions AS q WHERE q.id = ANY(%(ids)s)",
                               {"ids": page_ids}) if page_ids else []
        rank = {qid: i for i, qid in enumerate(page_ids)}
        rows.sort(key=lambda r: rank[r.id])
        state = pool.my_practice_state(db, user.id, page_ids)
        items = []
        for r in rows:
            out = _for_user(r, user, shuffle=shuffle)
            out.seen, out.last_result = state[r.id]["seen"], state[r.id]["last_result"]
            items.append(out)
        return Page(items=items, total=len(ids), page=page, page_size=page_size)

    total = db.fetch_value(f"SELECT count(*) FROM questions AS q WHERE {LIST_WHERE}", params)  # for pagination
    rows = fetch_questions(
        db,
        f"""
        SELECT {QUESTION_COLUMNS}
        FROM questions AS q
        WHERE {LIST_WHERE}
        ORDER BY q.id
        LIMIT %(limit)s OFFSET %(offset)s
        """,
        params,
    )
    return Page[QuestionWithAnswer](items=[_for_user(r, user, model=QuestionWithAnswer) for r in rows],
                                    total=total or 0, page=page, page_size=page_size)


# WHERE part of the question list (used for both the count and the page).
LIST_WHERE = """
    -- keyword search: full-text match OR the text simply contains the words
    (%(q)s::text IS NULL
        OR q.search_vector @@ websearch_to_tsquery('english', %(q)s)
        OR q.question_text ILIKE %(q_like)s)
    AND (%(topic)s::text IS NULL OR lower(q.topic) = %(topic)s)
    AND (%(difficulty)s::text IS NULL OR q.difficulty = %(difficulty)s)
    AND (%(category)s::text IS NULL OR q.category = %(category)s)
    AND (%(question_type)s::text IS NULL OR q.question_type = %(question_type)s)
    AND (%(source_type)s::text IS NULL OR q.source_type = %(source_type)s)
    AND (%(verification_status)s::text IS NULL OR q.verification_status = %(verification_status)s)
    -- rejected questions are hidden unless that status is asked for explicitly
    AND (%(verification_status)s::text IS NOT NULL OR q.verification_status <> 'rejected')
    -- hidden (reported) questions and questions outside the active batch: admins only
    AND (%(is_admin)s OR (q.is_hidden = false AND q.is_active))
    -- company slug -> only that company's questions
    AND (%(company)s::text IS NULL
        OR q.company_id IN (SELECT c.id FROM companies AS c WHERE c.slug = %(company)s))
"""


# Saare unique topics.
@router.get("/topics", response_model=list[str])
def list_topics(db: DB, _: CurrentUser):
    return [r["topic"] for r in db.fetch_all("SELECT DISTINCT topic FROM questions WHERE is_active ORDER BY topic")]


# Bank ka shuffle seed: list isi seed se aayi thi, to options ka order bhi isi se (check/answer/report me same).
ShuffleSeed = Annotated[int | None, Query(ge=0, le=2**31 - 1, description="Shuffle seed the list was loaded with")]


# Ek question (answer ke bina).
@router.get("/{question_id}", response_model=QuestionPublic)
def get_question(question_id: int, db: DB, user: CurrentUser, shuffle: ShuffleSeed = None):
    return _for_user(_visible(load_question(db, question_id), user), user, shuffle=shuffle)


# Hint: answer bataye bina chhoti madad (kabhi bhi mil sakti hai).
@router.get("/{question_id}/hint")
def get_hint(question_id: int, db: DB, user: CurrentUser):
    question = _visible(load_question(db, question_id), user)
    return {"hint": hints.build_hint(question)}


# Practice ke liye answer + explanation - student ko sirf apna answer check karne ke BAAD.
@router.get("/{question_id}/answer", response_model=QuestionWithAnswer)
def reveal_answer(question_id: int, db: DB, user: CurrentUser, shuffle: ShuffleSeed = None):
    """Reveal the explanation/answer (in this user's option order).

    Candidates get it only after submitting an answer via /check (objective questions); before that they
    can ask for /hint. Subjective questions have no check, so their key points stay available.
    """
    question = _visible(load_question(db, question_id), user)
    if (user.role != "admin" and question.question_type in ("mcq", "numeric")
            and not hints.is_unlocked(db, user.id, question.id)):
        raise AppError(403, "answer_locked", "Submit your answer first; use a hint if you are stuck")
    out = _for_user(question, user, QuestionWithAnswer, shuffle=shuffle)
    if user.role != "admin":
        out.generation_meta = None  # check details stay admin-only
    return out


# User ka answer sahi hai ya galat - simple Python se, AI se nahi.
@router.post("/{question_id}/check", response_model=PracticeCheckResponse)
def check_answer(question_id: int, body: PracticeCheckRequest, db: DB, user: CurrentUser):
    """Deterministic practice check (selected_option is in this user's option order)."""
    question = _visible(load_question(db, question_id), user)
    if question.question_type not in ("mcq", "numeric"):
        raise AppError(400, "not_objective", "Only MCQ and numeric questions can be auto-checked")
    shown_key = question.correct_option_index
    if user.role != "admin" and question.question_type == "mcq" and question.options:
        order = pool.user_order(user.id, question.id, len(question.options), body.shuffle)
        shown_key = order.index(question.correct_option_index)
    key = scoring.AnswerKey(question.question_type, shown_key, question.numeric_answer, question.numeric_tolerance)
    correct = scoring.is_correct(key, body.selected_option, body.numeric_response)
    if correct is None:
        raise AppError(422, "validation_error", "Choose an option or enter an answer first")
    hints.unlock(db, user.id, question.id)  # answer submitted -> answer + explanation may be shown now
    if user.role != "admin":
        # Seen + result save (analytics) + question "used" ho gaya (batch utilization).
        pool.record_practice_answer(db, user.id, question.id, "bank", question.topic, question.category, bool(correct))
    db.commit()
    _maybe_next_batch(db)
    return PracticeCheckResponse(
        is_correct=bool(correct),
        correct_option_index=shown_key,
        numeric_answer=question.numeric_answer,
        explanation=question.explanation,
    )


# Naya question (admin).
@router.post("", response_model=QuestionWithAnswer, status_code=status.HTTP_201_CREATED)
def create_question(body: QuestionCreate, db: DB, admin: AdminUser):
    values = _values(body, db)
    values["created_by"] = admin.id
    question_id = insert_question(db, values)
    db.commit()
    question = load_question(db, question_id)  # re-read: includes created_at, company, pattern sources
    _reindex(question)
    return question


# Question edit (admin).
@router.put("/{question_id}", response_model=QuestionWithAnswer)
def update_question(question_id: int, body: QuestionCreate, db: DB, _: AdminUser):
    question = load_question(db, question_id)
    if question is None:
        raise not_found("Question")
    for key, value in _values(body, db).items():
        setattr(question, key, value)
    save_question(db, question)  # UPDATE only the changed columns (+ updated_at); nothing changed -> no UPDATE
    db.commit()
    question = load_question(db, question_id)
    _reindex(question)
    return question


# Admin review: approve (verified) ya reject (students ko nahi dikhega).
@router.patch("/{question_id}/review", response_model=QuestionWithAnswer)
def review_question(question_id: int, body: ReviewRequest, db: DB, _: AdminUser):
    question = load_question(db, question_id)
    if question is None:
        raise not_found("Question")
    question.verification_status = body.verification_status
    save_question(db, question)
    db.commit()
    return load_question(db, question_id)


# Question delete (admin) + search index se bhi hatao.
@router.delete("/{question_id}", response_model=Message)
def delete_question(question_id: int, db: DB, _: AdminUser):
    if load_question(db, question_id) is None:
        raise not_found("Question")
    # Foreign keys do the rest: pattern links, seen-rows and reports are deleted (CASCADE),
    # attempt items keep their snapshot with question_id set to NULL.
    db.execute("DELETE FROM questions WHERE id = %(id)s", {"id": question_id})
    db.commit()
    try:
        from app.services.search.retrieval import get_retriever

        get_retriever().delete_question(question_id)
    except Exception:  # noqa: BLE001
        logger.warning("vector_delete_failed", extra={"question_id": question_id})
    return Message(message="Question deleted")

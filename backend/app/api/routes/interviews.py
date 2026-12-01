# ===== Yeh file kya karti hai =====
# Interview routes: interview shuru, ek-ek sawal, follow-up, report, camera data, transcription.
# AI wala kaam services/interview_ai.py me hai; yahan sirf flow control hai.

"""Interview sessions: one question at a time, follow-ups, reports, camera observations."""

import random
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, Query, UploadFile
from pydantic import BaseModel, Field, model_validator

from app.api.deps import CurrentUser, ai_rate_limit
from app.api.deps import DB
from app.core.config import settings
from app.core.errors import AppError, not_found
from app.db.connection import Jsonb
from app.db.records import Record, save_changes
from app.repositories.companies import get_company
from prepforge_ai.providers import stt
from app.schemas.common import Message, Page
from app.services.interviews import interview_report
from prepforge_ai.interview import speech_metrics
from prepforge_ai.interview.interview_ai import (
    CHECK_UNDERSTANDING, DISCLAIMER, RUBRIC, SCALE, TYPE_CATEGORIES, InterviewContext, get_interviewer, is_dont_know, overall,
)
from app.services.search.retrieval import SearchFilters, get_retriever

router = APIRouter(prefix="/interviews", tags=["interviews"])

# Interview ke allowed types.
InterviewType = Literal[
    "technical", "hr", "behavioural", "managerial", "resume", "project", "company", "combined", "ui_ux",
]
AUDIO_TYPES = {"audio/webm", "audio/ogg", "audio/wav", "audio/x-wav", "audio/mpeg", "audio/mp4", "audio/m4a"}


# Interview shuru karne ka input + consent rules.
class CreateInterview(BaseModel):
    interview_type: InterviewType
    mode: Literal["practice", "realistic"] = "practice"
    input_mode: Literal["text", "voice", "video"] = "text"  # video = video-call layout (camera + voice)
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    role_title: str | None = Field(default=None, max_length=120)
    company_id: int | None = None
    resume_id: int | None = None
    max_questions: int = Field(default=5, ge=1, le=15)
    camera_consent: bool = False
    microphone_consent: bool = False

    @model_validator(mode="after")
    def checks(self):
        if self.interview_type in ("resume", "project") and self.resume_id is None:
            raise ValueError("Resume and project interviews need a resume_id")
        if self.interview_type == "company" and self.company_id is None:
            raise ValueError("Company interviews need a company_id")
        if self.input_mode in ("voice", "video") and not self.microphone_consent:
            raise ValueError("Voice and video modes require explicit microphone consent")
        if self.input_mode == "video" and not self.camera_consent:
            raise ValueError("Video call mode requires explicit camera consent")
        return self


# User ka jawab (text ya voice transcript) ya skip.
class AnswerIn(BaseModel):
    answer_text: str = Field(default="", max_length=8000)
    answer_source: Literal["text", "voice"] = "text"
    audio_duration_seconds: float | None = Field(default=None, ge=0, le=3600)
    skipped: bool = False

    @model_validator(mode="after")
    def non_empty(self):
        if not self.skipped and not self.answer_text.strip():
            raise ValueError("Answer cannot be empty (use skipped=true to skip)")
        return self


# Camera ki sirf summary numbers - koi photo/video nahi.
class CameraMetrics(BaseModel):
    """Only observable setup conditions, aggregated in the browser. No images or landmarks."""

    samples: int = Field(ge=0, le=1_000_000)
    face_visible_ratio: float = Field(ge=0, le=1)
    multiple_faces_ratio: float = Field(ge=0, le=1)
    face_centered_ratio: float = Field(ge=0, le=1)
    low_light_ratio: float = Field(ge=0, le=1)
    looking_away_ratio: float = Field(default=0.0, ge=0, le=1)  # head turned away from the screen
    interruptions: int = Field(ge=0, le=100_000)  # times the face left the frame for > 3 s
    focus_reminders: int = Field(default=0, ge=0, le=100_000)  # reminders given in strict mode
    duration_seconds: float = Field(ge=0, le=36_000)


# ---------- helpers ----------

SESSION_COLUMNS = """
    id, user_id, interview_type, mode, input_mode, company_id, role_title, difficulty, resume_id, max_questions,
    status, provider, camera_consent, microphone_consent, created_at, ended_at
"""
TURN_COLUMNS = """
    id, session_id, position, kind, question_text, topic, sources, answer_text, answer_source, speech_metrics,
    evaluation, generated_by, asked_at, answered_at
"""
TURN_TRACKED = ("answer_text", "answer_source", "answered_at", "speech_metrics", "evaluation")
TURN_JSON = ("speech_metrics", "evaluation")
REPORT_COLUMNS = "id, session_id, technical, communication, improvement_plan, generated_by, created_at"


def _turn(row: dict) -> Record:
    return Record(row).remember(*TURN_TRACKED)


# Interview lao (saare sawal-jawab ke saath, position order me); kisi aur ka ho to 404.
def _load(db, session_id: int, user_id: int) -> Record:
    row = db.fetch_one(f"SELECT {SESSION_COLUMNS} FROM interview_sessions WHERE id = %(id)s", {"id": session_id})
    if row is None or row["user_id"] != user_id:
        raise not_found("Interview")
    s = Record(row).remember("status", "ended_at")
    s.turns = [_turn(r) for r in db.fetch_all(
        f"SELECT {TURN_COLUMNS} FROM interview_turns WHERE session_id = %(id)s ORDER BY position", {"id": s.id}
    )]
    return s


# Python me badli hui values database me likho (session + har turn).
def _save(db, s: Record) -> None:
    save_changes(db, "interview_sessions", s)
    for t in s.turns:
        save_changes(db, "interview_turns", t, json_columns=TURN_JSON)


def _get_resume(db, resume_id: int | None) -> Record | None:
    if not resume_id:
        return None
    row = db.fetch_one("SELECT id, user_id, status, parsed FROM resumes WHERE id = %(id)s", {"id": resume_id})
    return Record(row) if row else None


def _get_report(db, session_id: int) -> Record | None:
    row = db.fetch_one(f"SELECT {REPORT_COLUMNS} FROM interview_reports WHERE session_id = %(id)s", {"id": session_id})
    return Record(row) if row else None


# Practice me 2 follow-up, realistic me 1.
def _max_follow_ups(mode: str) -> int:
    return 2 if mode == "practice" else 1


# AI ko dene ke liye context banao: pichle sawal-jawab, resume, question bank se milte sawal.
def _context(db, s: Record, want_follow_up=False, last_eval=None) -> InterviewContext:
    company = get_company(db, s.company_id)
    resume = _get_resume(db, s.resume_id)
    turns = s.turns
    ctx = InterviewContext(
        interview_type=s.interview_type,
        mode=s.mode,
        difficulty=s.difficulty,
        role_title=s.role_title,
        company_name=company.name if company else None,
        resume=resume.parsed if resume and resume.parsed else None,
        transcript=[
            {"kind": t.kind, "question": t.question_text, "answer": t.answer_text, "topic": t.topic} for t in turns
        ],
        want_follow_up=want_follow_up,
        last_evaluation=last_eval,
        main_index=sum(1 for t in turns if t.kind == "main"),
    )
    if not want_follow_up:
        ctx.candidates = _bank_candidates(db, s, company, ctx.resume)
    return ctx


def _bank_ids(turns) -> set[int]:
    return {src["question_id"] for t in turns for src in (t.sources or []) if src.get("question_id")}


# Is user ke PICHLE interviews me kaunse bank sawal aa chuke (taaki har interview same sawal se shuru na ho).
def _history_ids(db, user_id: int, session_id: int, limit_sessions: int = 30) -> set[int]:
    rows = db.fetch_all(
        """
        SELECT t.sources FROM interview_turns t
        WHERE t.session_id IN (SELECT id FROM interview_sessions
                               WHERE user_id = %(u)s AND id <> %(s)s ORDER BY id DESC LIMIT %(n)s)
        """,
        {"u": user_id, "s": session_id, "n": limit_sessions},
    )
    return {src["question_id"] for r in rows for src in (r["sources"] or []) if src.get("question_id")}


# Interview type + company ke liye bank me kaunse topics hain (jaise "Operating systems", "DBMS").
def _bank_topics(db, categories: list[str], company_id: int | None) -> list[str]:
    rows = db.fetch_all(
        """
        SELECT DISTINCT topic FROM questions
        WHERE category = ANY(%(c)s) AND question_type = 'subjective' AND is_active
          AND verification_status <> 'rejected' AND is_hidden = false
          AND (%(co)s::int IS NULL OR company_id = %(co)s OR company_id IS NULL)
        """,
        {"c": categories, "co": company_id},
    )
    return sorted(r["topic"] for r in rows if r["topic"])


def _bank_candidates(db, s: Record, company, resume: dict | None) -> list[dict]:
    """RAG retrieval for the next MAIN question.

    Before this fix every interview sent the same query ("<role> <type> <company>"), whose words never appear
    in the bank, and only skipped questions from the current session - so the search returned nothing and the
    id-ordered fallback always put the same question first. Now:
      - the query targets a bank topic not yet covered in this interview (role/skills add context),
      - questions from this user's past interviews are skipped (until the bank runs out),
      - candidates are shuffled so the model is not always handed the same first question.
    """
    categories = list(TYPE_CATEGORIES[s.interview_type])
    current = _bank_ids(s.turns)
    history = _history_ids(db, s.user_id, s.id)
    used_topics = {(t.topic or "").lower() for t in s.turns if t.kind == "main"}
    topics = _bank_topics(db, categories, s.company_id)
    fresh_topics = [t for t in topics if t.lower() not in used_topics] or topics
    topic = random.choice(fresh_topics) if fresh_topics else ""

    query_parts = [topic, s.role_title or "", company.name if company else ""]
    if resume:
        query_parts += (resume.get("skills") or [])[:10]
    query = " ".join(p for p in query_parts if p) or s.interview_type

    def search(exclude: set[int]) -> list[dict]:
        filters = SearchFilters(categories=categories, question_types=["subjective"],
                                company_id=s.company_id, exclude_ids=exclude)
        found = get_retriever().search(db, query, filters, limit=8)["results"]
        if len(found) < 3:
            # Backup: matching bank questions in RANDOM order (was ORDER BY id -> always the same first question).
            seen = {r["question_id"] for r in found}
            found += [
                {"question_id": q["id"], "question_text": q["question_text"], "topic": q["topic"],
                 "difficulty": q["difficulty"]}
                for q in db.fetch_all(
                    """
                    SELECT id, question_text, topic, difficulty FROM questions
                    WHERE category = ANY(%(categories)s) AND question_type = 'subjective' AND is_active
                      AND verification_status <> 'rejected' AND is_hidden = false
                      AND (%(co)s::int IS NULL OR company_id = %(co)s OR company_id IS NULL)
                      AND NOT (id = ANY(%(exclude_ids)s::int[]))
                    ORDER BY random() LIMIT 10
                    """,
                    {"categories": categories, "co": s.company_id, "exclude_ids": sorted(exclude)},
                )
                if q["id"] not in seen
            ]
        return found

    found = search(current | history)
    if len(found) < 3:
        found = search(current)  # bank is small and the user has seen it all: allow repeats from past interviews
    random.shuffle(found)
    # Chosen topic first, then preferred difficulty; sort is stable so the shuffle survives within each group.
    found.sort(key=lambda r: ((r.get("topic") or "").lower() != topic.lower(), r["difficulty"] != s.difficulty))
    return found


# Score se: jawab galat tha? (NVIDIA correctness deta hai; mock nahi deta, tab relevance se.)
def _answer_was_wrong(evaluation: dict) -> bool:
    scores = evaluation.get("scores") or {}
    correctness = scores.get("correctness")
    if correctness is not None:
        return correctness <= 2
    return (scores.get("relevance") or 5) <= 1


# Agla sawal banwao aur save karo (source bhi yaad rakho).
def _ask_next(db, s: Record, want_follow_up=False, last_eval=None, purpose: str | None = None) -> Record:
    interviewer = get_interviewer()
    ctx = _context(db, s, want_follow_up, last_eval)
    q, generated_by = interviewer.next_question(ctx)
    sources = []
    if q.source_question_id:
        bank = db.fetch_one(
            "SELECT id, source_type, source_url, verification_status FROM questions WHERE id = %(id)s",
            {"id": q.source_question_id},
        )
        if bank:
            sources.append(
                {
                    "question_id": bank["id"],
                    "source_type": bank["source_type"],
                    "source_url": bank["source_url"],
                    "verification_status": bank["verification_status"],
                }
            )
    if not sources:
        sources.append({"generated": True, "by": generated_by})
    if purpose:
        sources[0]["purpose"] = purpose  # e.g. "check_understanding": related question after an explanation
    # New question: no answer yet; asked_at gets its database default (now()).
    row = db.fetch_one(
        f"""
        INSERT INTO interview_turns (session_id, position, kind, question_text, topic, sources, generated_by)
        VALUES (%(session_id)s, %(position)s, %(kind)s, %(question_text)s, %(topic)s, %(sources)s, %(generated_by)s)
        RETURNING {TURN_COLUMNS}
        """,
        {"session_id": s.id, "position": len(s.turns), "kind": q.kind, "question_text": q.question,
         "topic": q.topic, "sources": Jsonb(sources), "generated_by": generated_by},
    )
    turn = _turn(row)
    s.turns.append(turn)
    return turn


# Ek sawal-jawab ko response format me badlo.
def _turn_out(t: Record, show_eval: bool) -> dict:
    data = {
        "id": t.id,
        "position": t.position,
        "kind": t.kind,
        "question": t.question_text,
        "topic": t.topic,
        "sources": t.sources,
        "answer": t.answer_text,
        "answer_source": t.answer_source,
        "speech_metrics": t.speech_metrics,
        "asked_at": t.asked_at,
        "answered_at": t.answered_at,
        "generated_by": t.generated_by,
    }
    if show_eval and t.evaluation:
        data["evaluation"] = {**t.evaluation, "overall": overall(t.evaluation.get("scores", {}))}
    return data


# Poore interview ka response. Realistic mode me feedback end tak chhupa rehta hai.
def _session_out(db, s: Record) -> dict:
    show_eval = s.mode == "practice" or s.status == "completed"
    current = next((t for t in s.turns if t.answer_text is None), None)
    return {
        "id": s.id,
        "interview_type": s.interview_type,
        "mode": s.mode,
        "input_mode": s.input_mode,
        "difficulty": s.difficulty,
        "role_title": s.role_title,
        "company_id": s.company_id,
        "resume_id": s.resume_id,
        "max_questions": s.max_questions,
        "status": s.status,
        "provider": s.provider,
        "camera_consent": s.camera_consent,
        "microphone_consent": s.microphone_consent,
        "created_at": s.created_at,
        "ended_at": s.ended_at,
        "main_questions_asked": sum(1 for t in s.turns if t.kind == "main"),
        "current_turn_id": current.id if current else None,
        "turns": [_turn_out(t, show_eval) for t in s.turns],
        "disclaimer": DISCLAIMER,
    }


# ---------- routes ----------

# Feedback kis basis pe milta hai (rubric) - transparent rakhne ke liye.
@router.get("/rubric")
def rubric():
    return {"dimensions": RUBRIC, "scale": SCALE, "disclaimer": DISCLAIMER}


# Naya interview banao aur pehla sawal pucho.
@router.post("", status_code=201, dependencies=[Depends(ai_rate_limit)])
def create_interview(body: CreateInterview, db: DB, user: CurrentUser):
    if body.company_id is not None and get_company(db, body.company_id) is None:
        raise AppError(422, "validation_error", "Unknown company_id")
    if body.resume_id is not None:
        resume = _get_resume(db, body.resume_id)
        if resume is None or resume.user_id != user.id:
            raise AppError(422, "validation_error", "Unknown resume_id")
        if resume.status != "parsed":
            raise AppError(422, "resume_not_parsed", "This resume has no readable text")
    row = db.fetch_one(
        f"""
        INSERT INTO interview_sessions
            (user_id, interview_type, mode, input_mode, difficulty, role_title, company_id, resume_id,
             max_questions, status, provider, camera_consent, microphone_consent)
        VALUES (%(user_id)s, %(interview_type)s, %(mode)s, %(input_mode)s, %(difficulty)s, %(role_title)s,
                %(company_id)s, %(resume_id)s, %(max_questions)s, 'active', %(provider)s, %(camera_consent)s,
                %(microphone_consent)s)
        RETURNING {SESSION_COLUMNS}
        """,
        {**body.model_dump(include={"interview_type", "mode", "input_mode", "difficulty", "role_title",
                                    "company_id", "resume_id", "max_questions", "camera_consent",
                                    "microphone_consent"}),
         "user_id": user.id, "provider": get_interviewer().name},
    )
    s = Record(row).remember("status", "ended_at")
    s.turns = []
    _ask_next(db, s)
    db.commit()
    return _session_out(db, s)


# User ke purane interviews.
@router.get("", response_model=Page[dict])
def list_interviews(
    db: DB,
    user: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
):
    params = {"user_id": user.id}
    total = db.fetch_value("SELECT count(*) FROM interview_sessions WHERE user_id = %(user_id)s", params) or 0
    rows = db.fetch_all(
        """
        SELECT id, interview_type, mode, status, created_at
        FROM interview_sessions
        WHERE user_id = %(user_id)s
        ORDER BY created_at DESC
        LIMIT %(limit)s OFFSET %(offset)s
        """,
        {**params, "limit": page_size, "offset": (page - 1) * page_size},
    )
    ids = [r["id"] for r in rows]
    # For the sessions on this page: how many turns each has, and its report (if any).
    turn_counts = {r["session_id"]: r["n"] for r in db.fetch_all(
        "SELECT session_id, count(*) AS n FROM interview_turns WHERE session_id = ANY(%(ids)s) GROUP BY session_id",
        {"ids": ids},
    )}
    technical = {r["session_id"]: r["technical"] for r in db.fetch_all(
        "SELECT session_id, technical FROM interview_reports WHERE session_id = ANY(%(ids)s)", {"ids": ids}
    )}
    items = []
    for s in rows:
        items.append(
            {
                "id": s["id"],
                "interview_type": s["interview_type"],
                "mode": s["mode"],
                "status": s["status"],
                "created_at": s["created_at"],
                "questions": turn_counts.get(s["id"], 0),
                "overall_practice_score": technical[s["id"]].get("overall_practice_score")
                if s["id"] in technical else None,
            }
        )
    return Page(items=items, total=total, page=page, page_size=page_size)


# Ek interview ki detail.
@router.get("/{session_id}")
def get_interview(session_id: int, db: DB, user: CurrentUser):
    return _session_out(db, _load(db, session_id, user.id))


# Jawab save karo -> AI se feedback -> follow-up ya agla sawal ya interview khatam.
@router.post("/{session_id}/answer", dependencies=[Depends(ai_rate_limit)])
def answer(session_id: int, body: AnswerIn, db: DB, user: CurrentUser):
    s = _load(db, session_id, user.id)
    if s.status != "active":
        raise AppError(409, "interview_closed", "This interview has ended")
    turn = next((t for t in s.turns if t.answer_text is None), None)
    if turn is None:
        raise AppError(409, "no_open_question", "There is no open question")

    now = datetime.now(UTC)
    text = "" if body.skipped else body.answer_text.strip()
    turn.answer_text = text
    turn.answer_source = body.answer_source
    turn.answered_at = now
    if body.answer_source == "voice" and text:
        turn.speech_metrics = speech_metrics.compute(text, body.audio_duration_seconds)

    interviewer = get_interviewer()
    ctx = _context(db, s, want_follow_up=True)
    # Bank sawal ke key points (follow-up ho to uske main sawal ke) - scoring aur explanation dono me kaam aate hain.
    bank_id = next((src.get("question_id") for src in (turn.sources or []) if src.get("question_id")), None)
    if bank_id is None and turn.kind == "follow_up":
        parent = next((t for t in reversed(s.turns) if t.kind == "main"), None)
        bank_id = next((src.get("question_id") for src in (parent.sources or []) if src.get("question_id")), None) if parent else None
    bank = db.fetch_one("SELECT explanation FROM questions WHERE id = %(id)s", {"id": bank_id}) if bank_id else None
    key_points = bank["explanation"] if bank else None
    if body.skipped:
        evaluation = {
            "scores": {"relevance": 1, "correctness": None, "depth": 1, "structure": 1, "clarity": 1, "examples": 1},
            "strengths": [],
            "improvements": ["Question skipped. Review this topic and try it again later."],
            "suggested_answer": "",
            "follow_up_needed": False,
            "skipped": True,
        }
        evaluated_by = "rule:skipped"
    else:
        result, evaluated_by = interviewer.evaluate(ctx, turn.question_text, text, key_points)
        evaluation = result.model_dump()
    evaluation["evaluated_by"] = evaluated_by
    evaluation["disclaimer"] = DISCLAIMER

    # Practice mode: galat ya "pata nahi" jawab -> AI samjhata hai (explanation), phir related sawal ya agla sawal.
    struggled = s.mode == "practice" and (body.skipped or is_dont_know(text) or _answer_was_wrong(evaluation))
    if struggled:
        evaluation["struggled"] = True
        evaluation["explanation"] = (evaluation.get("explanation") or key_points or evaluation.get("suggested_answer") or
                                     "Review this topic: start with a one-line definition, then why it matters, then a small example.")
        evaluation["follow_up_needed"] = False  # the explain -> check flow below replaces the normal follow-up
    turn.evaluation = evaluation

    # Agla step simple Python rules se decide hota hai (AI se nahi).
    # Decide what happens next (deterministic control flow).
    follow_ups_in_a_row = 0
    for t in reversed(s.turns):
        if t.kind != "follow_up":
            break
        follow_ups_in_a_row += 1
    main_asked = sum(1 for t in s.turns if t.kind == "main")
    was_check = any(src.get("purpose") == CHECK_UNDERSTANDING for src in (turn.sources or []))
    wants_follow_up = evaluation.get("follow_up_needed") and follow_ups_in_a_row < _max_follow_ups(s.mode)
    if struggled and not body.skipped and not was_check and len(s.turns) < s.max_questions * 3:
        # Pehli baar atka: samjhane ke baad usi concept pe ek aasaan related sawal.
        focus = ("The candidate could not answer, so the correct answer was just explained to them: "
                 f"{evaluation['explanation'][:600]} Ask ONE short, simpler question about this same concept to check "
                 "that they understood it. Do not repeat the original question.")
        _ask_next(db, s, want_follow_up=True, purpose=CHECK_UNDERSTANDING,
                  last_eval={**evaluation, "purpose": CHECK_UNDERSTANDING, "follow_up_focus": focus[:900]})
    elif struggled:
        # Skip kiya, ya related sawal pe bhi atka: samjha diya, ab seedha agle sawal pe.
        if main_asked < s.max_questions:
            _ask_next(db, s)
        else:
            _finish(db, s)
    elif wants_follow_up and len(s.turns) < s.max_questions * 3:
        _ask_next(db, s, want_follow_up=True, last_eval=evaluation)
    elif main_asked < s.max_questions:
        _ask_next(db, s)
    else:
        _finish(db, s)
    _save(db, s)
    db.commit()
    return _session_out(db, s)


# Interview khatam: bina jawab wala sawal hatao aur report banao (ya purani report update karo).
def _finish(db, s: Record) -> Record:
    s.status = "completed"
    s.ended_at = s.ended_at or datetime.now(UTC)
    # Drop an unanswered trailing question so the report only covers real answers.
    for t in [t for t in s.turns if t.answer_text is None]:
        db.execute("DELETE FROM interview_turns WHERE id = %(id)s", {"id": t.id})
        s.turns.remove(t)
    data = interview_report.build(s, s.turns)
    params = {"session_id": s.id, "generated_by": s.provider, "technical": Jsonb(data["technical"]),
              "communication": Jsonb(data["communication"]), "improvement_plan": Jsonb(data["improvement_plan"])}
    report = _get_report(db, s.id)
    if report is None:
        row = db.fetch_one(
            f"""
            INSERT INTO interview_reports (session_id, technical, communication, improvement_plan, generated_by)
            VALUES (%(session_id)s, %(technical)s, %(communication)s, %(improvement_plan)s, %(generated_by)s)
            RETURNING {REPORT_COLUMNS}
            """,
            params,
        )
        report = Record(row)
    else:
        db.execute(
            """
            UPDATE interview_reports
            SET technical = %(technical)s, communication = %(communication)s, improvement_plan = %(improvement_plan)s
            WHERE session_id = %(session_id)s
            """,
            params,
        )
    # Keep the Python values (as the ORM did) for the response of this same request.
    report.technical, report.communication, report.improvement_plan = (
        data["technical"],
        data["communication"],
        data["improvement_plan"],
    )
    return report


# User ne khud interview khatam kiya.
@router.post("/{session_id}/end")
def end_interview(session_id: int, db: DB, user: CurrentUser):
    s = _load(db, session_id, user.id)
    if s.status == "active":
        report = _finish(db, s)
        _save(db, s)
        db.commit()
        return _report_out(db, s, report)
    return get_report(session_id, db, user)


# Report: technical feedback, communication, camera (alag-alag).
@router.get("/{session_id}/report")
def get_report(session_id: int, db: DB, user: CurrentUser):
    s = _load(db, session_id, user.id)
    return _report_out(db, s, _get_report(db, s.id))


def _report_out(db, s: Record, report: Record | None) -> dict:
    if report is None:
        raise AppError(409, "interview_in_progress", "The report is available after the interview ends")
    camera = db.fetch_one("SELECT metrics FROM camera_observations WHERE session_id = %(id)s", {"id": s.id})
    camera = Record(camera) if camera else None
    return {
        "session": {k: v for k, v in _session_out(db, s).items() if k != "turns"},
        "technical": report.technical,
        "communication": report.communication,
        "improvement_plan": report.improvement_plan,
        "camera_observations": {
            "metrics": camera.metrics if camera else None,
            "note": "Observable setup conditions only (framing, lighting, visibility). Never used in any score, "
            "and no video, images or facial templates are stored.",
        },
        "generated_by": report.generated_by,
        "created_at": report.created_at,
    }


# Interview + report + camera data delete.
@router.delete("/{session_id}", response_model=Message)
def delete_interview(session_id: int, db: DB, user: CurrentUser):
    s = _load(db, session_id, user.id)
    # ON DELETE CASCADE foreign keys also delete its turns, report and camera observations.
    db.execute("DELETE FROM interview_sessions WHERE id = %(id)s", {"id": s.id})
    db.commit()
    return Message(message="Interview and its report deleted")


# Camera summary save - sirf tab jab user ne camera consent diya ho.
@router.put("/{session_id}/camera-observations", response_model=Message)
def save_camera_observations(session_id: int, body: CameraMetrics, db: DB, user: CurrentUser):
    s = _load(db, session_id, user.id)
    if not s.camera_consent:
        raise AppError(403, "no_camera_consent", "Camera consent was not given for this interview")
    params = {"session_id": s.id, "metrics": Jsonb(body.model_dump())}
    exists = db.fetch_value("SELECT id FROM camera_observations WHERE session_id = %(session_id)s", params)
    if exists is None:
        db.execute("INSERT INTO camera_observations (session_id, metrics) VALUES (%(session_id)s, %(metrics)s)",
                   params)
    else:
        db.execute("UPDATE camera_observations SET metrics = %(metrics)s WHERE session_id = %(session_id)s", params)
    db.commit()
    return Message(message="Camera observations saved")


# Audio ko text me badlo. Audio save nahi hota, memory me hi process hota hai.
@router.post("/transcribe", dependencies=[Depends(ai_rate_limit)])
async def transcribe(user: CurrentUser, file: Annotated[UploadFile, File()]):
    """Batch speech-to-text. Audio is processed in memory and discarded."""
    content_type = (file.content_type or "").split(";")[0].strip()
    if content_type not in AUDIO_TYPES:
        raise AppError(415, "unsupported_media_type", "Unsupported audio format")
    audio = await file.read(settings.max_audio_bytes + 1)
    if len(audio) > settings.max_audio_bytes:
        raise AppError(413, "file_too_large", "Audio recording is too large")
    if not audio:
        raise AppError(400, "empty_file", "Empty audio")
    return stt.transcribe(audio, file.filename or "answer.webm", content_type)

# ===== Yeh file kya karti hai =====
# Admin ke 2 naye generators (pehla generator - question bank / assessments / companies - generation.py me hai):
#   /admin/generators/coding/...     AI se DSA coding problem banao (sandbox me verify), draft review, publish/delete.
#   /admin/generators/interview/...  AI se interview questions banao (alag interview bank ke reserve me).

"""Admin generators for coding problems and interview questions."""

import random
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.api.deps import DB, AdminUser
from app.core.config import settings
from app.core.errors import AppError, not_found
from app.providers import judge0
from app.services.coding import ai_generator
from app.services.interviews import interview_bank

router = APIRouter(prefix="/admin/generators", tags=["admin"])
Difficulty = Literal["easy", "medium", "hard"]


def _ai_ready() -> bool:
    return settings.llm_provider == "nvidia" and bool(settings.nvidia_api_key)


# ---------------------------------------------------------------- coding

class CodingJobIn(BaseModel):
    topic: str = Field(min_length=1, max_length=60)
    difficulty: Difficulty = "medium"
    count: int = Field(default=1, ge=1, le=3)


@router.get("/coding")
def coding_options(db: DB, _: AdminUser) -> dict:
    counts = db.fetch_one(
        """
        SELECT count(*) FILTER (WHERE published) AS published,
               count(*) FILTER (WHERE NOT published) AS drafts,
               count(*) FILTER (WHERE published AND origin = 'authentic') AS authentic,
               count(*) FILTER (WHERE published AND origin = 'ai_generated') AS ai_generated
        FROM coding_problems
        """
    )
    return {"topics": ai_generator.TOPICS, "ai_ready": _ai_ready(), "sandbox_ready": judge0.available(), **counts}


@router.post("/coding/jobs", status_code=202)
def coding_start(body: CodingJobIn, db: DB, _: AdminUser) -> dict:
    if not _ai_ready():
        raise AppError(503, "ai_unavailable", "The coding generator needs the NVIDIA model (LLM_PROVIDER=nvidia, NVIDIA_API_KEY).")
    if not judge0.available():
        raise AppError(503, "sandbox_unavailable", "The coding generator needs a code runner (Wandbox or Judge0) to verify problems.")
    return ai_generator.start_job(body.topic, body.difficulty, body.count, db)


@router.get("/coding/jobs/{job_id}")
def coding_job(job_id: str, _: AdminUser) -> dict:
    job = ai_generator.get_job(job_id)
    if job is None:
        raise not_found("Job")
    return job


@router.get("/coding/drafts")
def coding_drafts(db: DB, _: AdminUser) -> list[dict]:
    rows = db.fetch_all(
        """
        SELECT p.slug, p.title, p.difficulty, p.topic, p.created_at, p.published, p.generation_meta,
               (SELECT count(*) FROM coding_test_cases t WHERE t.problem_id = p.id) AS tests
        FROM coding_problems p WHERE p.source_type = 'ai_generated_admin'
        ORDER BY p.published, p.id DESC LIMIT 100
        """
    )
    for r in rows:
        meta = r.pop("generation_meta") or {}
        r["checks"] = {k: meta.get(k) for k in ("hidden_tests", "public_tests", "brute_force_compared", "sandbox")}
    return rows


def _admin_problem(db, slug: str) -> dict:
    row = db.fetch_one("SELECT id, source_type FROM coding_problems WHERE slug = %(s)s", {"s": slug})
    if row is None or row["source_type"] != "ai_generated_admin":
        raise not_found("Generated problem")
    return row


@router.post("/coding/problems/{slug}/publish")
def coding_publish(slug: str, db: DB, _: AdminUser) -> dict:
    _admin_problem(db, slug)
    db.execute("UPDATE coding_problems SET published = true WHERE slug = %(s)s", {"s": slug})
    db.commit()
    return {"slug": slug, "published": True}


@router.post("/coding/problems/{slug}/unpublish")
def coding_unpublish(slug: str, db: DB, _: AdminUser) -> dict:
    _admin_problem(db, slug)
    db.execute("UPDATE coding_problems SET published = false WHERE slug = %(s)s", {"s": slug})
    db.commit()
    return {"slug": slug, "published": False}


@router.delete("/coding/problems/{slug}")
def coding_delete(slug: str, db: DB, _: AdminUser) -> dict:
    _admin_problem(db, slug)
    db.execute("DELETE FROM coding_problems WHERE slug = %(s)s", {"s": slug})
    db.commit()
    return {"slug": slug, "deleted": True}


# ---------------------------------------------------------------- interview

class InterviewGenIn(BaseModel):
    category: Literal["technical", "hr", "behavioural", "managerial", "ui_ux_design"]
    count: int = Field(default=5, ge=1, le=20)


@router.get("/interview")
def interview_options(db: DB, _: AdminUser) -> dict:
    return {"categories": list(interview_bank.CATEGORIES), "ai_ready": _ai_ready(), "report": interview_bank.report(db)}


@router.post("/interview")
def interview_generate(body: InterviewGenIn, db: DB, _: AdminUser) -> dict:
    """New AI questions go to the category's reserve; the next batch (at 90% usage, or 'New batch') uses them first."""
    ids, generator = interview_bank.generate_ai(db, body.category, body.count, random.Random())
    db.commit()
    rows = db.fetch_all(
        """
        SELECT id, topic, difficulty, question_text, key_points, generated_by, status
        FROM interview_questions WHERE id = ANY(%(i)s::int[]) ORDER BY id
        """,
        {"i": ids},
    )
    return {"generator": generator, "requested": body.count, "created": rows}


@router.get("/interview/questions")
def interview_questions(db: DB, _: AdminUser, category: str = "technical", status: str = "reserve") -> list[dict]:
    return db.fetch_all(
        """
        SELECT id, topic, difficulty, origin, question_text, key_points, source_name, source_url, generated_by,
               status, times_used
        FROM interview_questions WHERE category = %(c)s AND status = %(s)s
        ORDER BY id DESC LIMIT 200
        """,
        {"c": category, "s": status},
    )


@router.delete("/interview/questions/{question_id}")
def interview_remove(question_id: int, db: DB, _: AdminUser) -> dict:
    """Never-asked questions are deleted; asked ones are retired (their history stays)."""
    row = db.fetch_one("SELECT times_used FROM interview_questions WHERE id = %(q)s", {"q": question_id})
    if row is None:
        raise not_found("Question")
    if row["times_used"]:
        db.execute("UPDATE interview_questions SET status = 'retired', batch_id = NULL WHERE id = %(q)s", {"q": question_id})
        result = "retired"
    else:
        db.execute("DELETE FROM interview_questions WHERE id = %(q)s", {"q": question_id})
        result = "deleted"
    db.commit()
    return {"id": question_id, "result": result}

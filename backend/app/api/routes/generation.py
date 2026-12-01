# ===== Yeh file kya karti hai =====
# Admin ke liye question generation routes:
#   GET  /admin/generation/topics?company=tcs   -> company ke topics + kaun sa method (template/AI) + kitne questions hain
#   POST /admin/generation/jobs                 -> generation job shuru (background me chalta hai)
#   GET  /admin/generation/jobs[/{id}]          -> job ki progress, saved aur rejected questions

"""Admin endpoints for company-style question generation."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.api.deps import AdminUser
from app.api.deps import DB
from app.core.config import settings
from app.core.errors import AppError, not_found
from app.providers import judge0
from app.db.records import Record
from app.repositories.companies import get_company_by_slug
from app.services.questions import generation_jobs
from app.services.questions.question_generation import find_topic, method_for, sections_for

router = APIRouter(prefix="/admin/generation", tags=["admin: generation"])


class JobIn(BaseModel):
    company: str = Field(min_length=1, max_length=60)  # company slug
    topic: str = Field(min_length=1, max_length=100)
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    count: int = Field(default=5, ge=1, le=60)  # pool target ~50 per company+topic


def _company(db, slug: str) -> Record:
    c = get_company_by_slug(db, slug)
    if c is None:
        raise not_found("Company")
    return c


# Company ke topics, har topic ka method aur abhi kitne generated questions hain.
@router.get("/topics")
def topics(company: str, db: DB, _: AdminUser):
    c = _company(db, company)
    ai_ready = settings.llm_provider == "nvidia" and bool(settings.nvidia_api_key)
    sections = []
    for s in sections_for(c):  # company test pattern + role tracks (e.g. UI/UX design)
        rows = []
        for t in s["topics"]:
            count = db.fetch_value(
                "SELECT count(*) FROM questions WHERE company_id = %(company_id)s AND lower(topic) = %(topic)s",
                {"company_id": c.id, "topic": t.lower()},
            ) or 0
            m = method_for(t)
            available = m == "template" or (ai_ready and (m == "ai" or judge0.available()))
            rows.append({"topic": t, "method": m, "available": available, "questions": count})
        sections.append({"name": s["name"], "category": s["category"], "topics": rows, "track": s.get("track")})
    return {"company": c.slug, "test_name": (c.topic_map or {}).get("test_name"), "ai_ready": ai_ready,
            "sandbox_ready": judge0.available(), "pool_target": 50, "sections": sections}


# Generation job shuru karo.
@router.post("/jobs", status_code=202)
def create_job(body: JobIn, db: DB, _: AdminUser):
    c = _company(db, body.company)
    found = find_topic(c, body.topic)
    if found is None:
        raise AppError(422, "unknown_topic", f"'{body.topic}' is not in {c.name}'s topic map")
    m = method_for(found["topic"])
    if m in ("ai", "code") and not (settings.llm_provider == "nvidia" and settings.nvidia_api_key):
        raise AppError(503, "ai_unavailable", "This topic needs the NVIDIA model. Set LLM_PROVIDER=nvidia and NVIDIA_API_KEY.")
    if m == "code" and not judge0.available():
        raise AppError(503, "sandbox_unavailable", "Code-output topics need the Judge0 sandbox (JUDGE0_URL) to verify answers.")
    return generation_jobs.start_job(c, found["topic"], body.difficulty, body.count, db)


# Saare recent jobs.
@router.get("/jobs")
def jobs(_: AdminUser):
    return generation_jobs.list_jobs()


# Ek job ki detail/progress.
@router.get("/jobs/{job_id}")
def job(job_id: str, _: AdminUser):
    j = generation_jobs.get_job(job_id)
    if j is None:
        raise not_found("Job")
    return j

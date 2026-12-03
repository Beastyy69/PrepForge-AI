# ===== Yeh file kya karti hai =====
# Admin dashboard ke routes (sirf admin):
#   GET   /admin/overview        -> poore platform ke numbers (users, questions, attempts, reports, batch)
#   GET   /admin/users           -> users ki list (search + page) aur har user ki activity
#   PATCH /admin/users/{id}      -> role (candidate/admin) ya account active/disabled badlo
#   POST  /admin/users/{id}/reset-link -> ek baar chalne wala password reset link (jab email band ho)
# Password hash kabhi response me nahi jaata. Admin khud ka role/status nahi badal sakta (lock-out se bachao).

"""Admin dashboard: platform overview and user management."""

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel

from app.api.deps import DB, AdminUser
from app.core.errors import AppError, not_found
from app.schemas.common import Page
from app.services.questions import batches

router = APIRouter(prefix="/admin", tags=["admin"])


class AdminUserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: Literal["candidate", "admin"]
    is_active: bool
    created_at: datetime
    attempts: int
    interviews: int
    coding_submissions: int
    last_active_at: datetime | None


class AdminUserUpdate(BaseModel):
    role: Literal["candidate", "admin"] | None = None
    is_active: bool | None = None


def _counts(db, sql: str) -> dict[str, int]:
    return {(r["k"] or "none"): r["n"] for r in db.fetch_all(sql)}


@router.get("/overview")
def overview(db: DB, _: AdminUser) -> dict:
    users = db.fetch_one(
        """
        SELECT count(*) AS total,
               count(*) FILTER (WHERE role = 'admin') AS admins,
               count(*) FILTER (WHERE NOT is_active) AS disabled,
               count(*) FILTER (WHERE created_at > now() - interval '7 days') AS new_7d
        FROM users
        """
    )
    questions = db.fetch_one(
        """
        SELECT count(*) AS total,
               count(*) FILTER (WHERE is_active) AS active,
               count(*) FILTER (WHERE is_hidden) AS hidden,
               count(*) FILTER (WHERE verification_status = 'unverified') AS unreviewed,
               count(*) FILTER (WHERE 'pattern-generated' = ANY(tags)) AS pattern_generated
        FROM questions
        """
    )
    questions["by_source"] = _counts(db, "SELECT source_type AS k, count(*) AS n FROM questions GROUP BY 1")
    questions["by_answer_check"] = _counts(db, "SELECT answer_check AS k, count(*) AS n FROM questions GROUP BY 1")
    activity = db.fetch_one(
        """
        SELECT (SELECT count(*) FROM assessment_attempts) AS attempts,
               (SELECT count(*) FROM assessment_attempts WHERE started_at > now() - interval '7 days') AS attempts_7d,
               (SELECT count(*) FROM interview_sessions) AS interviews,
               (SELECT count(*) FROM coding_submissions) AS coding_submissions,
               (SELECT count(*) FROM resumes) AS resumes,
               (SELECT count(*) FROM companies) AS companies,
               (SELECT count(*) FROM pattern_sources) AS pattern_sources
        """
    )
    open_reports = db.fetch_value("SELECT count(*) FROM question_reports WHERE status = 'open'")
    batch = batches.active_batch(db)
    pool = None
    if batch is not None:
        pool = {"batch_number": batch["batch_number"], **batches.utilization(db, batch["id"])}
        pool["threshold"] = batch["utilization_threshold"]
    return {"users": users, "questions": questions, "activity": activity, "open_reports": open_reports,
            "active_batch": pool}


USER_LIST = """
    SELECT u.id, u.email, u.full_name, u.role, u.is_active, u.created_at,
           (SELECT count(*) FROM assessment_attempts a WHERE a.user_id = u.id) AS attempts,
           (SELECT count(*) FROM interview_sessions s WHERE s.user_id = u.id) AS interviews,
           (SELECT count(*) FROM coding_submissions c WHERE c.user_id = u.id) AS coding_submissions,
           GREATEST((SELECT max(started_at) FROM assessment_attempts a WHERE a.user_id = u.id),
                    (SELECT max(created_at) FROM interview_sessions s WHERE s.user_id = u.id),
                    (SELECT max(created_at) FROM coding_submissions c WHERE c.user_id = u.id)) AS last_active_at
    FROM users u
"""
USER_WHERE = """
    WHERE (%(q_like)s::text IS NULL OR u.email ILIKE %(q_like)s OR u.full_name ILIKE %(q_like)s)
      AND (%(role)s::text IS NULL OR u.role = %(role)s)
"""


@router.get("/users", response_model=Page[AdminUserOut])
def list_users(
    db: DB,
    _: AdminUser,
    q: Annotated[str | None, Query(max_length=200, description="Search email or name")] = None,
    role: Literal["candidate", "admin"] | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
):
    params = {"q_like": f"%{q}%" if q else None, "role": role, "limit": page_size, "offset": (page - 1) * page_size}
    total = db.fetch_value(f"SELECT count(*) FROM users u {USER_WHERE}", params)
    rows = db.fetch_all(f"{USER_LIST} {USER_WHERE} ORDER BY u.created_at DESC, u.id DESC "
                        "LIMIT %(limit)s OFFSET %(offset)s", params)
    return Page(items=rows, total=total, page=page, page_size=page_size)


@router.patch("/users/{user_id}", response_model=AdminUserOut)
def update_user(user_id: int, body: AdminUserUpdate, db: DB, admin: AdminUser):
    if user_id == admin.id:
        raise AppError(400, "cannot_change_self", "You cannot change your own role or status")
    if db.fetch_value("SELECT 1 FROM users WHERE id = %(id)s", {"id": user_id}) is None:
        raise not_found("User")
    if body.role is not None:
        db.execute("UPDATE users SET role = %(role)s WHERE id = %(id)s", {"role": body.role, "id": user_id})
    if body.is_active is not None:
        db.execute("UPDATE users SET is_active = %(a)s WHERE id = %(id)s", {"a": body.is_active, "id": user_id})
    db.commit()
    return db.fetch_one(f"{USER_LIST} WHERE u.id = %(id)s", {"id": user_id})


class ResetLinkOut(BaseModel):
    link: str
    expires_at: datetime


# Email band ho (ya user ko mail na mile) to admin reset link banake user ko khud de sakta hai.
@router.post("/users/{user_id}/reset-link", response_model=ResetLinkOut)
def create_reset_link(user_id: int, db: DB, admin: AdminUser):
    from app.repositories import password_resets

    row = db.fetch_one("SELECT id, is_active FROM users WHERE id = %(id)s", {"id": user_id})
    if row is None:
        raise not_found("User")
    if not row["is_active"]:
        raise AppError(400, "user_disabled", "Enable the account before creating a reset link")
    token = password_resets.create_token(db, user_id, admin_id=admin.id)
    db.commit()
    info = password_resets.find_valid(db, token)
    return ResetLinkOut(link=password_resets.reset_link(token), expires_at=info.expires_at)


# ---------- interview question bank (separate from the MCQ bank) ----------

@router.get("/interview-bank")
def interview_bank_report(db: DB, _: AdminUser) -> list[dict]:
    """Per category: active batch, 60:40 split, how much of it has been used, reserve and retired counts."""
    from app.services.interviews import interview_bank

    return interview_bank.report(db)


@router.post("/interview-bank/{category}/rebuild")
def interview_bank_rebuild(category: str, db: DB, _: AdminUser) -> dict:
    """Start a new batch for one category now (normally automatic at 90% usage)."""
    from app.core.errors import not_found
    from app.services.interviews import interview_bank

    if category not in interview_bank.CATEGORIES:
        raise not_found("Category")
    result = interview_bank.build_batch(db, category, reason="admin")
    db.commit()
    return result

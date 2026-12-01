# ===== Yeh file kya karti hai =====
# "Report a wrong answer" + admin ki Reported queue + user notifications.
#   POST /questions/{id}/report                      (student)
#   GET  /admin/reports                              (admin: sabse zyada reports pehle)
#   POST /admin/reports/questions/{id}/resolve       (admin: fix / dismiss / reject)
#   POST /admin/reports/{report_id}/resolve          (admin: template-variant item ka report)
#   GET  /notifications, POST /notifications/{id}/read, POST /notifications/read-all

"""Wrong-answer reports, admin review queue and notifications."""

from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.api.deps import AdminUser, CurrentUser
from app.api.deps import DB
from app.core.errors import AppError, not_found
from app.repositories.questions import get_question
from app.services.questions import question_pool as pool
from app.services.questions import reports
router = APIRouter(tags=["reports"])


class ReportIn(BaseModel):
    reason: str = Field(min_length=5, max_length=1000)
    suggested_answer: str | None = Field(default=None, max_length=500)
    shuffle: int | None = Field(default=None, ge=0, le=2**31 - 1)  # question bank shuffle seed (option order)


class ResolveIn(BaseModel):
    action: Literal["fix", "dismiss", "reject"]
    correct_option_index: int | None = Field(default=None, ge=0)  # ORIGINAL (admin) option order
    numeric_answer: float | None = Field(default=None, allow_inf_nan=False)
    explanation: str | None = Field(default=None, max_length=8000)
    note: str | None = Field(default=None, max_length=1000)


# Student: is question ka answer galat lagta hai.
@router.post("/questions/{question_id}/report", status_code=201)
def report_question(question_id: int, body: ReportIn, db: DB, user: CurrentUser):
    q = get_question(db, question_id)
    if q is None or (q.is_hidden and user.role != "admin"):
        raise not_found("Question")
    snapshot = None
    if q.question_type == "mcq" and q.options:
        order = pool.user_order(user.id, q.id, len(q.options), body.shuffle)
        snapshot = {"question_text": q.question_text, "options": [q.options[i] for i in order], "option_order": order}
    out = reports.report_question(db, user, q, body.reason.strip(), (body.suggested_answer or "").strip() or None, snapshot)
    db.commit()
    return out


@router.get("/admin/reports")
def admin_reports(db: DB, _: AdminUser):
    return reports.reported_queue(db)


@router.post("/admin/reports/questions/{question_id}/resolve")
def resolve_question(question_id: int, body: ResolveIn, db: DB, admin: AdminUser):
    q = get_question(db, question_id)
    if q is None:
        raise not_found("Question")
    out = reports.resolve_question(db, admin, q, body.action, body.correct_option_index, body.numeric_answer,
                                   body.explanation, body.note)
    db.commit()
    return out


@router.post("/admin/reports/{report_id}/resolve")
def resolve_report(report_id: int, body: ResolveIn, db: DB, admin: AdminUser):
    r = reports.get_report(db, report_id)
    if r is None:
        raise not_found("Report")
    if r.question_id is not None:
        raise AppError(409, "use_question_resolve", "This report is about a bank question; resolve it by question id")
    if body.action == "reject":
        raise AppError(422, "validation_error", "Template variants can only be fixed or dismissed")
    out = reports.resolve_variant_report(db, admin, r, body.action, body.correct_option_index, body.note)
    db.commit()
    return out


# ---------- notifications ----------

@router.get("/notifications")
def list_notifications(db: DB, user: CurrentUser):
    # Newest 50; "unread" counts only these 50 (same as before).
    rows = db.fetch_all(
        """
        SELECT id, message, link, created_at, read_at
        FROM notifications
        WHERE user_id = %(user_id)s
        ORDER BY created_at DESC, id DESC
        LIMIT 50
        """,
        {"user_id": user.id},
    )
    return {
        "unread": sum(1 for n in rows if n["read_at"] is None),
        "items": [{"id": n["id"], "message": n["message"], "link": n["link"], "created_at": n["created_at"],
                   "read": n["read_at"] is not None} for n in rows],
    }


@router.post("/notifications/{notification_id}/read")
def read_notification(notification_id: int, db: DB, user: CurrentUser):
    n = db.fetch_one("SELECT id, user_id FROM notifications WHERE id = %(id)s", {"id": notification_id})
    if n is None or n["user_id"] != user.id:
        raise not_found("Notification")
    # COALESCE keeps the first read time if it was already read.
    db.execute("UPDATE notifications SET read_at = COALESCE(read_at, %(now)s) WHERE id = %(id)s",
               {"now": datetime.now(UTC), "id": n["id"]})
    db.commit()
    return {"id": n["id"], "read": True}


@router.post("/notifications/read-all")
def read_all(db: DB, user: CurrentUser):
    db.execute(
        "UPDATE notifications SET read_at = %(now)s WHERE user_id = %(user_id)s AND read_at IS NULL",
        {"now": datetime.now(UTC), "user_id": user.id},
    )
    db.commit()
    return {"ok": True}

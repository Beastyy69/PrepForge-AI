# ===== Yeh file kya karti hai =====
# "Galat answer" report flow:
#   - 1 report  -> admin ki "Reported" queue me; question live rehta hai
#   - 3+ alag users -> question apne aap chhup jaata hai (admin review tak)
#   - Admin fix -> nayi key save, admin-verified, purane attempts ka score dobara, reporters ko notification
#   - Admin dismiss -> answer sahi tha; question wapas live, reporters ko notification

"""Wrong-answer reports, admin resolution, past-attempt rescoring and reporter notifications."""

from collections import defaultdict
from datetime import UTC, datetime

import psycopg

from app.core.errors import AppError
from app.db.connection import Database, Jsonb
from app.db.records import QuestionRecord, Record, save_changes
from app.repositories import attempts as attempts_repo
from app.repositories.questions import get_question, save_question
from app.services.assessments import assessment_engine as engine
from app.services.questions import question_pool as pool

# Rows are plain Records; these names keep the type hints readable.
AttemptItem = QuestionReport = User = Record
Question = QuestionRecord
HIDE_AT = 3  # itne alag users report karein to question chhup jaata hai

REPORT_COLUMNS = """
    id, question_id, attempt_item_id, user_id, kind, reason, suggested_answer, question_snapshot, status,
    resolution_note, resolved_by, resolved_at, created_at
"""
REPORT_TRACKED = ("status", "resolved_by", "resolved_at", "resolution_note")


def _reports(db: Database, sql: str, params: dict | None = None) -> list[Record]:
    return [Record(r).remember(*REPORT_TRACKED) for r in db.fetch_all(sql, params)]


def _distinct_open_reporters(db: Database, question_id: int) -> int:
    # count(DISTINCT user_id): how many DIFFERENT users have an open report on this question.
    return db.fetch_value(
        """
        SELECT count(DISTINCT user_id)
        FROM question_reports
        WHERE question_id = %(question_id)s AND status = 'open' AND kind = 'user' AND user_id IS NOT NULL
        """,
        {"question_id": question_id},
    ) or 0


def _insert_report(db: Database, *, question_id, attempt_item_id, user_id, reason, suggested, snapshot) -> int:
    # question_snapshot is JSONB: a Python None is stored as JSON null (same as the old ORM code).
    return db.fetch_value(
        """
        INSERT INTO question_reports
            (question_id, attempt_item_id, user_id, kind, reason, suggested_answer, question_snapshot, status)
        VALUES (%(question_id)s, %(attempt_item_id)s, %(user_id)s, 'user', %(reason)s, %(suggested)s,
                %(snapshot)s, 'open')
        RETURNING id
        """,
        {"question_id": question_id, "attempt_item_id": attempt_item_id, "user_id": user_id, "reason": reason,
         "suggested": suggested, "snapshot": Jsonb(snapshot)},
    )


def report_question(db: Database, user: User, question: Question, reason: str, suggested: str | None,
                    snapshot: dict | None = None, attempt_item_id: int | None = None) -> dict:
    existing = db.fetch_value(
        """
        SELECT id FROM question_reports
        WHERE question_id = %(question_id)s AND user_id = %(user_id)s AND status = 'open'
        """,
        {"question_id": question.id, "user_id": user.id},
    )
    if existing:
        raise AppError(409, "already_reported", "You have already reported this question. An admin will review it.")
    try:
        report_id = _insert_report(db, question_id=question.id, attempt_item_id=attempt_item_id, user_id=user.id,
                                   reason=reason, suggested=suggested, snapshot=snapshot)
    except psycopg.errors.UniqueViolation as exc:  # parallel double-click hit the "one open report" unique index
        raise AppError(409, "already_reported", "You have already reported this question.") from exc
    count = _distinct_open_reporters(db, question.id)
    if count >= HIDE_AT and not question.is_hidden:
        question.is_hidden = True
        save_question(db, question)
    return {"report_id": report_id, "open_reports": count, "question_hidden": question.is_hidden}


def report_variant_item(db: Database, user: User, item: AttemptItem, reason: str, suggested: str | None) -> dict:
    """Template variant (question_id nahi hai) - report attempt item pe."""
    existing = db.fetch_value(
        """
        SELECT id FROM question_reports
        WHERE attempt_item_id = %(item_id)s AND user_id = %(user_id)s AND status = 'open'
        """,
        {"item_id": item.id, "user_id": user.id},
    )
    if existing:
        raise AppError(409, "already_reported", "You have already reported this question. An admin will review it.")
    report_id = _insert_report(db, question_id=None, attempt_item_id=item.id, user_id=user.id, reason=reason,
                               suggested=suggested, snapshot=item.snapshot)
    return {"report_id": report_id, "open_reports": 1, "question_hidden": False}


# ---------- admin queue ----------

def reported_queue(db: Database) -> list[dict]:
    """Open reports grouped by question (or by attempt item for template variants), most reported first."""
    rows = _reports(db, f"SELECT {REPORT_COLUMNS} FROM question_reports WHERE status = 'open' ORDER BY id")
    groups: dict[tuple, list[QuestionReport]] = defaultdict(list)
    for r in rows:
        groups[("q", r.question_id) if r.question_id else ("item", r.attempt_item_id or r.id)].append(r)
    out = []
    for (kind, key), reports in groups.items():
        q = get_question(db, key) if kind == "q" else None
        snap = reports[-1].question_snapshot or {}
        out.append({
            "group": f"{kind}:{key}",
            "question_id": q.id if q else None,
            "attempt_item_id": key if kind == "item" else None,
            "report_count": len({r.user_id for r in reports if r.user_id}) or len(reports),
            "is_hidden": q.is_hidden if q else False,
            "kinds": sorted({r.kind for r in reports}),
            "question_text": q.question_text if q else snap.get("question_text"),
            "options": q.options if q else snap.get("options"),
            "correct_option_index": q.correct_option_index if q else snap.get("correct_option_index"),
            "numeric_answer": q.numeric_answer if q else snap.get("numeric_answer"),
            "explanation": q.explanation if q else snap.get("explanation"),
            "topic": q.topic if q else snap.get("topic"),
            "answer_check": q.answer_check if q else snap.get("answer_check"),
            "is_variant": kind == "item",
            "reports": [
                {"id": r.id, "reason": r.reason, "suggested_answer": r.suggested_answer, "kind": r.kind,
                 "created_at": r.created_at,
                 # student ko jo order dikha tha (shuffled) - suggested "B" isi order me hai
                 "shown_options": (r.question_snapshot or {}).get("options")}
                for r in reports
            ],
        })
    out.sort(key=lambda g: (-g["report_count"], g["group"]))
    return out


def _notify(db: Database, user_ids: set[int], message: str, link: str | None = None) -> None:
    for uid in user_ids:
        db.execute(
            "INSERT INTO notifications (user_id, message, link) VALUES (%(user_id)s, %(message)s, %(link)s)",
            {"user_id": uid, "message": message, "link": link},
        )


def _close(db: Database, reports: list[QuestionReport], status: str, admin: User, note: str | None) -> set[int]:
    now = datetime.now(UTC)
    for r in reports:
        r.status, r.resolved_by, r.resolved_at, r.resolution_note = status, admin.id, now, note
        save_changes(db, "question_reports", r)
    return {r.user_id for r in reports if r.user_id}


def rescore_question(db: Database, question: Question) -> int:
    """Is question wale purane attempts: snapshot me nayi key (shuffle order ke hisaab se), phir score dobara."""
    items = [Record(r).remember("snapshot") for r in db.fetch_all(
        "SELECT id, attempt_id, snapshot FROM attempt_items WHERE question_id = %(question_id)s",
        {"question_id": question.id},
    )]
    touched: set[int] = set()
    for item in items:
        snap = dict(item.snapshot)
        if snap.get("variant"):
            continue
        if question.question_type == "mcq" and question.correct_option_index is not None:
            order = snap.get("option_order") or list(range(len(question.options or [])))
            snap["correct_option_index"] = order.index(question.correct_option_index)
        snap["numeric_answer"] = question.numeric_answer
        snap["explanation"] = question.explanation
        snap["answer_check"] = "admin_verified"
        snap["answer_check_label"] = "Verified by admin"
        item.snapshot = snap
        save_changes(db, "attempt_items", item, json_columns=("snapshot",))  # UPDATE ... SET snapshot
        touched.add(item.attempt_id)
    count = 0
    for aid in touched:
        attempt = attempts_repo.load_attempt(db, aid)  # reads the snapshots saved just above
        if attempt and attempt.status != "in_progress":
            engine.score_attempt(attempt)
            attempts_repo.save_attempt(db, attempt)
            count += 1
    return count


def resolve_question(db: Database, admin: User, question: Question, action: str, correct_option_index: int | None,
                     numeric_answer: float | None, explanation: str | None, note: str | None) -> dict:
    reports = _reports(db, f"SELECT {REPORT_COLUMNS} FROM question_reports WHERE question_id = %(id)s AND status = 'open'",
                       {"id": question.id})
    rescored = 0
    if action == "fix":
        old = {"correct_option_index": question.correct_option_index, "numeric_answer": question.numeric_answer}
        if question.question_type == "mcq":
            if correct_option_index is None or not 0 <= correct_option_index < len(question.options or []):
                raise AppError(422, "validation_error", "A valid correct_option_index is required")
            question.correct_option_index = correct_option_index
        elif question.question_type == "numeric":
            if numeric_answer is None:
                raise AppError(422, "validation_error", "numeric_answer is required")
            question.numeric_answer = numeric_answer
        if explanation:
            question.explanation = explanation
        question.verification_status = "verified"
        question.answer_check = "admin_verified"
        question.is_hidden = False
        meta = dict(question.generation_meta or {})
        meta["admin_fix"] = {"old": old, "new": {"correct_option_index": question.correct_option_index,
                                                   "numeric_answer": question.numeric_answer},
                             "by": admin.id, "at": datetime.now(UTC).isoformat(), "note": note}
        question.generation_meta = meta
        save_question(db, question)
        rescored = rescore_question(db, question)
        users = _close(db, reports, "resolved", admin, note)
        _notify(db, users, f"Thanks for your report. We corrected the answer to question #{question.id}"
                + (f" ({question.topic})" if question.topic else "") + " and updated your past scores.",
                f"/questions?highlight={question.id}")
    elif action == "dismiss":
        question.is_hidden = False
        if question.verification_status != "rejected":
            question.verification_status = "verified"
        save_question(db, question)
        users = _close(db, reports, "dismissed", admin, note)
        _notify(db, users, f"We reviewed your report on question #{question.id}: the published answer is correct."
                + (f" Note: {note}" if note else ""), f"/questions?highlight={question.id}")
    elif action == "reject":
        # Question hi theek nahi (ambiguous) - students se hamesha ke liye hatao.
        question.verification_status = "rejected"
        question.is_hidden = True
        save_question(db, question)
        users = _close(db, reports, "resolved", admin, note)
        _notify(db, users, f"Thanks for your report. Question #{question.id} has been removed from practice.")
    else:
        raise AppError(422, "validation_error", "action must be fix, dismiss or reject")
    return {"question_id": question.id, "action": action, "reports_closed": len(reports),
            "attempts_rescored": rescored, "notified": len(users)}


def get_report(db: Database, report_id: int) -> QuestionReport | None:
    found = _reports(db, f"SELECT {REPORT_COLUMNS} FROM question_reports WHERE id = %(id)s", {"id": report_id})
    return found[0] if found else None


def resolve_variant_report(db: Database, admin: User, report: QuestionReport, action: str,
                           correct_option_index: int | None, note: str | None) -> dict:
    """Template variant ka report: sirf us attempt item ki key badlo (template code ka bug alag se fix hota hai)."""
    reports = _reports(
        db,
        f"""
        SELECT {REPORT_COLUMNS} FROM question_reports
        WHERE attempt_item_id = %(item_id)s AND status = 'open' AND question_id IS NULL
        """,
        {"item_id": report.attempt_item_id},
    ) or [report]
    rescored = 0
    if action == "fix":
        item = attempts_repo.get_item(db, report.attempt_item_id) if report.attempt_item_id else None
        if item is None:
            raise AppError(404, "not_found", "Attempt item not found")
        snap = dict(item.snapshot)
        if correct_option_index is None or not 0 <= correct_option_index < len(snap.get("options") or []):
            raise AppError(422, "validation_error", "A valid correct_option_index is required")
        snap["correct_option_index"] = correct_option_index
        snap["answer_check"], snap["answer_check_label"] = "admin_verified", "Verified by admin"
        item.snapshot = snap
        save_changes(db, "attempt_items", item, json_columns=("snapshot",))
        attempt = attempts_repo.load_attempt(db, item.attempt_id)
        if attempt and attempt.status != "in_progress":
            engine.score_attempt(attempt)
            attempts_repo.save_attempt(db, attempt)
            rescored = 1
        status, msg = "resolved", "Thanks for your report. We corrected that question's answer and updated your score."
    elif action == "dismiss":
        status, msg = "dismissed", "We reviewed your report: the calculated answer is correct." + (f" Note: {note}" if note else "")
    else:
        raise AppError(422, "validation_error", "action must be fix or dismiss")
    users = _close(db, reports, status, admin, note)
    _notify(db, users, msg)
    return {"report_id": report.id, "action": action, "reports_closed": len(reports), "attempts_rescored": rescored,
            "notified": len(users)}


def rebuild_check(snapshot: dict) -> bool:
    """Variant ko seed se dobara bana ke dekho ki same question hai (review/audit ke liye)."""
    v = snapshot.get("variant")
    return bool(v) and pool.rebuild_variant(v)["question_text"] == snapshot["question_text"]

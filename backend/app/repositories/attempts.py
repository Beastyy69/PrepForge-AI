# ===== Yeh file kya karti hai =====
# Timed test (assessment attempt) ka SQL:
#   - attempt + uske sections + items load karo (zarurat ho to row LOCK ke saath: FOR UPDATE)
#   - engine Python me values badalta hai; save_attempt() sirf badle hue columns UPDATE karta hai.

"""SQL for assessment attempts, their sections and items."""

from datetime import datetime

from app.db.connection import Database, Jsonb
from app.db.records import Record, save_changes

ATTEMPT_COLUMNS = """
    id, user_id, template_id, title, status, marks_correct, negative_marks, selection_seed, started_at,
    deadline_at, submitted_at, current_section_index, viewing_item_id, viewing_since, score, max_score,
    correct_count, wrong_count, unanswered_count
"""
SECTION_COLUMNS = "id, attempt_id, position, name, category, duration_seconds, started_at, ended_at"
ITEM_COLUMNS = """
    id, attempt_id, section_id, question_id, position, snapshot, selected_option, numeric_response,
    marked_for_review, visited, time_spent_seconds, is_correct, marks_awarded, answered_at
"""

# Columns the engine may change (tracked so only real changes are written).
ATTEMPT_TRACKED = (
    "status", "submitted_at", "current_section_index", "viewing_item_id", "viewing_since", "score", "max_score",
    "correct_count", "wrong_count", "unanswered_count",
)
SECTION_TRACKED = ("started_at", "ended_at")
ITEM_TRACKED = (
    "snapshot", "selected_option", "numeric_response", "marked_for_review", "visited", "time_spent_seconds",
    "is_correct", "marks_awarded", "answered_at",
)


def _attempt(row: dict) -> Record:
    return Record(row).remember(*ATTEMPT_TRACKED)


def _section(row: dict) -> Record:
    return Record(row).remember(*SECTION_TRACKED)


def _item(row: dict) -> Record:
    return Record(row).remember(*ITEM_TRACKED)


def load_attempt(db: Database, attempt_id: int, lock: bool = False) -> Record | None:
    """The attempt with .sections and .items (both ordered by position), or None.

    lock=True adds FOR UPDATE: the attempt row stays locked until this transaction ends,
    so a second request for the same attempt waits instead of changing it at the same time.
    """
    sql = f"SELECT {ATTEMPT_COLUMNS} FROM assessment_attempts WHERE id = %(id)s"
    if lock:
        sql += " FOR UPDATE"
    row = db.fetch_one(sql, {"id": attempt_id})
    if row is None:
        return None
    attempt = _attempt(row)
    load_children(db, attempt)
    return attempt


def load_children(db: Database, attempt: Record) -> None:
    params = {"attempt_id": attempt.id}
    attempt.sections = [_section(r) for r in db.fetch_all(
        f"SELECT {SECTION_COLUMNS} FROM attempt_sections WHERE attempt_id = %(attempt_id)s ORDER BY position", params
    )]
    attempt.items = [_item(r) for r in db.fetch_all(
        f"SELECT {ITEM_COLUMNS} FROM attempt_items WHERE attempt_id = %(attempt_id)s ORDER BY position", params
    )]


def save_attempt(db: Database, attempt: Record) -> None:
    """Write back every column the engine changed (attempt, sections, items)."""
    save_changes(db, "assessment_attempts", attempt)
    for section in attempt.sections:
        save_changes(db, "attempt_sections", section)
    for item in attempt.items:
        save_changes(db, "attempt_items", item, json_columns=("snapshot",))


def insert_attempt(db: Database, *, user_id: int, template_id: int | None, title: str, marks_correct: float,
                   negative_marks: float, selection_seed: int, started_at: datetime, deadline_at: datetime) -> Record:
    row = db.fetch_one(
        f"""
        INSERT INTO assessment_attempts
            (user_id, template_id, title, status, marks_correct, negative_marks, selection_seed,
             started_at, deadline_at, current_section_index)
        VALUES (%(user_id)s, %(template_id)s, %(title)s, 'in_progress', %(marks_correct)s, %(negative_marks)s,
                %(selection_seed)s, %(started_at)s, %(deadline_at)s, 0)
        RETURNING {ATTEMPT_COLUMNS}
        """,
        {"user_id": user_id, "template_id": template_id, "title": title, "marks_correct": marks_correct,
         "negative_marks": negative_marks, "selection_seed": selection_seed, "started_at": started_at,
         "deadline_at": deadline_at},
    )
    # Keep the Python datetimes we just wrote (like the ORM did); RETURNING would give the same
    # moment converted to the database session's time zone.
    row.update(started_at=started_at, deadline_at=deadline_at)
    attempt = _attempt(row)
    attempt.sections, attempt.items = [], []
    return attempt


def insert_section(db: Database, attempt: Record, *, position: int, name: str, category: str,
                   duration_seconds: int, started_at: datetime | None) -> Record:
    row = db.fetch_one(
        f"""
        INSERT INTO attempt_sections (attempt_id, position, name, category, duration_seconds, started_at)
        VALUES (%(attempt_id)s, %(position)s, %(name)s, %(category)s, %(duration_seconds)s, %(started_at)s)
        RETURNING {SECTION_COLUMNS}
        """,
        {"attempt_id": attempt.id, "position": position, "name": name, "category": category,
         "duration_seconds": duration_seconds, "started_at": started_at},
    )
    row["started_at"] = started_at  # keep the Python value (see insert_attempt)
    section = _section(row)
    attempt.sections.append(section)
    return section


def insert_item(db: Database, attempt: Record, section: Record, *, question_id: int | None, position: int,
                snapshot: dict) -> Record:
    # A new question starts unanswered, not visited, with zero time spent.
    row = db.fetch_one(
        f"""
        INSERT INTO attempt_items
            (attempt_id, section_id, question_id, position, snapshot, marked_for_review, visited, time_spent_seconds)
        VALUES (%(attempt_id)s, %(section_id)s, %(question_id)s, %(position)s, %(snapshot)s, false, false, 0.0)
        RETURNING {ITEM_COLUMNS}
        """,
        {"attempt_id": attempt.id, "section_id": section.id, "question_id": question_id, "position": position,
         "snapshot": Jsonb(snapshot)},
    )
    item = _item(row)
    attempt.items.append(item)
    return item


def get_item(db: Database, item_id: int) -> Record | None:
    row = db.fetch_one(f"SELECT {ITEM_COLUMNS} FROM attempt_items WHERE id = %(id)s", {"id": item_id})
    return _item(row) if row else None

# ===== Yeh file kya karti hai =====
# questions table ka SQL. Question ke saath uski company aur pattern sources bhi load hote hain
# (pehle SQLAlchemy relationship khud karta tha, ab hum do chhoti queries se karte hain).

"""SQL for loading questions together with their company and pattern sources."""

from app.db.connection import Database, Jsonb
from app.db.records import QuestionRecord, Record, save_changes
from app.repositories.companies import COMPANY_COLUMNS

# Every column the API uses. (search_vector is left out: PostgreSQL computes it, nobody reads it in Python.)
QUESTION_COLUMNS = """
    q.id, q.question_text, q.topic, q.difficulty, q.source_type, q.recruitment_round, q.source_url,
    q.explanation, q.company_id, q.category, q.question_type, q.options, q.correct_option_index,
    q.numeric_answer, q.numeric_tolerance, q.year, q.verification_status, q.license_note, q.tags,
    q.similar_to, q.generation_meta, q.answer_check, q.is_hidden, q.created_by, q.created_at, q.updated_at,
    q.batch_id, q.is_active, q.source_name, q.source_reference
"""

# Columns code is allowed to change (tracked so an UPDATE only writes what changed).
WRITABLE_COLUMNS = (
    "question_text", "topic", "difficulty", "source_type", "recruitment_round", "source_url", "explanation",
    "company_id", "category", "question_type", "options", "correct_option_index", "numeric_answer",
    "numeric_tolerance", "year", "verification_status", "license_note", "tags", "similar_to",
    "generation_meta", "answer_check", "is_hidden", "created_by",
    "batch_id", "is_active", "source_name", "source_reference",
)
JSON_COLUMNS = ("options", "generation_meta")


def fetch_questions(db: Database, sql: str, params: dict | None = None) -> list[QuestionRecord]:
    """Run a SELECT that returns question rows, then attach .company and .pattern_sources."""
    questions = [QuestionRecord(row).remember(*WRITABLE_COLUMNS) for row in db.fetch_all(sql, params)]
    attach_relations(db, questions)
    return questions


def attach_relations(db: Database, questions: list[QuestionRecord]) -> None:
    if not questions:
        return
    # 1) The companies of these questions, in one query. "= ANY(list)" means "is in this list".
    company_ids = sorted({q.company_id for q in questions if q.company_id is not None})
    companies = {}
    if company_ids:
        rows = db.fetch_all(
            f"SELECT {COMPANY_COLUMNS} FROM companies WHERE id = ANY(%(ids)s)", {"ids": company_ids}
        )
        companies = {row["id"]: Record(row) for row in rows}
    # 2) The pattern sources linked through the question_pattern_sources join table.
    rows = db.fetch_all(
        """
        SELECT qps.question_id, ps.id, ps.company_id, ps.topic, ps.section, ps.source_url, ps.source_title,
               ps.date_accessed, ps.summary, ps.confidence, ps.observed, ps.created_at
        FROM question_pattern_sources AS qps
        JOIN pattern_sources AS ps ON ps.id = qps.pattern_source_id
        WHERE qps.question_id = ANY(%(ids)s)
        ORDER BY ps.id
        """,
        {"ids": [q.id for q in questions]},
    )
    sources: dict[int, list[Record]] = {}
    for row in rows:
        question_id = row.pop("question_id")
        sources.setdefault(question_id, []).append(Record(row))
    for q in questions:
        q.company = companies.get(q.company_id)
        q.pattern_sources = sources.get(q.id, [])


def get_question(db: Database, question_id: int | None) -> QuestionRecord | None:
    if question_id is None:
        return None
    found = fetch_questions(db, f"SELECT {QUESTION_COLUMNS} FROM questions AS q WHERE q.id = %(id)s",
                            {"id": question_id})
    return found[0] if found else None


def insert_question(db: Database, values: dict) -> int:
    """INSERT one question. `values` uses column names as keys; returns the new id.

    Columns not given get their database default (category, question_type, tags, ...).
    """
    for col in values:
        assert col in WRITABLE_COLUMNS, col  # column names come from our code, never from users
    values = dict(values)
    if values.get("company_id") is None:
        raise ValueError("Every question needs a company (company_id is required)")
    # Naya question by default abhi wale active batch me jaata hai (reserve ke liye is_active=False do).
    if values.get("is_active", True) and "batch_id" not in values:
        values["batch_id"] = db.fetch_value("SELECT id FROM question_batches WHERE status = 'active'")
    params = {c: (Jsonb(v) if c in JSON_COLUMNS else v) for c, v in values.items()}
    cols = ", ".join(values)
    placeholders = ", ".join(f"%({c})s" for c in values)
    return db.fetch_value(f"INSERT INTO questions ({cols}) VALUES ({placeholders}) RETURNING id", params)


def save_question(db: Database, q: QuestionRecord) -> bool:
    """Write changed columns back. updated_at = now() only when something really changed."""
    return save_changes(db, "questions", q, json_columns=JSON_COLUMNS, touch_updated_at=True)

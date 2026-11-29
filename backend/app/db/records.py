# ===== Yeh file kya karti hai =====
# Database row (dict) ko simple Python object banata hai: row["email"] -> user.email.
# Saath me "kya badla" track karta hai, taaki UPDATE me sirf badle hue columns jaayein.

"""Plain Python records for database rows, plus "save only what changed" UPDATE helper."""

import copy

from app.core.constants import ANSWER_CHECK_LABELS
from app.db.connection import Database, Jsonb


class Record:
    """A database row as an object.

    Record({"id": 1, "email": "a@b.c"}).email == "a@b.c"

    `remember()` stores a copy of the current column values; `changes()` later tells
    which columns were modified in Python, so we can UPDATE only those columns.
    """

    def __init__(self, row: dict | None = None, **extra) -> None:
        self.__dict__.update(row or {})
        self.__dict__.update(extra)

    def remember(self, *columns: str) -> "Record":
        self.__dict__["_saved"] = {c: copy.deepcopy(getattr(self, c)) for c in columns}
        return self

    def changes(self) -> dict:
        saved = self.__dict__.get("_saved", {})
        return {c: getattr(self, c) for c, old in saved.items() if getattr(self, c) != old}

    def __repr__(self) -> str:
        cols = {k: v for k, v in self.__dict__.items() if not k.startswith("_")}
        return f"{type(self).__name__}({cols})"


def save_changes(
    db: Database,
    table: str,
    record: Record,
    json_columns: tuple[str, ...] = (),
    touch_updated_at: bool = False,
) -> bool:
    """UPDATE only the columns that changed since record.remember(). Returns True if a row was updated.

    `table` and the column names come from our own code (never from user input);
    the VALUES are passed as parameters.
    """
    changed = record.changes()
    if not changed:
        return False  # nothing changed -> no UPDATE (same as SQLAlchemy)
    for col in changed:
        assert col.isidentifier(), col  # column names are our own attribute names
    assignments = [f"{col} = %({col})s" for col in changed]
    if touch_updated_at:
        assignments.append("updated_at = now()")
    params = {c: (Jsonb(v) if c in json_columns else v) for c, v in changed.items()}
    params["_id"] = record.id
    db.execute(f"UPDATE {table} SET {', '.join(assignments)} WHERE id = %(_id)s", params)
    record.remember(*record.__dict__["_saved"])  # the new values are now the saved ones
    return True


class QuestionRecord(Record):
    """A row of the questions table, plus the computed fields the API returns.

    Set by the loader (app/repositories/questions.py):
      .company          Record of the company (or None)
      .pattern_sources  list of pattern_source Records, ordered by id
    """

    @property
    def check_summary(self) -> str | None:
        """Students ko dikhane layak chhota summary ki answer kaise check hua."""
        checks = (self.generation_meta or {}).get("checks") or {}
        if self.answer_check == "admin_verified":
            return "Answer corrected and verified by an admin"
        if self.answer_check == "code_executed":
            return "Answer is the real output of running the code in a sandbox"
        if self.answer_check == "published_source":
            return "Answer matches a published source"
        if not checks:
            return None
        if "computed_answer" in checks:
            return "Answer calculated exactly by code"
        solves = [k for k in checks if k.startswith("independent_solve") and checks[k] == "pass"]
        if len(solves) >= 2:
            return f"Answer auto-checked: {len(solves)} independent AI solves agreed"
        return None

    @property
    def answer_check_label(self) -> str | None:
        return ANSWER_CHECK_LABELS.get(self.answer_check or "")

    @property
    def answer_source(self) -> dict | None:
        src = (self.generation_meta or {}).get("answer_source")
        return {"title": src["title"], "url": src["url"]} if src else None

    @property
    def pattern_basis(self) -> list[dict]:
        """UI line: 'Pattern based on: <source> · <company test> · <topic>'."""
        test = ((self.company.topic_map or {}).get("test_name") if self.company else None) or (
            self.company.name if self.company else None
        )
        return [
            {
                "source_title": ps.source_title,
                "source_url": ps.source_url,
                "confidence": ps.confidence,
                "test_name": test,
                "topic": ps.topic or self.topic,
            }
            for ps in self.pattern_sources
        ]

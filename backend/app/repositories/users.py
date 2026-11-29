# ===== Yeh file kya karti hai =====
# users table ka SQL: id/email se user lao, naya user banao.

"""SQL for the users table."""

from app.db.connection import Database
from app.db.records import Record

# password_hash is loaded because login/password-change need it; the API response
# schema (UserOut) never includes it.
USER_COLUMNS = "id, email, full_name, password_hash, role, is_active, created_at"


def get_user(db: Database, user_id: int) -> Record | None:
    row = db.fetch_one(f"SELECT {USER_COLUMNS} FROM users WHERE id = %(id)s", {"id": user_id})
    return Record(row) if row else None


def get_user_by_email(db: Database, email: str) -> Record | None:
    # Case-insensitive: compare the lower-cased column with the lower-cased email.
    # (The value is lower-cased in Python, exactly like the original code did.)
    row = db.fetch_one(
        f"SELECT {USER_COLUMNS} FROM users WHERE lower(email) = %(email)s", {"email": email.lower()}
    )
    return Record(row) if row else None


def insert_user(db: Database, email: str, full_name: str, password_hash: str, role: str) -> Record:
    # is_active and created_at get their database defaults (true, now()).
    # RETURNING sends the new row back, so we get the generated id and created_at.
    row = db.fetch_one(
        f"""
        INSERT INTO users (email, full_name, password_hash, role)
        VALUES (%(email)s, %(full_name)s, %(password_hash)s, %(role)s)
        RETURNING {USER_COLUMNS}
        """,
        {"email": email, "full_name": full_name, "password_hash": password_hash, "role": role},
    )
    return Record(row)

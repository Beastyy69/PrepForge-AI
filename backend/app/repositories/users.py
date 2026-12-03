# ===== Yeh file kya karti hai =====
# users table ka SQL: id/email se user lao, naya user banao.

"""SQL for the users table."""

from datetime import UTC, datetime

from app.db.connection import Database
from app.db.records import Record

# password_hash is loaded because login/password-change need it; the API response
# schema (UserOut) never includes it.
USER_COLUMNS = "id, email, full_name, password_hash, role, is_active, email_verified, created_at, password_changed_at"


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


def insert_user(
    db: Database, email: str, full_name: str, password_hash: str, role: str, email_verified: bool = False
) -> Record:
    # is_active and created_at get their database defaults (true, now()).
    # RETURNING sends the new row back, so we get the generated id and created_at.
    row = db.fetch_one(
        f"""
        INSERT INTO users (email, full_name, password_hash, role, email_verified)
        VALUES (%(email)s, %(full_name)s, %(password_hash)s, %(role)s, %(email_verified)s)
        RETURNING {USER_COLUMNS}
        """,
        {"email": email, "full_name": full_name, "password_hash": password_hash, "role": role,
         "email_verified": email_verified},
    )
    return Record(row)


# Register dobara kiya par email abhi verify nahi hua: naam/password naye wale se badlo.
# (Asli malik ko email squat karke rok na sake - jo code daalega wahi account lega.)
def reset_unverified_user(db: Database, user_id: int, full_name: str, password_hash: str) -> Record:
    row = db.fetch_one(
        f"""
        UPDATE users SET full_name = %(full_name)s, password_hash = %(password_hash)s
        WHERE id = %(id)s AND NOT email_verified
        RETURNING {USER_COLUMNS}
        """,
        {"id": user_id, "full_name": full_name, "password_hash": password_hash},
    )
    return Record(row)


# Naya password set karo. password_changed_at = ab; isse pehle bane saare login tokens bekaar.
# (App clock, not the DB clock, so it compares cleanly with the JWT "iat" made by this server.)
def set_password(db: Database, user_id: int, password_hash: str) -> None:
    db.execute(
        "UPDATE users SET password_hash = %(hash)s, password_changed_at = %(now)s WHERE id = %(id)s",
        {"hash": password_hash, "id": user_id, "now": datetime.now(UTC)},
    )


def mark_email_verified(db: Database, user_id: int) -> None:
    db.execute("UPDATE users SET email_verified = true WHERE id = %(id)s", {"id": user_id})

# ===== Yeh file kya karti hai =====
# Password reset tokens ka SQL. Asli token sirf user ke link me hota hai; DB me uska SHA-256 hash.
# Naya link banne pe purane unused links bekaar ho jaate hain. Link ek hi baar chalta hai.

"""SQL for one-time password reset tokens."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from app.core.config import settings
from app.db.connection import Database
from app.db.records import Record


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_token(db: Database, user_id: int, admin_id: int | None = None) -> str:
    """New one-time token for the user; any earlier unused tokens stop working. Returns the raw token."""
    token = secrets.token_urlsafe(32)
    now = datetime.now(UTC)
    db.execute(
        "UPDATE password_reset_tokens SET used_at = %(now)s WHERE user_id = %(u)s AND used_at IS NULL",
        {"u": user_id, "now": now},
    )
    db.execute(
        """
        INSERT INTO password_reset_tokens (user_id, token_hash, expires_at, created_by_admin_id)
        VALUES (%(u)s, %(h)s, %(exp)s, %(admin)s)
        """,
        {"u": user_id, "h": hash_token(token), "exp": now + timedelta(minutes=settings.password_reset_minutes),
         "admin": admin_id},
    )
    return token


def find_valid(db: Database, token: str) -> Record | None:
    """The unused, unexpired token row with its user's email/name, or None."""
    if not token or len(token) > 200:
        return None
    row = db.fetch_one(
        """
        SELECT t.id, t.user_id, t.expires_at, u.email, u.full_name, u.is_active
        FROM password_reset_tokens AS t JOIN users AS u ON u.id = t.user_id
        WHERE t.token_hash = %(h)s AND t.used_at IS NULL AND t.expires_at > now()
        """,
        {"h": hash_token(token)},
    )
    return Record(row) if row and row["is_active"] else None


def consume(db: Database, user_id: int) -> None:
    """Mark this token used and retire every other open token of the user."""
    db.execute(
        "UPDATE password_reset_tokens SET used_at = now() WHERE user_id = %(u)s AND used_at IS NULL",
        {"u": user_id},
    )


def reset_link(token: str) -> str:
    return f"{settings.frontend_url.rstrip('/')}/reset-password?token={token}"

# ===== Yeh file kya karti hai =====
# email_verification_codes table: 6-digit code banao, check karo, hatao.
# Database me sirf code ka HMAC hash jaata hai, asli code kabhi nahi.

"""One-time email verification codes (one active code per user)."""

import hashlib
import hmac
import math
import secrets
from datetime import UTC, datetime, timedelta

from app.core.config import settings
from app.core.security import jwt_secret
from app.db.connection import Database


def _hash(user_id: int, code: str) -> str:
    return hmac.new(jwt_secret().encode(), f"{user_id}:{code}".encode(), hashlib.sha256).hexdigest()


def seconds_until_resend(db: Database, user_id: int) -> int:
    """0 = naya code bhej sakte hain; warna kitne second ruko."""
    sent_at = db.fetch_value(
        "SELECT sent_at FROM email_verification_codes WHERE user_id = %(id)s", {"id": user_id}
    )
    if sent_at is None:
        return 0
    wait = settings.email_code_resend_seconds - (datetime.now(UTC) - sent_at).total_seconds()
    return max(0, math.ceil(wait))


def create_code(db: Database, user_id: int) -> str:
    """Naya code banao (purana code replace ho jaata hai). Asli code return hota hai - email ke liye."""
    code = f"{secrets.randbelow(1_000_000):06d}"
    db.execute(
        """
        INSERT INTO email_verification_codes (user_id, code_hash, expires_at, attempts, sent_at)
        VALUES (%(id)s, %(hash)s, %(expires)s, 0, now())
        ON CONFLICT (user_id) DO UPDATE
          SET code_hash = EXCLUDED.code_hash, expires_at = EXCLUDED.expires_at, attempts = 0, sent_at = now()
        """,
        {
            "id": user_id,
            "hash": _hash(user_id, code),
            "expires": datetime.now(UTC) + timedelta(minutes=settings.email_code_minutes),
        },
    )
    return code


def check_code(db: Database, user_id: int, code: str) -> str:
    """'ok' | 'invalid' | 'expired' | 'too_many_attempts' | 'missing'. Galat code pe attempts +1."""
    row = db.fetch_one(
        "SELECT code_hash, expires_at, attempts FROM email_verification_codes WHERE user_id = %(id)s FOR UPDATE",
        {"id": user_id},
    )
    if row is None:
        return "missing"
    if row["attempts"] >= settings.email_code_max_attempts:
        return "too_many_attempts"
    if row["expires_at"] <= datetime.now(UTC):
        return "expired"
    if hmac.compare_digest(row["code_hash"], _hash(user_id, code)):
        return "ok"
    db.execute(
        "UPDATE email_verification_codes SET attempts = attempts + 1 WHERE user_id = %(id)s", {"id": user_id}
    )
    return "invalid"


def delete_code(db: Database, user_id: int) -> None:
    db.execute("DELETE FROM email_verification_codes WHERE user_id = %(id)s", {"id": user_id})

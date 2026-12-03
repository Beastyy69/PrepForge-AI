# ===== Yeh file kya karti hai =====
# Security: password hash karna aur login token (JWT) banana/padhna.

"""Password hashing (bcrypt) and JWT access tokens."""

import logging
import secrets
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app.core.config import settings

logger = logging.getLogger("prepforge.security")
_dev_secret: str | None = None


# JWT secret lao. Development me na ho to temporary random secret (restart pe logout).
def jwt_secret() -> str:
    global _dev_secret
    if settings.jwt_secret:
        return settings.jwt_secret
    if settings.is_production:
        raise RuntimeError("JWT_SECRET must be set in production")
    # Dev fallback: random secret per process (logins reset on restart).
    if _dev_secret is None:
        logger.warning("JWT_SECRET not set; using a temporary per-process secret")
        _dev_secret = secrets.token_urlsafe(48)
    return _dev_secret


# Password ko bcrypt se hash karo. Database me asli password kabhi save nahi hota.
def hash_password(password: str) -> str:
    # bcrypt only uses the first 72 bytes; longer passwords are rejected at validation.
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


# Login ke time: diya gaya password hash se match karta hai ya nahi.
def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


# Used to keep login timing similar when the email doesn't exist.
# Galat email pe bhi utna hi time lage - taaki hacker emails guess na kar sake.
DUMMY_HASH = hash_password("timing-equaliser-not-a-real-password")


# Login ke baad token banao: user id + role + expiry time.
def create_access_token(user_id: int, role: str) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        # Millisecond issue time: lets a password reset retire tokens made earlier in the same second.
        "iat_ms": int(now.timestamp() * 1000),
        "exp": now + timedelta(minutes=settings.access_token_minutes),
    }
    return jwt.encode(payload, jwt_secret(), algorithm=settings.jwt_algorithm)


# Token check karo: sahi hai aur expire nahi hua.
def decode_access_token(token: str) -> dict:
    return jwt.decode(token, jwt_secret(), algorithms=[settings.jwt_algorithm])

# ===== Yeh file kya karti hai =====
# Dependencies: routes me baar baar lagne wali cheezein.
# Jaise: database session, logged-in user kaun hai, admin hai ya nahi.

"""Shared FastAPI dependencies: DB session, current user, role checks."""

from typing import Annotated

import jwt
from fastapi import Depends, Request

from app.core.config import settings
from app.core.errors import AppError
from app.core.rate_limit import client_key, limiter
from app.core.security import decode_access_token
from app.db.connection import Database, get_db
from app.db.records import Record
from app.repositories.users import get_user

# Route me 'db: DB' likho to is request ka database connection mil jaata hai (psycopg, app/db/connection.py).
DB = Annotated[Database, Depends(get_db)]
User = Record  # a users-table row (id, email, full_name, role, ...)


# Token header (Bearer) ya cookie se nikalo.
def _token_from_request(request: Request) -> str | None:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return request.cookies.get(settings.auth_cookie_name)


# Token check karke logged-in user lao. Nahi mila to 401 error.
def get_current_user(request: Request, db: DB) -> User:
    token = _token_from_request(request)
    if not token:
        raise AppError(401, "unauthorized", "Login required")
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise AppError(401, "unauthorized", "Invalid or expired session")
    user = get_user(db, user_id)  # SELECT ... FROM users WHERE id = %(id)s
    if user is None or not user.is_active:
        raise AppError(401, "unauthorized", "Invalid or expired session")
    # Password badla (reset/change) to usse pehle bane tokens bekaar - chori hua session bhi band.
    changed = user.password_changed_at
    issued_ms = payload.get("iat_ms", int(payload.get("iat", 0)) * 1000)
    if changed is not None and int(issued_ms) < int(changed.timestamp() * 1000):
        raise AppError(401, "unauthorized", "Your password was changed. Please log in again.")
    return user


# Route me 'user: CurrentUser' likho = login zaroori.
CurrentUser = Annotated[User, Depends(get_current_user)]


# Sirf admin allowed. Candidate ho to 403 error.
def require_admin(user: CurrentUser) -> User:
    if user.role != "admin":
        raise AppError(403, "forbidden", "Administrator access required")
    return user


AdminUser = Annotated[User, Depends(require_admin)]


# AI wale routes pe per-user limit.
def ai_rate_limit(request: Request, user: CurrentUser) -> None:
    limiter.check(f"ai:user:{user.id}", settings.rate_limit_ai_per_minute)


# Login/register pe per-IP limit (password guessing rokne ke liye).
def auth_rate_limit(request: Request) -> None:
    limiter.check(client_key(request, "auth"), settings.rate_limit_auth_per_minute)

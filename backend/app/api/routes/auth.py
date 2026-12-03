# ===== Yeh file kya karti hai =====
# Auth routes: register, login, logout, profile, password change, forgot/reset password, account delete.

"""Registration, login, logout and the current user's profile."""

import logging

from fastapi import APIRouter, Depends, Response

from app.api.deps import CurrentUser, auth_rate_limit
from app.api.deps import DB
from app.core import email as mailer
from app.core.config import settings
from app.core.errors import AppError
from app.core.rate_limit import limiter
from app.core.security import (
    DUMMY_HASH,
    create_access_token,
    hash_password,
    verify_password,
)
from app.repositories import password_resets
from app.repositories.users import (
    get_user,
    get_user_by_email,
    insert_user,
    mark_email_verified,
    reset_unverified_user,
    set_password,
)
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    ResetTokenInfo,
    ResetTokenRequest,
    TokenResponse,
    UpdateProfileRequest,
    UserOut,
)
from app.schemas.common import Message

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger("prepforge.auth")


# Token ko httpOnly cookie me rakho - JavaScript use padh nahi sakta (safe).
def _set_cookie(response: Response, token: str) -> None:
    # httpOnly cookie: JavaScript can't read it (XSS protection). SameSite=Lax blocks
    # cross-site POSTs carrying the cookie (CSRF protection).
    response.set_cookie(
        settings.auth_cookie_name,
        token,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite="lax",
        max_age=settings.access_token_minutes * 60,
        path="/",
    )


def _login_response(user, response: Response) -> TokenResponse:
    token = create_access_token(user.id, user.role)
    _set_cookie(response, token)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


# Naya account banao aur seedha login karo. Hamesha 'candidate' role milta hai (admin sirf CLI se).
@router.post("/register", response_model=TokenResponse, status_code=201, dependencies=[Depends(auth_rate_limit)])
def register(body: RegisterRequest, response: Response, db: DB):
    email = body.email.lower()
    existing = get_user_by_email(db, email)
    if existing and existing.email_verified:
        raise AppError(409, "email_taken", "An account with this email already exists")
    if existing:
        # Purane email-code flow me adhoora reh gaya account: naye details se poora karo.
        user = reset_unverified_user(db, existing.id, body.full_name, hash_password(body.password))
        mark_email_verified(db, user.id)
        user.email_verified = True
    else:
        # Public registration always creates candidates. Admins are created via the CLI.
        user = insert_user(db, email, body.full_name, hash_password(body.password), "candidate", email_verified=True)
    db.commit()
    return _login_response(user, response)


# Unknown email aur wrong password dono ka same message, taaki koi registered
# emails pata na kar sake (user enumeration).
INVALID_LOGIN_MESSAGE = "Incorrect email or password"


# Email + password check karo, sahi ho to token do.
@router.post("/login", response_model=TokenResponse, dependencies=[Depends(auth_rate_limit)])
def login(body: LoginRequest, response: Response, db: DB):
    user = get_user_by_email(db, body.email)
    if user is None:
        verify_password(body.password, DUMMY_HASH)  # same timing as a real check
        raise AppError(401, "invalid_credentials", INVALID_LOGIN_MESSAGE)
    if not verify_password(body.password, user.password_hash) or not user.is_active:
        raise AppError(401, "invalid_credentials", INVALID_LOGIN_MESSAGE)
    return _login_response(user, response)


# Cookie hata do = logout.
@router.post("/logout", response_model=Message)
def logout(response: Response):
    response.delete_cookie(settings.auth_cookie_name, path="/")
    return Message(message="Logged out")


# Logged-in user ki info.
@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user


# Naam badlo.
@router.patch("/me", response_model=UserOut)
def update_me(body: UpdateProfileRequest, user: CurrentUser, db: DB):
    user.full_name = body.full_name.strip()
    db.execute("UPDATE users SET full_name = %(name)s WHERE id = %(id)s", {"name": user.full_name, "id": user.id})
    db.commit()
    return user


# Purana password check karke naya set karo. Baaki devices ke sessions band; is device ko naya cookie.
@router.post("/me/password", response_model=Message, dependencies=[Depends(auth_rate_limit)])
def change_password(body: ChangePasswordRequest, user: CurrentUser, db: DB, response: Response):
    if not verify_password(body.current_password, user.password_hash):
        raise AppError(400, "invalid_password", "Current password is incorrect")
    set_password(db, user.id, hash_password(body.new_password))
    db.commit()
    _set_cookie(response, create_access_token(user.id, user.role))
    return Message(message="Password updated")


# ---------------------------------------------------------------- forgot / reset password

FORGOT_MESSAGE = "If an account exists for that email, a reset link is on its way. Check your inbox and spam folder."
UNAVAILABLE_MESSAGE = (
    "Password reset emails are not set up on this server. Ask an administrator for a reset link."
)


def mask_email(email: str) -> str:
    local, _, domain = email.partition("@")
    return f"{local[:1]}{'*' * max(len(local) - 1, 2)}@{domain}"


# Reset link maango. Response hamesha same - koi pata nahi kar sakta ki email registered hai ya nahi.
@router.post("/forgot-password", response_model=ForgotPasswordResponse, dependencies=[Depends(auth_rate_limit)])
def forgot_password(body: ForgotPasswordRequest, db: DB):
    if not mailer.email_enabled():
        return ForgotPasswordResponse(message=UNAVAILABLE_MESSAGE, delivery="unavailable")
    email = body.email.lower()
    # Per-email limit too, so one inbox can't be flooded from many IPs.
    try:
        limiter.check(f"reset:{email}", settings.rate_limit_reset_per_hour, window_seconds=3600)
    except AppError:
        return ForgotPasswordResponse(message=FORGOT_MESSAGE, delivery="email")
    user = get_user_by_email(db, email)
    if user is not None and user.is_active:
        token = password_resets.create_token(db, user.id)
        db.commit()
        try:
            mailer.send_password_reset(user.email, user.full_name, password_resets.reset_link(token))
        except mailer.EmailUnavailable:
            # Same answer either way (no account enumeration); the failure is in the server log.
            logger.error("password_reset_email_failed", extra={"user_id": user.id})
    else:
        hash_password("timing-equaliser")  # similar response time for unknown emails
    return ForgotPasswordResponse(message=FORGOT_MESSAGE, delivery="email")


# Reset page khulte hi link check: sahi hai to masked email dikhao.
@router.post("/reset-password/check", response_model=ResetTokenInfo, dependencies=[Depends(auth_rate_limit)])
def check_reset_token(body: ResetTokenRequest, db: DB):
    row = password_resets.find_valid(db, body.token)
    if row is None:
        raise AppError(400, "invalid_reset_link", "This reset link is invalid or has expired. Request a new one.")
    return ResetTokenInfo(email=mask_email(row.email), expires_at=row.expires_at)


# Naya password set karo, link ko use-hua mark karo, saare purane sessions band, aur seedha login.
@router.post("/reset-password", response_model=TokenResponse, dependencies=[Depends(auth_rate_limit)])
def reset_password(body: ResetPasswordRequest, response: Response, db: DB):
    row = password_resets.find_valid(db, body.token)
    if row is None:
        raise AppError(400, "invalid_reset_link", "This reset link is invalid or has expired. Request a new one.")
    set_password(db, row.user_id, hash_password(body.new_password))
    password_resets.consume(db, row.user_id)
    # Reaching this link proves the user controls the inbox.
    mark_email_verified(db, row.user_id)
    db.commit()
    user = get_user(db, row.user_id)
    return _login_response(user, response)


# Account + uska saara data delete (cascade).
@router.delete("/me", response_model=Message)
def delete_account(user: CurrentUser, db: DB, response: Response):
    """Deletes the account and (via ON DELETE CASCADE) all attempts, interviews,
    resumes, camera observations and coding submissions."""
    # ON DELETE CASCADE foreign keys in the database remove the user's attempts, interviews, etc.
    db.execute("DELETE FROM users WHERE id = %(id)s", {"id": user.id})
    db.commit()
    response.delete_cookie(settings.auth_cookie_name, path="/")
    return Message(message="Account and all associated data deleted")

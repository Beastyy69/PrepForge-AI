# ===== Yeh file kya karti hai =====
# Auth routes: register, login, logout, profile, password change, account delete.

"""Registration, login, logout and the current user's profile."""

from fastapi import APIRouter, Depends, Response

from app.api.deps import CurrentUser, auth_rate_limit
from app.api.deps import DB
from app.core.config import settings
from app.core.errors import AppError
from app.core.security import (
    DUMMY_HASH,
    create_access_token,
    hash_password,
    verify_password,
)
from app.repositories.users import get_user_by_email, insert_user, mark_email_verified, reset_unverified_user
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UpdateProfileRequest,
    UserOut,
)
from app.schemas.common import Message

router = APIRouter(prefix="/auth", tags=["auth"])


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


# Purana password check karke naya set karo.
@router.post("/me/password", response_model=Message, dependencies=[Depends(auth_rate_limit)])
def change_password(body: ChangePasswordRequest, user: CurrentUser, db: DB):
    if not verify_password(body.current_password, user.password_hash):
        raise AppError(400, "invalid_password", "Current password is incorrect")
    user.password_hash = hash_password(body.new_password)
    db.execute("UPDATE users SET password_hash = %(hash)s WHERE id = %(id)s",
               {"hash": user.password_hash, "id": user.id})
    db.commit()
    return Message(message="Password updated")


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

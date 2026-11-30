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
from app.core.email import send_verification_code
from app.repositories import email_codes
from app.repositories.users import get_user_by_email, insert_user, mark_email_verified, reset_unverified_user
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResendCodeRequest,
    TokenResponse,
    UpdateProfileRequest,
    UserOut,
    VerificationRequired,
    VerifyEmailRequest,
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


def _send_new_code(db, user) -> None:
    # Code DB me likho, email bhejo, phir commit. Email fail hua to kuch save nahi hota.
    code = email_codes.create_code(db, user.id)
    send_verification_code(user.email, code)
    db.commit()


CODE_SENT_MESSAGE = "We sent a 6-digit code to your email. Enter it to finish creating your account."


# Naya account banao. Hamesha 'candidate' role milta hai (admin sirf CLI se).
# Login tabhi hota hai jab email pe aaya code /auth/verify-email pe daala jaaye.
@router.post("/register", response_model=VerificationRequired, status_code=201, dependencies=[Depends(auth_rate_limit)])
def register(body: RegisterRequest, db: DB):
    email = body.email.lower()
    existing = get_user_by_email(db, email)
    if existing and existing.email_verified:
        raise AppError(409, "email_taken", "An account with this email already exists")
    if existing:
        # Pehle register hua tha par verify nahi: naye details se overwrite + naya code.
        # Isse koi kisi aur ki email "rok" nahi sakta - jiske paas inbox hai wahi verify karega.
        user = reset_unverified_user(db, existing.id, body.full_name, hash_password(body.password))
    else:
        # Public registration always creates candidates. Admins are created via the CLI.
        user = insert_user(db, email, body.full_name, hash_password(body.password), "candidate")
    _send_new_code(db, user)
    return VerificationRequired(email=email, message=CODE_SENT_MESSAGE)


INVALID_CODE_MESSAGE = "That code is not correct or has expired. Request a new code and try again."


# Email pe aaya 6-digit code check karo. Sahi hai to email verified + login.
@router.post("/verify-email", response_model=TokenResponse, dependencies=[Depends(auth_rate_limit)])
def verify_email(body: VerifyEmailRequest, response: Response, db: DB):
    user = get_user_by_email(db, body.email)
    if user is None or user.email_verified or not user.is_active:
        raise AppError(400, "invalid_code", INVALID_CODE_MESSAGE)
    result = email_codes.check_code(db, user.id, body.code)
    if result != "ok":
        db.commit()  # galat attempt ka count save rahe
        if result == "too_many_attempts":
            raise AppError(400, "too_many_attempts", "Too many wrong codes. Request a new code.")
        raise AppError(400, "invalid_code", INVALID_CODE_MESSAGE)
    mark_email_verified(db, user.id)
    email_codes.delete_code(db, user.id)
    db.commit()
    user.email_verified = True
    return _login_response(user, response)


# Naya code bhejo. Hamesha same jawab - taaki koi pata na kar sake kaunsi email registered hai.
@router.post("/resend-code", response_model=Message, dependencies=[Depends(auth_rate_limit)])
def resend_code(body: ResendCodeRequest, db: DB):
    user = get_user_by_email(db, body.email)
    if user and not user.email_verified and user.is_active and email_codes.seconds_until_resend(db, user.id) == 0:
        _send_new_code(db, user)
    return Message(message="If this account still needs verification, a new code is on its way.")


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
    # Password sahi hone ke BAAD hi batate hain - warna yeh emails pata karne ka raasta ban jaata.
    if not user.email_verified:
        raise AppError(403, "email_not_verified", "Please verify your email first. Enter the code we sent you.")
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

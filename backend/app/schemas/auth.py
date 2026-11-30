# ===== Yeh file kya karti hai =====
# Login/register ke input aur output ka shape + validation rules.

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.common import ORMModel


# Register form: email, naam, password.
class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=8, max_length=72)

    @field_validator("full_name", mode="before")
    @classmethod
    def strip_name(cls, value):
        return value.strip() if isinstance(value, str) else value

    # Password me letters aur numbers dono hone chahiye.
    @field_validator("password")
    @classmethod
    def password_strength(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password is too long")
        if not any(c.isalpha() for c in value) or not any(c.isdigit() for c in value):
            raise ValueError("Password must contain letters and numbers")
        return value


# Login form: email + password.
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


# Register ke baad: account bana, ab email pe aaya code daalo.
class VerificationRequired(BaseModel):
    verification_required: bool = True
    email: str
    message: str


# Email + 6-digit code.
class VerifyEmailRequest(BaseModel):
    email: EmailStr
    code: str = Field(pattern=r"^\d{6}$")

    @field_validator("code", mode="before")
    @classmethod
    def strip_code(cls, value):
        return value.strip().replace(" ", "") if isinstance(value, str) else value


class ResendCodeRequest(BaseModel):
    email: EmailStr


# User ki info jo response me jaati hai (password hash kabhi nahi).
class UserOut(ORMModel):
    id: int
    email: str
    full_name: str
    role: Literal["candidate", "admin"]
    created_at: datetime


# Login/register ke baad ka response: token + user.
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UpdateProfileRequest(BaseModel):
    full_name: str = Field(min_length=1, max_length=120)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=72)
    new_password: str = Field(min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, value: str) -> str:
        return RegisterRequest.password_strength(value)

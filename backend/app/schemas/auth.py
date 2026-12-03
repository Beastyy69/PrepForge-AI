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


# Forgot password: sirf email.
class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ForgotPasswordResponse(BaseModel):
    message: str
    # "email" = agar account hai to link bhej diya | "unavailable" = is server pe email band (admin se link lo)
    delivery: Literal["email", "unavailable"]


class ResetTokenRequest(BaseModel):
    token: str = Field(min_length=10, max_length=200)


class ResetTokenInfo(BaseModel):
    email: str  # masked, e.g. a***@example.com
    expires_at: datetime


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=10, max_length=200)
    new_password: str = Field(min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, value: str) -> str:
        return RegisterRequest.password_strength(value)


class UpdateProfileRequest(BaseModel):
    full_name: str = Field(min_length=1, max_length=120)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=72)
    new_password: str = Field(min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, value: str) -> str:
        return RegisterRequest.password_strength(value)

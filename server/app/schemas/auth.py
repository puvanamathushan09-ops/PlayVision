"""Pydantic schemas for coach authentication requests and responses."""

from pydantic import BaseModel, ConfigDict, EmailStr, field_validator


class RegisterRequest(BaseModel):
    email: EmailStr
    display_name: str
    password: str

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Display name is required.")
        if len(cleaned) > 120:
            raise ValueError("Display name must be 120 characters or fewer.")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if len(value) < 8:
            raise ValueError("Password must be at least 8 characters long.")
        if len(value) > 128:
            raise ValueError("Password must be 128 characters or fewer.")
        has_letter = any(ch.isalpha() for ch in value)
        has_digit = any(ch.isdigit() for ch in value)
        if not (has_letter and has_digit):
            raise ValueError("Password must contain at least one letter and one number.")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str

    @field_validator("password")
    @classmethod
    def validate_non_empty(cls, value: str) -> str:
        if not value or len(value) > 128:
            raise ValueError("Password is required.")
        return value


class CoachResponse(BaseModel):
    """Public coach profile response — never exposes password_hash or session tokens."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    display_name: str
    created_at: str
    updated_at: str


class MessageResponse(BaseModel):
    message: str

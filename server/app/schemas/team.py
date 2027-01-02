"""Pydantic schemas for basketball team CRUD requests and responses."""

from pydantic import BaseModel, ConfigDict, field_validator


class TeamCreateRequest(BaseModel):
    name: str
    season: str | None = None
    notes: str | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Team name is required.")
        if len(cleaned) > 120:
            raise ValueError("Team name must be 120 characters or fewer.")
        return cleaned

    @field_validator("season")
    @classmethod
    def validate_season(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if len(cleaned) > 50:
            raise ValueError("Season must be 50 characters or fewer.")
        return cleaned

    @field_validator("notes")
    @classmethod
    def validate_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if len(cleaned) > 1000:
            raise ValueError("Notes must be 1000 characters or fewer.")
        return cleaned


class TeamUpdateRequest(BaseModel):
    name: str | None = None
    season: str | None = None
    notes: str | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Team name cannot be blank.")
        if len(cleaned) > 120:
            raise ValueError("Team name must be 120 characters or fewer.")
        return cleaned

    @field_validator("season")
    @classmethod
    def validate_season(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if len(cleaned) > 50:
            raise ValueError("Season must be 50 characters or fewer.")
        return cleaned

    @field_validator("notes")
    @classmethod
    def validate_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if len(cleaned) > 1000:
            raise ValueError("Notes must be 1000 characters or fewer.")
        return cleaned


class TeamResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    season: str | None
    notes: str | None
    created_at: str
    updated_at: str

"""Pydantic schemas for basketball player CRUD requests and responses."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator

BasketballPosition = Literal["PG", "SG", "SF", "PF", "C"]


class PlayerCreateRequest(BaseModel):
    full_name: str
    jersey_number: int
    position: BasketballPosition | None = None
    is_active: bool = True

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Player full name is required.")
        if len(cleaned) > 120:
            raise ValueError("Player full name must be 120 characters or fewer.")
        return cleaned

    @field_validator("jersey_number")
    @classmethod
    def validate_jersey_number(cls, value: int) -> int:
        if value < 0 or value > 99:
            raise ValueError("Jersey number must be between 0 and 99.")
        return value


class PlayerUpdateRequest(BaseModel):
    full_name: str | None = None
    jersey_number: int | None = None
    position: BasketballPosition | None = None
    is_active: bool | None = None

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Player full name cannot be blank.")
        if len(cleaned) > 120:
            raise ValueError("Player full name must be 120 characters or fewer.")
        return cleaned

    @field_validator("jersey_number")
    @classmethod
    def validate_jersey_number(cls, value: int | None) -> int | None:
        if value is None:
            return None
        if value < 0 or value > 99:
            raise ValueError("Jersey number must be between 0 and 99.")
        return value


class PlayerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    team_id: int
    full_name: str
    jersey_number: int
    position: str | None
    is_active: bool
    created_at: str
    updated_at: str

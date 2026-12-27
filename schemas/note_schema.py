"""Pydantic schemas for encrypted personal notes."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class NoteCreate(BaseModel):
    """Payload to create a new encrypted personal note."""

    title: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., max_length=1_000_000)
    category: str = Field(default="General", min_length=1, max_length=100)
    is_favorite: bool = False

    @field_validator("title", "category")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank or whitespace only.")
        return cleaned


class NoteUpdate(BaseModel):
    """Payload to partially update an existing note."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    content: str | None = Field(default=None, max_length=1_000_000)
    category: str | None = Field(default=None, min_length=1, max_length=100)
    is_favorite: bool | None = None

    @field_validator("title", "category")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank or whitespace only.")
        return cleaned


class NoteResponse(BaseModel):
    """Decrypted personal note returned to an unlocked session."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    category: str
    is_favorite: bool
    created_at: datetime
    updated_at: datetime

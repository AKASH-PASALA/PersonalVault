"""Pydantic schemas for encrypted website credentials."""

from __future__ import annotations

from datetime import datetime
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _validate_optional_url(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    parsed = urlparse(cleaned)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        raise ValueError("URL must start with http:// or https:// and include a valid host.")
    return cleaned


class PasswordCreate(BaseModel):
    """Payload to store a new encrypted website credential."""

    website_name: str = Field(..., min_length=1, max_length=255)
    website_url: str | None = Field(default=None, max_length=1024)
    username: str = Field(..., min_length=1, max_length=255)
    password: str = Field(..., min_length=1, max_length=1024)
    notes: str | None = Field(default=None, max_length=100_000)
    category: str = Field(default="General", min_length=1, max_length=100)
    is_favorite: bool = False

    @field_validator("website_name", "username", "category")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank or whitespace only.")
        return cleaned

    @field_validator("website_url")
    @classmethod
    def validate_website_url(cls, value: str | None) -> str | None:
        return _validate_optional_url(value)


class PasswordUpdate(BaseModel):
    """Payload to update an existing stored credential."""

    website_name: str | None = Field(default=None, min_length=1, max_length=255)
    website_url: str | None = Field(default=None, max_length=1024)
    username: str | None = Field(default=None, min_length=1, max_length=255)
    password: str | None = Field(default=None, min_length=1, max_length=1024)
    notes: str | None = Field(default=None, max_length=100_000)
    category: str | None = Field(default=None, min_length=1, max_length=100)
    is_favorite: bool | None = None

    @field_validator("website_name", "username", "category")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank or whitespace only.")
        return cleaned

    @field_validator("website_url")
    @classmethod
    def validate_website_url(cls, value: str | None) -> str | None:
        return _validate_optional_url(value)


class PasswordSummaryResponse(BaseModel):
    """Credential metadata returned in list views without exposing secret values."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    website_name: str
    website_url: str | None
    username: str
    has_notes: bool
    category: str
    is_favorite: bool
    created_at: datetime
    updated_at: datetime


class PasswordResponse(BaseModel):
    """Full decrypted credential returned for single-item retrieval or mutation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    website_name: str
    website_url: str | None
    username: str
    password: str
    notes: str | None
    category: str
    is_favorite: bool
    created_at: datetime
    updated_at: datetime

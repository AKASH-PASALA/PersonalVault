"""Pydantic schemas for encrypted document and photograph metadata."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DocumentResponse(BaseModel):
    """Metadata returned for a stored encrypted document (no internal disk path)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    file_type: str
    file_size: int
    category: str
    is_favorite: bool
    created_at: datetime


class DocumentUpdate(BaseModel):
    """Metadata updates allowed for a stored document."""

    category: str | None = Field(default=None, min_length=1, max_length=100)
    is_favorite: bool | None = None


class PhotoResponse(BaseModel):
    """Metadata returned for a stored encrypted photograph (no internal disk path)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    file_type: str
    file_size: int
    category: str
    is_favorite: bool
    created_at: datetime


class PhotoUpdate(BaseModel):
    """Metadata updates allowed for a stored photograph."""

    category: str | None = Field(default=None, min_length=1, max_length=100)
    is_favorite: bool | None = None

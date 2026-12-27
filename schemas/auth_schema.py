"""Pydantic schemas for authentication, session status, generator, and dashboard."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class SetupRequest(BaseModel):
    """Request payload for initial master password configuration."""

    master_password: str = Field(
        ...,
        min_length=1,
        max_length=256,
        description="Strong master password used for authentication and key derivation.",
    )
    confirm_master_password: str = Field(
        ...,
        min_length=1,
        max_length=256,
        description="Confirmation copy of the master password.",
    )


class UnlockRequest(BaseModel):
    """Request payload to unlock an initialized vault."""

    master_password: str = Field(
        ...,
        min_length=1,
        max_length=256,
        description="Vault master password.",
    )


class AuthTokenResponse(BaseModel):
    """Returned when the vault is successfully initialized or unlocked."""

    unlocked: bool = True
    session_token: str = Field(
        ...,
        description="Bearer token required in Authorization header for private endpoints.",
    )
    token_type: str = "bearer"
    expires_at: datetime
    message: str


class LockResponse(BaseModel):
    """Returned when the vault session is locked."""

    unlocked: bool = False
    message: str


class AuthStatusResponse(BaseModel):
    """Non-sensitive status of vault initialization, session, and lockout."""

    initialized: bool
    unlocked: bool
    expires_at: datetime | None = None
    seconds_remaining: int = 0
    is_locked_out: bool = False
    lockout_remaining_seconds: int = 0


class PasswordGenerateRequest(BaseModel):
    """Options for generating a cryptographically strong password."""

    length: int = Field(default=20, ge=8, le=128)
    include_uppercase: bool = True
    include_lowercase: bool = True
    include_digits: bool = True
    include_symbols: bool = True
    exclude_ambiguous: bool = False


class PasswordGenerateResponse(BaseModel):
    """Generated password and entropy metadata."""

    password: str
    length: int
    entropy_bits: float
    strength: str


class DashboardStatsResponse(BaseModel):
    """Aggregated counts and storage usage for the unlocked vault dashboard."""

    total_notes: int
    total_passwords: int
    total_links: int
    total_documents: int
    total_photos: int
    total_favorites: int
    total_storage_bytes: int
    categories: dict[str, int]

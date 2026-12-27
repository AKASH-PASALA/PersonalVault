"""REST API routes for encrypted website credentials and password generation."""

from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from database.db import get_db
from modules import passwords as password_module
from schemas.auth_schema import PasswordGenerateRequest, PasswordGenerateResponse
from schemas.password_schema import (
    PasswordCreate,
    PasswordResponse,
    PasswordSummaryResponse,
    PasswordUpdate,
)
from security.authentication import require_unlocked_key
from security.encryption import DecryptionError
from security.password_generator import generate_password

router = APIRouter(prefix="/api/passwords", tags=["Passwords"])


@router.post(
    "/generate",
    response_model=PasswordGenerateResponse,
    summary="Generate a cryptographically strong random password",
)
def generate_strong_password(
    payload: PasswordGenerateRequest = Body(default_factory=PasswordGenerateRequest),
    _key: bytes = Depends(require_unlocked_key),
) -> PasswordGenerateResponse:
    """Generate a CSPRNG password with entropy estimate (never persisted)."""
    try:
        result = generate_password(
            length=payload.length,
            include_uppercase=payload.include_uppercase,
            include_lowercase=payload.include_lowercase,
            include_digits=payload.include_digits,
            include_symbols=payload.include_symbols,
            exclude_ambiguous=payload.exclude_ambiguous,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return PasswordGenerateResponse(
        password=result.password,
        length=result.length,
        entropy_bits=result.entropy_bits,
        strength=result.strength,
    )


@router.post(
    "",
    response_model=PasswordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Store a new encrypted credential",
)
def create_password(
    payload: PasswordCreate,
    db: Session = Depends(get_db),
    key: bytes = Depends(require_unlocked_key),
) -> PasswordResponse:
    """Encrypt and store website username, password, and optional notes."""
    return password_module.create_password(db, payload, key)


@router.get(
    "",
    response_model=list[PasswordSummaryResponse],
    summary="List credential metadata (passwords masked/omitted)",
)
def list_passwords(
    search: str | None = Query(default=None, max_length=200),
    category: str | None = Query(default=None, max_length=100),
    is_favorite: bool | None = Query(default=None),
    db: Session = Depends(get_db),
    _key: bytes = Depends(require_unlocked_key),
) -> list[PasswordSummaryResponse]:
    """List saved credentials without exposing plaintext passwords in bulk."""
    return password_module.list_passwords(
        db,
        search=search,
        category=category,
        is_favorite=is_favorite,
    )


@router.get(
    "/{entry_id}",
    response_model=PasswordResponse,
    summary="Retrieve and decrypt a single credential",
)
def get_password(
    entry_id: int,
    db: Session = Depends(get_db),
    key: bytes = Depends(require_unlocked_key),
) -> PasswordResponse:
    """Decrypt and return a single website credential entry by ID."""
    try:
        return password_module.get_password(db, entry_id, key)
    except password_module.PasswordEntryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except DecryptionError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to decrypt credential data.",
        ) from exc


@router.put(
    "/{entry_id}",
    response_model=PasswordResponse,
    summary="Update a stored credential",
)
def update_password(
    entry_id: int,
    payload: PasswordUpdate,
    db: Session = Depends(get_db),
    key: bytes = Depends(require_unlocked_key),
) -> PasswordResponse:
    """Update credential metadata and/or re-encrypt updated secret fields."""
    try:
        return password_module.update_password(db, entry_id, payload, key)
    except password_module.PasswordEntryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except DecryptionError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to decrypt credential data.",
        ) from exc


@router.delete(
    "/{entry_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a stored credential",
)
def delete_password(
    entry_id: int,
    db: Session = Depends(get_db),
    _key: bytes = Depends(require_unlocked_key),
) -> Response:
    """Permanently delete a stored website credential."""
    try:
        password_module.delete_password(db, entry_id)
    except password_module.PasswordEntryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)

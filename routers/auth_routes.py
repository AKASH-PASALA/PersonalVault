"""Authentication, session management, dashboard stats, and unified search routes."""

from __future__ import annotations

from collections import Counter
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database.db import get_db
from database.models import Document, Link, Note, PasswordEntry, Photo
from modules import documents as document_module
from modules import links as link_module
from modules import notes as note_module
from modules import passwords as password_module
from modules import photos as photo_module
from schemas.auth_schema import (
    AuthStatusResponse,
    AuthTokenResponse,
    DashboardStatsResponse,
    LockResponse,
    SetupRequest,
    UnlockRequest,
)
from security.authentication import (
    InvalidMasterPasswordError,
    VaultAlreadyInitializedError,
    VaultLockoutError,
    VaultNotInitializedError,
    WeakMasterPasswordError,
    extract_bearer_token,
    get_lockout_remaining_seconds,
    get_vault_config,
    lock_vault,
    require_unlocked_key,
    setup_master_password,
    unlock_vault,
)
from security.encryption import DecryptionError
from security.key_manager import (
    InvalidSessionTokenError,
    SessionExpiredError,
    key_manager,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
vault_router = APIRouter(prefix="/api", tags=["Dashboard & Search"])


@router.post(
    "/setup",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Initialize master password for first-time vault setup",
)
def setup_vault(
    payload: SetupRequest,
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    """Configure the vault master password once and return an active session token."""
    if payload.master_password != payload.confirm_master_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Master password confirmation does not match.",
        )
    try:
        token, expires_at = setup_master_password(db, payload.master_password)
    except VaultAlreadyInitializedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except WeakMasterPasswordError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return AuthTokenResponse(
        unlocked=True,
        session_token=token,
        expires_at=expires_at,
        message="PersonalVault initialized and unlocked.",
    )


@router.post(
    "/unlock",
    response_model=AuthTokenResponse,
    summary="Unlock the vault with the master password",
)
def unlock(
    payload: UnlockRequest,
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    """Verify the master password, derive the encryption key, and open a session."""
    try:
        token, expires_at = unlock_vault(db, payload.master_password)
    except VaultNotInitializedError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except VaultLockoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
            headers={"Retry-After": str(exc.retry_after_seconds)},
        ) from exc
    except InvalidMasterPasswordError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    return AuthTokenResponse(
        unlocked=True,
        session_token=token,
        expires_at=expires_at,
        message="PersonalVault unlocked.",
    )


@router.post(
    "/lock",
    response_model=LockResponse,
    summary="Lock the vault and wipe the in-memory encryption key",
)
def lock(
    token: str | None = Depends(extract_bearer_token),
) -> LockResponse:
    """Lock the active session and zeroize the derived key in memory."""
    try:
        lock_vault(token)
    except (InvalidSessionTokenError, SessionExpiredError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    return LockResponse(unlocked=False, message="PersonalVault locked.")


@router.get(
    "/status",
    response_model=AuthStatusResponse,
    summary="Check vault initialization, session, and lockout status",
)
def auth_status(db: Session = Depends(get_db)) -> AuthStatusResponse:
    """Return non-sensitive vault authentication state."""
    config = get_vault_config(db)
    session_info = key_manager.get_session_info()
    lockout_remaining = get_lockout_remaining_seconds(config) if config is not None else 0

    return AuthStatusResponse(
        initialized=config is not None,
        unlocked=session_info.unlocked,
        expires_at=session_info.expires_at,
        seconds_remaining=session_info.seconds_remaining,
        is_locked_out=lockout_remaining > 0,
        lockout_remaining_seconds=lockout_remaining,
    )


@vault_router.get(
    "/dashboard/stats",
    response_model=DashboardStatsResponse,
    summary="Get aggregated vault statistics",
)
def get_dashboard_stats(
    db: Session = Depends(get_db),
    _key: bytes = Depends(require_unlocked_key),
) -> DashboardStatsResponse:
    """Return item counts, favorites count, storage usage, and category totals."""
    total_notes = db.scalar(select(func.count(Note.id))) or 0
    total_passwords = db.scalar(select(func.count(PasswordEntry.id))) or 0
    total_links = db.scalar(select(func.count(Link.id))) or 0
    total_documents = db.scalar(select(func.count(Document.id))) or 0
    total_photos = db.scalar(select(func.count(Photo.id))) or 0

    fav_counts = [
        db.scalar(select(func.count(model.id)).where(model.is_favorite.is_(True))) or 0
        for model in (Note, PasswordEntry, Link, Document, Photo)
    ]
    doc_bytes = db.scalar(select(func.coalesce(func.sum(Document.file_size), 0))) or 0
    photo_bytes = db.scalar(select(func.coalesce(func.sum(Photo.file_size), 0))) or 0

    category_counter: Counter[str] = Counter()
    for model in (Note, PasswordEntry, Link, Document, Photo):
        rows = db.execute(select(model.category, func.count(model.id)).group_by(model.category))
        for category_name, count in rows:
            category_counter[category_name] += int(count)

    return DashboardStatsResponse(
        total_notes=int(total_notes),
        total_passwords=int(total_passwords),
        total_links=int(total_links),
        total_documents=int(total_documents),
        total_photos=int(total_photos),
        total_favorites=int(sum(fav_counts)),
        total_storage_bytes=int(doc_bytes) + int(photo_bytes),
        categories=dict(sorted(category_counter.items())),
    )


@vault_router.get(
    "/search",
    summary="Search across notes, credentials metadata, links, documents, and photos",
)
def global_search(
    q: str = Query(..., min_length=1, max_length=200, description="Search term."),
    category: str | None = Query(default=None, max_length=100),
    is_favorite: bool | None = Query(default=None),
    db: Session = Depends(get_db),
    key: bytes = Depends(require_unlocked_key),
) -> dict[str, Any]:
    """Perform a unified search across vault collections for an unlocked session."""
    try:
        matching_notes = note_module.list_notes(
            db, key, search=q, category=category, is_favorite=is_favorite
        )
    except DecryptionError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to decrypt one or more stored notes.",
        ) from exc

    return {
        "query": q,
        "notes": matching_notes,
        "passwords": password_module.list_passwords(
            db, search=q, category=category, is_favorite=is_favorite
        ),
        "links": link_module.list_links(
            db, search=q, category=category, is_favorite=is_favorite
        ),
        "documents": document_module.list_documents(
            db, search=q, category=category, is_favorite=is_favorite
        ),
        "photos": photo_module.list_photos(
            db, search=q, category=category, is_favorite=is_favorite
        ),
    }

"""Business logic for encrypted website usernames and passwords."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from database.models import PasswordEntry
from schemas.password_schema import (
    PasswordCreate,
    PasswordResponse,
    PasswordSummaryResponse,
    PasswordUpdate,
)
from security.encryption import decrypt_text, encrypt_text

PASSWORD_SECRET_AAD: bytes = b"password:secret"
PASSWORD_NOTES_AAD: bytes = b"password:notes"


class PasswordEntryNotFoundError(Exception):
    """Raised when a requested credential entry does not exist."""


def _to_summary(entry: PasswordEntry) -> PasswordSummaryResponse:
    return PasswordSummaryResponse(
        id=entry.id,
        website_name=entry.website_name,
        website_url=entry.website_url,
        username=entry.username,
        has_notes=entry.encrypted_notes is not None,
        category=entry.category,
        is_favorite=entry.is_favorite,
        created_at=entry.created_at,
        updated_at=entry.updated_at,
    )


def _to_detail(entry: PasswordEntry, key: bytes) -> PasswordResponse:
    plaintext_password = decrypt_text(entry.encrypted_password, key, aad=PASSWORD_SECRET_AAD)
    plaintext_notes = (
        decrypt_text(entry.encrypted_notes, key, aad=PASSWORD_NOTES_AAD)
        if entry.encrypted_notes is not None
        else None
    )
    return PasswordResponse(
        id=entry.id,
        website_name=entry.website_name,
        website_url=entry.website_url,
        username=entry.username,
        password=plaintext_password,
        notes=plaintext_notes,
        category=entry.category,
        is_favorite=entry.is_favorite,
        created_at=entry.created_at,
        updated_at=entry.updated_at,
    )


def create_password(
    db: Session, payload: PasswordCreate, key: bytes
) -> PasswordResponse:
    """Encrypt and store a new website credential."""
    now = datetime.now(timezone.utc)
    encrypted_notes = (
        encrypt_text(payload.notes, key, aad=PASSWORD_NOTES_AAD)
        if payload.notes is not None and payload.notes != ""
        else None
    )
    entry = PasswordEntry(
        website_name=payload.website_name,
        website_url=payload.website_url,
        username=payload.username,
        encrypted_password=encrypt_text(payload.password, key, aad=PASSWORD_SECRET_AAD),
        encrypted_notes=encrypted_notes,
        category=payload.category,
        is_favorite=payload.is_favorite,
        created_at=now,
        updated_at=now,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return _to_detail(entry, key)


def list_passwords(
    db: Session,
    *,
    search: str | None = None,
    category: str | None = None,
    is_favorite: bool | None = None,
) -> list[PasswordSummaryResponse]:
    """List credential metadata without returning decrypted passwords in bulk."""
    stmt = select(PasswordEntry).order_by(
        PasswordEntry.website_name.asc(), PasswordEntry.id.desc()
    )
    if category is not None and category.strip():
        stmt = stmt.where(PasswordEntry.category == category.strip())
    if is_favorite is not None:
        stmt = stmt.where(PasswordEntry.is_favorite == is_favorite)
    if search is not None and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                PasswordEntry.website_name.ilike(pattern),
                PasswordEntry.website_url.ilike(pattern),
                PasswordEntry.username.ilike(pattern),
                PasswordEntry.category.ilike(pattern),
            )
        )

    rows = db.scalars(stmt).all()
    return [_to_summary(entry) for entry in rows]


def get_password(db: Session, entry_id: int, key: bytes) -> PasswordResponse:
    """Fetch and decrypt a single credential entry by ID."""
    entry = db.get(PasswordEntry, entry_id)
    if entry is None:
        raise PasswordEntryNotFoundError("Password entry not found.")
    return _to_detail(entry, key)


def update_password(
    db: Session, entry_id: int, payload: PasswordUpdate, key: bytes
) -> PasswordResponse:
    """Update a credential entry, re-encrypting modified secrets with fresh nonces."""
    entry = db.get(PasswordEntry, entry_id)
    if entry is None:
        raise PasswordEntryNotFoundError("Password entry not found.")

    updates = payload.model_dump(exclude_unset=True)
    if "website_name" in updates and updates["website_name"] is not None:
        entry.website_name = updates["website_name"]
    if "website_url" in updates:
        entry.website_url = updates["website_url"]
    if "username" in updates and updates["username"] is not None:
        entry.username = updates["username"]
    if "password" in updates and updates["password"] is not None:
        entry.encrypted_password = encrypt_text(
            updates["password"], key, aad=PASSWORD_SECRET_AAD
        )
    if "notes" in updates:
        notes_val = updates["notes"]
        entry.encrypted_notes = (
            encrypt_text(notes_val, key, aad=PASSWORD_NOTES_AAD)
            if notes_val is not None and notes_val != ""
            else None
        )
    if "category" in updates and updates["category"] is not None:
        entry.category = updates["category"]
    if "is_favorite" in updates and updates["is_favorite"] is not None:
        entry.is_favorite = updates["is_favorite"]

    entry.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(entry)
    return _to_detail(entry, key)


def delete_password(db: Session, entry_id: int) -> None:
    """Permanently delete a stored credential entry."""
    entry = db.get(PasswordEntry, entry_id)
    if entry is None:
        raise PasswordEntryNotFoundError("Password entry not found.")
    db.delete(entry)
    db.commit()

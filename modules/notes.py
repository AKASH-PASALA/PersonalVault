"""Business logic for encrypted personal notes."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import Note
from schemas.note_schema import NoteCreate, NoteResponse, NoteUpdate
from security.encryption import decrypt_text, encrypt_text

NOTE_CONTENT_AAD: bytes = b"note:content"


class NoteNotFoundError(Exception):
    """Raised when a requested note does not exist."""


def _to_response(note: Note, key: bytes) -> NoteResponse:
    plaintext_content = decrypt_text(note.encrypted_content, key, aad=NOTE_CONTENT_AAD)
    return NoteResponse(
        id=note.id,
        title=note.title,
        content=plaintext_content,
        category=note.category,
        is_favorite=note.is_favorite,
        created_at=note.created_at,
        updated_at=note.updated_at,
    )


def create_note(db: Session, payload: NoteCreate, key: bytes) -> NoteResponse:
    """Encrypt and persist a new personal note."""
    now = datetime.now(timezone.utc)
    note = Note(
        title=payload.title,
        encrypted_content=encrypt_text(payload.content, key, aad=NOTE_CONTENT_AAD),
        category=payload.category,
        is_favorite=payload.is_favorite,
        created_at=now,
        updated_at=now,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return _to_response(note, key)


def list_notes(
    db: Session,
    key: bytes,
    *,
    search: str | None = None,
    category: str | None = None,
    is_favorite: bool | None = None,
) -> list[NoteResponse]:
    """List and optionally filter/search notes for the unlocked vault."""
    stmt = select(Note).order_by(Note.updated_at.desc(), Note.id.desc())
    if category is not None and category.strip():
        stmt = stmt.where(Note.category == category.strip())
    if is_favorite is not None:
        stmt = stmt.where(Note.is_favorite == is_favorite)

    rows = db.scalars(stmt).all()
    results = [_to_response(note, key) for note in rows]

    if search is not None and search.strip():
        needle = search.strip().lower()
        results = [
            item
            for item in results
            if needle in item.title.lower()
            or needle in item.content.lower()
            or needle in item.category.lower()
        ]
    return results


def get_note(db: Session, note_id: int, key: bytes) -> NoteResponse:
    """Fetch and decrypt a single note by ID."""
    note = db.get(Note, note_id)
    if note is None:
        raise NoteNotFoundError("Note not found.")
    return _to_response(note, key)


def update_note(db: Session, note_id: int, payload: NoteUpdate, key: bytes) -> NoteResponse:
    """Update fields on an existing note, re-encrypting content with a fresh nonce."""
    note = db.get(Note, note_id)
    if note is None:
        raise NoteNotFoundError("Note not found.")

    updates = payload.model_dump(exclude_unset=True)
    if "title" in updates and updates["title"] is not None:
        note.title = updates["title"]
    if "content" in updates and updates["content"] is not None:
        note.encrypted_content = encrypt_text(updates["content"], key, aad=NOTE_CONTENT_AAD)
    if "category" in updates and updates["category"] is not None:
        note.category = updates["category"]
    if "is_favorite" in updates and updates["is_favorite"] is not None:
        note.is_favorite = updates["is_favorite"]

    note.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(note)
    return _to_response(note, key)


def delete_note(db: Session, note_id: int) -> None:
    """Permanently remove a note from the database."""
    note = db.get(Note, note_id)
    if note is None:
        raise NoteNotFoundError("Note not found.")
    db.delete(note)
    db.commit()

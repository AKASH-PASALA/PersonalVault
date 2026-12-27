"""Encrypted photograph storage business logic."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from config import settings
from database.models import Photo
from modules.documents import (
    FileStorageError,
    infer_mime_type,
    read_decrypted_file,
    read_upload_bounded,
    sanitize_display_filename,
    secure_delete_file,
    validate_extension,
    validate_magic_bytes,
    write_encrypted_file,
)
from schemas.document_schema import PhotoResponse, PhotoUpdate


class PhotoNotFoundError(FileStorageError):
    """Raised when a requested photo record or file cannot be found."""


async def upload_photo(
    db: Session,
    upload: UploadFile,
    key: bytes,
    *,
    category: str = "Photos",
    is_favorite: bool = False,
) -> PhotoResponse:
    """Validate, encrypt, persist, and catalog an uploaded photograph."""
    safe_filename = sanitize_display_filename(upload.filename)
    ext = validate_extension(safe_filename, settings.allowed_photo_extensions)
    raw_bytes = await read_upload_bounded(upload, settings.max_photo_size_bytes)
    validate_magic_bytes(ext, raw_bytes)

    cleaned_category = category.strip() or "Photos"
    mime_type = infer_mime_type(safe_filename, fallback="image/octet-stream")
    stored_filename, target_path = write_encrypted_file(
        settings.photos_dir,
        raw_bytes,
        key,
        kind="photo",
    )

    photo = Photo(
        filename=safe_filename,
        stored_filename=stored_filename,
        file_path=str(target_path.relative_to(settings.storage_dir.resolve())),
        file_type=mime_type,
        file_size=len(raw_bytes),
        category=cleaned_category,
        is_favorite=is_favorite,
        created_at=datetime.now(timezone.utc),
    )
    try:
        db.add(photo)
        db.commit()
        db.refresh(photo)
    except Exception:
        db.rollback()
        secure_delete_file(settings.photos_dir, stored_filename)
        raise

    return PhotoResponse.model_validate(photo)


def list_photos(
    db: Session,
    *,
    search: str | None = None,
    category: str | None = None,
    is_favorite: bool | None = None,
) -> list[PhotoResponse]:
    """List, search, and filter stored photograph metadata."""
    stmt = select(Photo).order_by(Photo.created_at.desc(), Photo.id.desc())
    if category is not None and category.strip():
        stmt = stmt.where(Photo.category == category.strip())
    if is_favorite is not None:
        stmt = stmt.where(Photo.is_favorite == is_favorite)
    if search is not None and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(Photo.filename.ilike(pattern))

    rows = db.scalars(stmt).all()
    return [PhotoResponse.model_validate(row) for row in rows]


def download_photo(db: Session, photo_id: int, key: bytes) -> tuple[Photo, bytes]:
    """Retrieve and decrypt a stored photograph by ID."""
    photo = db.get(Photo, photo_id)
    if photo is None:
        raise PhotoNotFoundError("Photo not found.")
    try:
        plaintext = read_decrypted_file(
            settings.photos_dir,
            photo.stored_filename,
            key,
            kind="photo",
        )
    except FileNotFoundError as exc:
        raise PhotoNotFoundError("Stored photo file could not be located.") from exc
    return photo, plaintext


def update_photo(db: Session, photo_id: int, payload: PhotoUpdate) -> PhotoResponse:
    """Update photo metadata such as category or favorite status."""
    photo = db.get(Photo, photo_id)
    if photo is None:
        raise PhotoNotFoundError("Photo not found.")
    updates = payload.model_dump(exclude_unset=True)
    if "category" in updates and updates["category"] is not None:
        cleaned = updates["category"].strip()
        if cleaned:
            photo.category = cleaned
    if "is_favorite" in updates and updates["is_favorite"] is not None:
        photo.is_favorite = updates["is_favorite"]
    db.commit()
    db.refresh(photo)
    return PhotoResponse.model_validate(photo)


def delete_photo(db: Session, photo_id: int) -> None:
    """Delete a photo record and securely remove its encrypted file."""
    photo = db.get(Photo, photo_id)
    if photo is None:
        raise PhotoNotFoundError("Photo not found.")
    stored_filename = photo.stored_filename
    db.delete(photo)
    db.commit()
    secure_delete_file(settings.photos_dir, stored_filename)

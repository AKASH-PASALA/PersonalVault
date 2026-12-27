"""Encrypted document storage and shared hardened file handling helpers."""

from __future__ import annotations

import mimetypes
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from config import settings
from database.models import Document
from schemas.document_schema import DocumentResponse, DocumentUpdate
from security.encryption import decrypt_bytes, encrypt_bytes

_CHUNK_SIZE: int = 1024 * 1024  # 1 MiB read chunk
_SAFE_STORAGE_NAME_RE = re.compile(r"^[0-9a-f]{32}\.enc$")
_FILENAME_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f\"\\/]+")

# Basic magic-byte signatures for common binary formats to block spoofed uploads.
_MAGIC_SIGNATURES: dict[str, tuple[bytes, ...]] = {
    ".pdf": (b"%PDF-",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
    ".gif": (b"GIF87a", b"GIF89a"),
    ".bmp": (b"BM",),
    ".tiff": (b"II*\x00", b"MM\x00*"),
    ".tif": (b"II*\x00", b"MM\x00*"),
}


class FileStorageError(Exception):
    """Base error for file storage validation or I/O failures."""


class InvalidFileError(FileStorageError):
    """Raised when uploaded file fails extension, name, or content validation."""


class FileTooLargeError(FileStorageError):
    """Raised when uploaded file exceeds the configured maximum size."""


class DocumentNotFoundError(FileStorageError):
    """Raised when a requested document record or file cannot be found."""


def sanitize_display_filename(raw_filename: str | None) -> str:
    """Extract a safe basename for display and Content-Disposition headers.

    Never returns a filesystem path.
    """
    if not raw_filename or "\x00" in raw_filename:
        raise InvalidFileError("Uploaded file must have a valid filename.")

    # Handle both POSIX and Windows separators regardless of host OS.
    normalized = raw_filename.replace("\\", "/").split("/")[-1].strip()
    if not normalized or normalized in {".", ".."}:
        raise InvalidFileError("Uploaded filename is invalid.")

    cleaned = _FILENAME_CONTROL_RE.sub("_", normalized).strip()
    if not cleaned or cleaned in {".", ".."}:
        raise InvalidFileError("Uploaded filename is invalid.")

    if len(cleaned) > 255:
        stem = Path(cleaned).stem[:200]
        suffix = Path(cleaned).suffix[:20]
        cleaned = f"{stem}{suffix}"
    return cleaned


def validate_extension(filename: str, allowed_extensions: frozenset[str]) -> str:
    """Validate and return lowercase file extension."""
    ext = Path(filename).suffix.lower()
    if not ext or ext not in allowed_extensions:
        allowed_list = ", ".join(sorted(allowed_extensions))
        raise InvalidFileError(f"Unsupported file extension '{ext or '(none)'}'. Allowed: {allowed_list}.")
    return ext


def validate_magic_bytes(ext: str, data: bytes) -> None:
    """Check leading magic bytes for formats with well-known binary headers."""
    if ext == ".webp":
        if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
            raise InvalidFileError("File content does not match a valid WebP image.")
        return

    signatures = _MAGIC_SIGNATURES.get(ext)
    if signatures and not any(data.startswith(sig) for sig in signatures):
        raise InvalidFileError(f"File content does not match expected format for '{ext}'.")


def _file_aad(kind: str, stored_filename: str) -> bytes:
    return f"file:{kind}:{stored_filename}".encode("utf-8")


def resolve_safe_storage_path(base_dir: Path, stored_filename: str) -> Path:
    """Resolve stored filename strictly inside base_dir, rejecting traversal."""
    if not _SAFE_STORAGE_NAME_RE.match(stored_filename):
        raise InvalidFileError("Invalid stored filename format.")

    resolved_base = base_dir.resolve()
    resolved_target = (resolved_base / stored_filename).resolve()
    if not resolved_target.is_relative_to(resolved_base):
        raise InvalidFileError("Path traversal attempt detected.")
    return resolved_target


async def read_upload_bounded(upload: UploadFile, max_size_bytes: int) -> bytes:
    """Read uploaded bytes incrementally while enforcing max_size_bytes."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await upload.read(_CHUNK_SIZE)
        if not chunk:
            break
        total += len(chunk)
        if total > max_size_bytes:
            raise FileTooLargeError(
                f"File exceeds maximum allowed size of {max_size_bytes} bytes."
            )
        chunks.append(chunk)

    if total == 0:
        raise InvalidFileError("Uploaded file is empty.")
    return b"".join(chunks)


_EXPLICIT_MIME_TYPES: dict[str, str] = {
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".csv": "text/csv",
    ".json": "application/json",
    ".rtf": "application/rtf",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xls": "application/vnd.ms-excel",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".odt": "application/vnd.oasis.opendocument.text",
    ".ods": "application/vnd.oasis.opendocument.spreadsheet",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".bmp": "image/bmp",
    ".tiff": "image/tiff",
    ".tif": "image/tiff",
}


def infer_mime_type(filename: str, fallback: str = "application/octet-stream") -> str:
    """Determine safe MIME type from validated extension."""
    ext = Path(filename).suffix.lower()
    if ext in _EXPLICIT_MIME_TYPES:
        return _EXPLICIT_MIME_TYPES[ext]
    guessed, _ = mimetypes.guess_type(filename)
    return guessed or fallback


def write_encrypted_file(
    base_dir: Path,
    plaintext: bytes,
    key: bytes,
    *,
    kind: str,
) -> tuple[str, Path]:
    """Encrypt bytes with AES-256-GCM and atomically write to a random .enc file."""
    base_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid.uuid4().hex}.enc"
    target_path = resolve_safe_storage_path(base_dir, stored_filename)
    temp_path = base_dir.resolve() / f".{uuid.uuid4().hex}.tmp"

    encrypted_payload = encrypt_bytes(
        plaintext,
        key,
        aad=_file_aad(kind, stored_filename),
    )
    try:
        with open(temp_path, "wb") as handle:
            handle.write(encrypted_payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, target_path)
    except Exception:
        if temp_path.exists():
            temp_path.unlink(missing_ok=True)
        raise
    return stored_filename, target_path


def read_decrypted_file(
    base_dir: Path,
    stored_filename: str,
    key: bytes,
    *,
    kind: str,
) -> bytes:
    """Read and decrypt an encrypted file strictly within base_dir."""
    target_path = resolve_safe_storage_path(base_dir, stored_filename)
    if not target_path.exists() or not target_path.is_file():
        raise FileNotFoundError("Encrypted file is missing from storage.")
    encrypted_payload = target_path.read_bytes()
    return decrypt_bytes(
        encrypted_payload,
        key,
        aad=_file_aad(kind, stored_filename),
    )


def secure_delete_file(base_dir: Path, stored_filename: str) -> None:
    """Overwrite an encrypted file with zero bytes (best effort) and unlink it."""
    target_path = resolve_safe_storage_path(base_dir, stored_filename)
    if not target_path.exists():
        return
    try:
        size = target_path.stat().st_size
        if size > 0:
            with open(target_path, "r+b") as handle:
                remaining = size
                zero_chunk = b"\x00" * min(remaining, 65536)
                while remaining > 0:
                    to_write = min(remaining, len(zero_chunk))
                    handle.write(zero_chunk[:to_write])
                    remaining -= to_write
                handle.flush()
    finally:
        target_path.unlink(missing_ok=True)


def build_content_disposition(filename: str, *, inline: bool = False) -> str:
    """Build a safe RFC 5987 Content-Disposition header value."""
    disposition = "inline" if inline else "attachment"
    ascii_fallback = re.sub(r"[^A-Za-z0-9._-]", "_", filename) or "download"
    return f'{disposition}; filename="{ascii_fallback}"'


async def upload_document(
    db: Session,
    upload: UploadFile,
    key: bytes,
    *,
    category: str = "Documents",
    is_favorite: bool = False,
) -> DocumentResponse:
    """Validate, encrypt, persist, and catalog an uploaded document."""
    safe_filename = sanitize_display_filename(upload.filename)
    ext = validate_extension(safe_filename, settings.allowed_document_extensions)
    raw_bytes = await read_upload_bounded(upload, settings.max_document_size_bytes)
    validate_magic_bytes(ext, raw_bytes)

    cleaned_category = category.strip() or "Documents"
    mime_type = infer_mime_type(safe_filename)
    stored_filename, target_path = write_encrypted_file(
        settings.documents_dir,
        raw_bytes,
        key,
        kind="document",
    )

    doc = Document(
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
        db.add(doc)
        db.commit()
        db.refresh(doc)
    except Exception:
        db.rollback()
        secure_delete_file(settings.documents_dir, stored_filename)
        raise

    return DocumentResponse.model_validate(doc)


def list_documents(
    db: Session,
    *,
    search: str | None = None,
    category: str | None = None,
    is_favorite: bool | None = None,
) -> list[DocumentResponse]:
    """List, search, and filter stored document metadata."""
    stmt = select(Document).order_by(Document.created_at.desc(), Document.id.desc())
    if category is not None and category.strip():
        stmt = stmt.where(Document.category == category.strip())
    if is_favorite is not None:
        stmt = stmt.where(Document.is_favorite == is_favorite)
    if search is not None and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(Document.filename.ilike(pattern))

    rows = db.scalars(stmt).all()
    return [DocumentResponse.model_validate(row) for row in rows]


def download_document(db: Session, doc_id: int, key: bytes) -> tuple[Document, bytes]:
    """Retrieve and decrypt a stored document for authorized download."""
    doc = db.get(Document, doc_id)
    if doc is None:
        raise DocumentNotFoundError("Document not found.")
    try:
        plaintext = read_decrypted_file(
            settings.documents_dir,
            doc.stored_filename,
            key,
            kind="document",
        )
    except FileNotFoundError as exc:
        raise DocumentNotFoundError("Stored document file could not be located.") from exc
    return doc, plaintext


def update_document(
    db: Session, doc_id: int, payload: DocumentUpdate
) -> DocumentResponse:
    """Update document metadata such as category or favorite status."""
    doc = db.get(Document, doc_id)
    if doc is None:
        raise DocumentNotFoundError("Document not found.")
    updates = payload.model_dump(exclude_unset=True)
    if "category" in updates and updates["category"] is not None:
        cleaned = updates["category"].strip()
        if cleaned:
            doc.category = cleaned
    if "is_favorite" in updates and updates["is_favorite"] is not None:
        doc.is_favorite = updates["is_favorite"]
    db.commit()
    db.refresh(doc)
    return DocumentResponse.model_validate(doc)


def delete_document(db: Session, doc_id: int) -> None:
    """Delete a document record and securely remove its encrypted file."""
    doc = db.get(Document, doc_id)
    if doc is None:
        raise DocumentNotFoundError("Document not found.")
    stored_filename = doc.stored_filename
    db.delete(doc)
    db.commit()
    secure_delete_file(settings.documents_dir, stored_filename)

"""REST API routes for encrypted photograph storage."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from database.db import get_db
from modules import documents as document_module
from modules import photos as photo_module
from schemas.document_schema import PhotoResponse, PhotoUpdate
from security.authentication import require_unlocked_key
from security.encryption import DecryptionError

router = APIRouter(prefix="/api/photos", tags=["Photos"])


@router.post(
    "/upload",
    response_model=PhotoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and encrypt a photograph",
)
async def upload_photo(
    file: UploadFile = File(...),
    category: str = Form(default="Photos", max_length=100),
    is_favorite: bool = Form(default=False),
    db: Session = Depends(get_db),
    key: bytes = Depends(require_unlocked_key),
) -> PhotoResponse:
    """Validate, encrypt with AES-256-GCM, and save a photograph to local storage."""
    try:
        return await photo_module.upload_photo(
            db,
            file,
            key,
            category=category,
            is_favorite=is_favorite,
        )
    except document_module.FileTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=str(exc),
        ) from exc
    except document_module.InvalidFileError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get(
    "",
    response_model=list[PhotoResponse],
    summary="List, search, and filter stored photographs",
)
def list_photos(
    search: str | None = Query(default=None, max_length=200),
    category: str | None = Query(default=None, max_length=100),
    is_favorite: bool | None = Query(default=None),
    db: Session = Depends(get_db),
    _key: bytes = Depends(require_unlocked_key),
) -> list[PhotoResponse]:
    """Return metadata for stored photographs."""
    return photo_module.list_photos(
        db,
        search=search,
        category=category,
        is_favorite=is_favorite,
    )


@router.get(
    "/{photo_id}",
    summary="Retrieve and decrypt a stored photograph",
)
def get_photo(
    photo_id: int,
    db: Session = Depends(get_db),
    key: bytes = Depends(require_unlocked_key),
) -> Response:
    """Decrypt and return the stored photograph bytes with safe caching headers."""
    try:
        photo, plaintext = photo_module.download_photo(db, photo_id, key)
    except photo_module.PhotoNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except document_module.InvalidFileError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except DecryptionError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to decrypt photo file.",
        ) from exc

    headers = {
        "Content-Disposition": document_module.build_content_disposition(
            photo.filename, inline=True
        ),
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "no-store",
    }
    return Response(content=plaintext, media_type=photo.file_type, headers=headers)


@router.put(
    "/{photo_id}",
    response_model=PhotoResponse,
    summary="Update photo category or favorite status",
)
def update_photo(
    photo_id: int,
    payload: PhotoUpdate,
    db: Session = Depends(get_db),
    _key: bytes = Depends(require_unlocked_key),
) -> PhotoResponse:
    """Update non-binary photograph metadata."""
    try:
        return photo_module.update_photo(db, photo_id, payload)
    except photo_module.PhotoNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete(
    "/{photo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a stored photograph",
)
def delete_photo(
    photo_id: int,
    db: Session = Depends(get_db),
    _key: bytes = Depends(require_unlocked_key),
) -> Response:
    """Delete a photograph record and securely wipe its encrypted file."""
    try:
        photo_module.delete_photo(db, photo_id)
    except photo_module.PhotoNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)

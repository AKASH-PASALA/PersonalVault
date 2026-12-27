"""REST API routes for encrypted personal notes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from database.db import get_db
from modules import notes as note_module
from schemas.note_schema import NoteCreate, NoteResponse, NoteUpdate
from security.authentication import require_unlocked_key
from security.encryption import DecryptionError

router = APIRouter(prefix="/api/notes", tags=["Notes"])


@router.post(
    "",
    response_model=NoteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create an encrypted note",
)
def create_note(
    payload: NoteCreate,
    db: Session = Depends(get_db),
    key: bytes = Depends(require_unlocked_key),
) -> NoteResponse:
    """Encrypt and store a new personal note."""
    return note_module.create_note(db, payload, key)


@router.get(
    "",
    response_model=list[NoteResponse],
    summary="List, search, and filter notes",
)
def list_notes(
    search: str | None = Query(default=None, max_length=200),
    category: str | None = Query(default=None, max_length=100),
    is_favorite: bool | None = Query(default=None),
    db: Session = Depends(get_db),
    key: bytes = Depends(require_unlocked_key),
) -> list[NoteResponse]:
    """Return decrypted notes matching optional search and filter criteria."""
    try:
        return note_module.list_notes(
            db,
            key,
            search=search,
            category=category,
            is_favorite=is_favorite,
        )
    except DecryptionError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to decrypt one or more stored notes.",
        ) from exc


@router.get(
    "/{note_id}",
    response_model=NoteResponse,
    summary="Get a single decrypted note",
)
def get_note(
    note_id: int,
    db: Session = Depends(get_db),
    key: bytes = Depends(require_unlocked_key),
) -> NoteResponse:
    """Retrieve and decrypt a single note by ID."""
    try:
        return note_module.get_note(db, note_id, key)
    except note_module.NoteNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except DecryptionError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to decrypt note data.",
        ) from exc


@router.put(
    "/{note_id}",
    response_model=NoteResponse,
    summary="Update an existing note",
)
def update_note(
    note_id: int,
    payload: NoteUpdate,
    db: Session = Depends(get_db),
    key: bytes = Depends(require_unlocked_key),
) -> NoteResponse:
    """Update note fields and re-encrypt modified content with a fresh nonce."""
    try:
        return note_module.update_note(db, note_id, payload, key)
    except note_module.NoteNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except DecryptionError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to decrypt note data.",
        ) from exc


@router.delete(
    "/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a note",
)
def delete_note(
    note_id: int,
    db: Session = Depends(get_db),
    _key: bytes = Depends(require_unlocked_key),
) -> Response:
    """Permanently delete a personal note."""
    try:
        note_module.delete_note(db, note_id)
    except note_module.NoteNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)

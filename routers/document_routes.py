"""REST API routes for encrypted document storage."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from database.db import get_db
from modules import documents as document_module
from schemas.document_schema import DocumentResponse, DocumentUpdate
from security.authentication import require_unlocked_key
from security.encryption import DecryptionError

router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and encrypt a document",
)
async def upload_document(
    file: UploadFile = File(...),
    category: str = Form(default="Documents", max_length=100),
    is_favorite: bool = Form(default=False),
    db: Session = Depends(get_db),
    key: bytes = Depends(require_unlocked_key),
) -> DocumentResponse:
    """Validate, encrypt with AES-256-GCM, and save a document to local storage."""
    try:
        return await document_module.upload_document(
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
    response_model=list[DocumentResponse],
    summary="List, search, and filter stored documents",
)
def list_documents(
    search: str | None = Query(default=None, max_length=200),
    category: str | None = Query(default=None, max_length=100),
    is_favorite: bool | None = Query(default=None),
    db: Session = Depends(get_db),
    _key: bytes = Depends(require_unlocked_key),
) -> list[DocumentResponse]:
    """Return metadata for stored documents."""
    return document_module.list_documents(
        db,
        search=search,
        category=category,
        is_favorite=is_favorite,
    )


@router.get(
    "/{doc_id}/download",
    summary="Decrypt and download a stored document",
)
def download_document(
    doc_id: int,
    db: Session = Depends(get_db),
    key: bytes = Depends(require_unlocked_key),
) -> Response:
    """Decrypt and return the requested document as a safe attachment download."""
    try:
        doc, plaintext = document_module.download_document(db, doc_id, key)
    except document_module.DocumentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except document_module.InvalidFileError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except DecryptionError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to decrypt document file.",
        ) from exc

    headers = {
        "Content-Disposition": document_module.build_content_disposition(
            doc.filename, inline=False
        ),
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "no-store",
    }
    return Response(content=plaintext, media_type=doc.file_type, headers=headers)


@router.put(
    "/{doc_id}",
    response_model=DocumentResponse,
    summary="Update document category or favorite status",
)
def update_document(
    doc_id: int,
    payload: DocumentUpdate,
    db: Session = Depends(get_db),
    _key: bytes = Depends(require_unlocked_key),
) -> DocumentResponse:
    """Update non-binary document metadata."""
    try:
        return document_module.update_document(db, doc_id, payload)
    except document_module.DocumentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete(
    "/{doc_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a stored document",
)
def delete_document(
    doc_id: int,
    db: Session = Depends(get_db),
    _key: bytes = Depends(require_unlocked_key),
) -> Response:
    """Delete a document record and securely wipe its encrypted file."""
    try:
        document_module.delete_document(db, doc_id)
    except document_module.DocumentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)

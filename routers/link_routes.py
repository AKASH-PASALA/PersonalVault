"""REST API routes for saved website links."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from database.db import get_db
from modules import links as link_module
from schemas.link_schema import LinkCreate, LinkResponse, LinkUpdate
from security.authentication import require_unlocked_key

router = APIRouter(prefix="/api/links", tags=["Links"])


@router.post(
    "",
    response_model=LinkResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Save a website link",
)
def create_link(
    payload: LinkCreate,
    db: Session = Depends(get_db),
    _key: bytes = Depends(require_unlocked_key),
) -> LinkResponse:
    """Create a new bookmarked website link."""
    return link_module.create_link(db, payload)


@router.get(
    "",
    response_model=list[LinkResponse],
    summary="List, search, and filter saved links",
)
def list_links(
    search: str | None = Query(default=None, max_length=200),
    category: str | None = Query(default=None, max_length=100),
    is_favorite: bool | None = Query(default=None),
    db: Session = Depends(get_db),
    _key: bytes = Depends(require_unlocked_key),
) -> list[LinkResponse]:
    """Return saved links matching optional filters."""
    return link_module.list_links(
        db,
        search=search,
        category=category,
        is_favorite=is_favorite,
    )


@router.get(
    "/{link_id}",
    response_model=LinkResponse,
    summary="Get a single saved link",
)
def get_link(
    link_id: int,
    db: Session = Depends(get_db),
    _key: bytes = Depends(require_unlocked_key),
) -> LinkResponse:
    """Retrieve a single bookmarked link by ID."""
    try:
        return link_module.get_link(db, link_id)
    except link_module.LinkNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.put(
    "/{link_id}",
    response_model=LinkResponse,
    summary="Update a saved link",
)
def update_link(
    link_id: int,
    payload: LinkUpdate,
    db: Session = Depends(get_db),
    _key: bytes = Depends(require_unlocked_key),
) -> LinkResponse:
    """Update fields on an existing saved link."""
    try:
        return link_module.update_link(db, link_id, payload)
    except link_module.LinkNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete(
    "/{link_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a saved link",
)
def delete_link(
    link_id: int,
    db: Session = Depends(get_db),
    _key: bytes = Depends(require_unlocked_key),
) -> Response:
    """Permanently delete a saved website link."""
    try:
        link_module.delete_link(db, link_id)
    except link_module.LinkNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)

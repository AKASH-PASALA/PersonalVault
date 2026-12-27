"""Business logic for bookmarked website links."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from database.models import Link
from schemas.link_schema import LinkCreate, LinkResponse, LinkUpdate


class LinkNotFoundError(Exception):
    """Raised when a requested link does not exist."""


def create_link(db: Session, payload: LinkCreate) -> LinkResponse:
    """Store a new bookmarked website link."""
    link = Link(
        title=payload.title,
        url=payload.url,
        description=payload.description,
        category=payload.category,
        is_favorite=payload.is_favorite,
        created_at=datetime.now(timezone.utc),
    )
    db.add(link)
    db.commit()
    db.refresh(link)
    return LinkResponse.model_validate(link)


def list_links(
    db: Session,
    *,
    search: str | None = None,
    category: str | None = None,
    is_favorite: bool | None = None,
) -> list[LinkResponse]:
    """List, search, and filter saved website links."""
    stmt = select(Link).order_by(Link.created_at.desc(), Link.id.desc())
    if category is not None and category.strip():
        stmt = stmt.where(Link.category == category.strip())
    if is_favorite is not None:
        stmt = stmt.where(Link.is_favorite == is_favorite)
    if search is not None and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Link.title.ilike(pattern),
                Link.url.ilike(pattern),
                Link.description.ilike(pattern),
                Link.category.ilike(pattern),
            )
        )

    rows = db.scalars(stmt).all()
    return [LinkResponse.model_validate(row) for row in rows]


def get_link(db: Session, link_id: int) -> LinkResponse:
    """Retrieve a single bookmarked link by ID."""
    link = db.get(Link, link_id)
    if link is None:
        raise LinkNotFoundError("Link not found.")
    return LinkResponse.model_validate(link)


def update_link(db: Session, link_id: int, payload: LinkUpdate) -> LinkResponse:
    """Update fields on an existing link."""
    link = db.get(Link, link_id)
    if link is None:
        raise LinkNotFoundError("Link not found.")

    updates = payload.model_dump(exclude_unset=True)
    for field_name in ("title", "url", "description", "category", "is_favorite"):
        if field_name in updates:
            value = updates[field_name]
            if field_name in ("title", "url", "category", "is_favorite") and value is None:
                continue
            setattr(link, field_name, value)

    db.commit()
    db.refresh(link)
    return LinkResponse.model_validate(link)


def delete_link(db: Session, link_id: int) -> None:
    """Permanently delete a saved link."""
    link = db.get(Link, link_id)
    if link is None:
        raise LinkNotFoundError("Link not found.")
    db.delete(link)
    db.commit()

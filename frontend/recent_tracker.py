"""In-memory tracker for recently accessed vault items (non-sensitive labels only)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


class RecentActivityTracker:
    """Tracks recently viewed/edited items for the active unlocked session.

    Cleared immediately on vault lock. Never stores passwords or note bodies.
    """

    def __init__(self, max_items: int = 8) -> None:
        self._max_items = max_items
        self._items: list[dict[str, Any]] = []

    def record(
        self,
        item_type: str,
        item_id: int,
        title: str,
        subtitle: str = "",
        category: str = "",
    ) -> None:
        key = (item_type, item_id)
        self._items = [it for it in self._items if (it["item_type"], it["item_id"]) != key]
        self._items.insert(
            0,
            {
                "item_type": item_type,
                "item_id": item_id,
                "title": title,
                "subtitle": subtitle,
                "category": category,
                "accessed_at": datetime.now(timezone.utc).strftime("%H:%M"),
            },
        )
        self._items = self._items[: self._max_items]

    def remove(self, item_type: str, item_id: int) -> None:
        key = (item_type, item_id)
        self._items = [it for it in self._items if (it["item_type"], it["item_id"]) != key]

    def list_items(self) -> list[dict[str, Any]]:
        return list(self._items)

    def clear(self) -> None:
        self._items.clear()

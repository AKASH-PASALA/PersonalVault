"""In-memory Qt Quick image providers for encrypted photos and PDF previews.

Neither provider ever writes decrypted bytes to disk. Both store raw bytes
only in bounded in-memory caches while the vault session is unlocked, and both
are wiped immediately upon lock or session expiration.
"""

from __future__ import annotations

import threading

from PySide6.QtCore import QBuffer, QIODevice, QSize
from PySide6.QtGui import QColor, QImage
from PySide6.QtPdf import QPdfDocument
from PySide6.QtQuick import QQuickImageProvider


class VaultImageProvider(QQuickImageProvider):
    """Serves decrypted vault photographs to QML Image elements from memory."""

    def __init__(self) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)
        self._lock = threading.Lock()
        self._images: dict[str, QImage] = {}

    def put_image(self, key: str, image: QImage) -> bool:
        if image.isNull():
            return False
        with self._lock:
            self._images[key] = image
        return True

    def put_bytes(self, key: str, raw_bytes: bytes) -> bool:
        image = QImage.fromData(raw_bytes)
        return self.put_image(key, image)

    def remove(self, key: str) -> None:
        with self._lock:
            self._images.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._images.clear()

    def requestImage(self, image_id: str, size: QSize, requested_size: QSize) -> QImage:
        # Strip cache-busting query string (?v=...) if present
        clean_key = image_id.split("?", 1)[0]
        with self._lock:
            image = self._images.get(clean_key)
            if image is None or image.isNull():
                fallback = QImage(1, 1, QImage.Format.Format_ARGB32)
                fallback.fill(QColor(0, 0, 0, 0))
                return fallback
            result = image.copy()

        if requested_size.isValid() and requested_size.width() > 0 and requested_size.height() > 0:
            result = result.scaled(
                requested_size,
                mode=Qt_SmoothTransformation_mode(),
            )
        return result


def Qt_SmoothTransformation_mode():
    from PySide6.QtCore import Qt

    return Qt.TransformationMode.SmoothTransformation


def render_pdf_preview_bytes(pdf_bytes: bytes, target_width: int = 960) -> QImage | None:
    """Render page 1 of an in-memory PDF into a QImage using QtPdf."""
    buffer = QBuffer()
    buffer.setData(pdf_bytes)
    if not buffer.open(QIODevice.OpenModeFlag.ReadOnly):
        return None
    try:
        doc = QPdfDocument()
        error = doc.load(buffer)
        if error not in (None, QPdfDocument.Error.None_) or doc.pageCount() < 1:
            doc.close()
            return None
        point_size = doc.pagePointSize(0)
        if point_size.width() <= 0 or point_size.height() <= 0:
            doc.close()
            return None
        aspect = point_size.height() / point_size.width()
        target_size = QSize(target_width, max(120, int(target_width * aspect)))
        rendered = doc.render(0, target_size)
        doc.close()
        return rendered if not rendered.isNull() else None
    finally:
        buffer.close()

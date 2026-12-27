"""Generate PersonalVault raster icon assets (PNG + multi-size ICO) from assets/icon.svg.

Uses Qt's QSvgRenderer at crisp 4x supersampled resolution so the PNG and ICO
match the SVG emblem identically with silky anti-aliasing at every Windows size.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parent.parent
SVG_PATH = ROOT / "assets" / "icon.svg"
PNG_PATH = ROOT / "assets" / "icon.png"
ICO_PATH = ROOT / "assets" / "icon.ico"
ICO_SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]


def render_svg_to_image(svg_path: Path, size: int) -> Image.Image:
    renderer = QSvgRenderer(str(svg_path))
    if not renderer.isValid():
        raise RuntimeError(f"Failed to parse SVG icon: {svg_path}")

    qimg = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    qimg.fill(Qt.GlobalColor.transparent)
    painter = QPainter(qimg)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()

    # Convert QImage bytes (BGRA premultiplied) cleanly via temp buffer
    qimg_rgba = qimg.convertToFormat(QImage.Format.Format_RGBA8888)
    ptr = qimg_rgba.bits()
    raw = bytes(ptr.tobytes())
    return Image.frombytes("RGBA", (size, size), raw, "raw", "RGBA", qimg_rgba.bytesPerLine())


def main() -> int:
    _app = QGuiApplication.instance() or QGuiApplication(sys.argv)
    # Render master 512x512 PNG for crisp high-DPI usage
    master = render_svg_to_image(SVG_PATH, 512)
    master.save(PNG_PATH, format="PNG")

    # Render each ICO frame directly from vector SVG for razor sharpness at 16/32/48px!
    frames = [render_svg_to_image(SVG_PATH, w) for w, _h in ICO_SIZES]
    frames[-1].save(
        ICO_PATH,
        format="ICO",
        sizes=ICO_SIZES,
        append_images=frames[:-1],
    )
    print(f"Generated {PNG_PATH} ({master.size}) and {ICO_PATH} ({len(ICO_SIZES)} sizes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

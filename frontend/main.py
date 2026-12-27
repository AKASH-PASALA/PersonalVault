"""PersonalVault desktop application entry point (PySide6 + Qt Quick / Quick 3D)."""

from __future__ import annotations

import ctypes
import logging
import os
import sys
from pathlib import Path

# Ensure project root is importable when launched via `python frontend/main.py`.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PySide6.QtCore import QUrl
from PySide6.QtGui import QFont, QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from config import get_resource_dir
from frontend.api_client import DEFAULT_API_BASE_URL, VaultApiClient
from frontend.bridge import VaultBridge
from frontend.image_provider import VaultImageProvider

logger = logging.getLogger("personalvault.qml")


def set_windows_app_user_model_id(app_id: str = "PersonalVault.Desktop.App.1") -> None:
    """Register an explicit AppUserModelID so Windows taskbar uses our custom icon."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except Exception:
        pass


def get_app_icon_path() -> Path | None:
    """Locate the bundled PersonalVault icon (.ico preferred on Windows, .png fallback)."""
    res_dir = get_resource_dir()
    candidates = [
        res_dir / "assets" / "icon.ico",
        res_dir / "assets" / "icon.png",
        PROJECT_ROOT / "assets" / "icon.ico",
        PROJECT_ROOT / "assets" / "icon.png",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def get_qml_root_dir() -> Path:
    """Locate the bundled frontend QML directory in dev or frozen mode."""
    res_qml = get_resource_dir() / "frontend" / "qml"
    if res_qml.is_dir():
        return res_qml
    return Path(__file__).resolve().parent / "qml"


def run_desktop_app(
    api_base_url: str | None = None,
    *,
    app_instance: QGuiApplication | None = None,
) -> int:
    """Run the PySide6/QML desktop interface against the given backend URL."""
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    QQuickStyle.setStyle("Basic")
    set_windows_app_user_model_id()

    app = app_instance or QGuiApplication.instance() or QGuiApplication(sys.argv)
    app.setApplicationName("PersonalVault")
    app.setOrganizationName("PersonalVault")

    icon_path = get_app_icon_path()
    if icon_path is not None:
        app.setWindowIcon(QIcon(str(icon_path)))

    # Refined clean sans typography with strong Windows/cross-platform fallbacks
    default_font = QFont("Segoe UI Variable Text")
    if not default_font.exactMatch():
        default_font = QFont("Segoe UI")
    default_font.setPointSize(10)
    app.setFont(default_font)

    resolved_url = api_base_url or os.getenv("PERSONALVAULT_API_URL", DEFAULT_API_BASE_URL)
    api_client = VaultApiClient(base_url=resolved_url)
    photo_provider = VaultImageProvider()
    pdf_provider = VaultImageProvider()
    bridge = VaultBridge(api_client, photo_provider, pdf_provider)

    qml_dir = get_qml_root_dir()
    engine = QQmlApplicationEngine()
    engine.warnings.connect(
        lambda warnings: [logger.warning("QML: %s", w.toString()) for w in warnings]
    )
    engine.addImportPath(str(qml_dir))
    engine.addImageProvider("vaultphoto", photo_provider)
    engine.addImageProvider("vaultpdf", pdf_provider)
    engine.rootContext().setContextProperty("vault", bridge)

    qml_entry = qml_dir / "Main.qml"
    engine.load(QUrl.fromLocalFile(str(qml_entry)))

    if not engine.rootObjects():
        logger.error("Failed to load root QML component: %s", qml_entry)
        api_client.close()
        return 1

    # Query backend status on launch (non-blocking)
    bridge.checkStatus()

    exit_code = app.exec()
    bridge.lockVault()
    api_client.close()
    return exit_code


def main() -> int:
    return run_desktop_app()


if __name__ == "__main__":
    raise SystemExit(main())

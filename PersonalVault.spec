# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller specification for PersonalVault standalone Windows desktop app (onedir)."""

from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

ROOT = Path(SPECPATH).resolve()

# Application QML UI and brand icon assets (never bundle storage/, .env, tests/, caches)
app_datas = [
    (str(ROOT / "frontend" / "qml"), "frontend/qml"),
    (str(ROOT / "assets" / "icon.ico"), "assets"),
    (str(ROOT / "assets" / "icon.png"), "assets"),
    (str(ROOT / "assets" / "icon.svg"), "assets"),
]

# Explicit Qt Quick / Quick 3D / Effects / Controls / Dialogs / Pdf data & plugins
import PySide6

pyside_root = Path(PySide6.__file__).resolve().parent
pyside_qml = pyside_root / "qml"
pyside_plugins = pyside_root / "plugins"

qt_qml_dirs = [
    "Qt/labs/folderlistmodel",
    "Qt/labs/platform",
    "Qt/labs/settings",
    "QtCore",
    "QtNetwork",
    "QtQml",
    "QtQuick",
    "QtQuick3D",
]
for rel in qt_qml_dirs:
    src = pyside_qml / rel
    if src.is_dir():
        app_datas.append((str(src), f"PySide6/qml/{rel}"))

qt_plugin_dirs = [
    "platforms",
    "imageformats",
    "iconengines",
    "styles",
    "tls",
    "networkinformation",
    "platforminputcontexts",
    "assetimporters",
    "generic",
]
for rel in qt_plugin_dirs:
    src = pyside_plugins / rel
    if src.is_dir():
        app_datas.append((str(src), f"PySide6/plugins/{rel}"))

# Additional package data (e.g., certifi CA bundle if referenced)
app_datas += collect_data_files("certifi")

# Native crypto & argon2 shared libraries
app_binaries = []
app_binaries += collect_dynamic_libs("argon2")
app_binaries += collect_dynamic_libs("_argon2_cffi_bindings")
app_binaries += collect_dynamic_libs("cryptography")

# Ensure all backend, frontend, FastAPI, Uvicorn, SQLAlchemy, and Qt modules are collected
hidden_imports = [
    "app",
    "config",
    "database",
    "database.db",
    "database.models",
    "schemas",
    "schemas.auth_schema",
    "schemas.note_schema",
    "schemas.password_schema",
    "schemas.link_schema",
    "schemas.document_schema",
    "security",
    "security.encryption",
    "security.key_manager",
    "security.authentication",
    "security.password_generator",
    "modules",
    "modules.notes",
    "modules.passwords",
    "modules.links",
    "modules.documents",
    "modules.photos",
    "routers",
    "routers.auth_routes",
    "routers.note_routes",
    "routers.password_routes",
    "routers.link_routes",
    "routers.document_routes",
    "routers.photo_routes",
    "frontend",
    "frontend.api_client",
    "frontend.bridge",
    "frontend.image_provider",
    "frontend.main",
    "frontend.recent_tracker",
    # FastAPI / Starlette / Pydantic / Uvicorn dynamic imports
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.loops.asyncio",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    "uvicorn.lifespan.off",
    "multipart",
    "python_multipart",
    "sqlite3",
    "sqlalchemy.dialects.sqlite",
    "sqlalchemy.sql.default_comparator",
    "argon2",
    "argon2.low_level",
    "_cffi_backend",
    "dotenv",
    "httpx",
    "httpcore",
    "h11",
    "anyio",
    "anyio._backends._asyncio",
    # PySide6 modules required by QML, Quick 3D, Effects, Dialogs, Pdf, Svg
    "PySide6.QtCore",
    "PySide6.QtGui",
    "PySide6.QtNetwork",
    "PySide6.QtQml",
    "PySide6.QtQuick",
    "PySide6.QtQuick3D",
    "PySide6.QtQuickControls2",
    "PySide6.QtQuickDialogs2",
    "PySide6.QtPdf",
    "PySide6.QtSvg",
]
hidden_imports += collect_submodules("uvicorn")
hidden_imports += collect_submodules("sqlalchemy.dialects.sqlite")

# Exclude heavy unrelated dev/scientific packages present in global Python environment
excludes = [
    "pytest",
    "_pytest",
    "tests",
    "tkinter",
    "matplotlib",
    "numpy",
    "pandas",
    "scipy",
    "sklearn",
    "scikit_learn",
    "geopandas",
    "osmnx",
    "shapely",
    "pyproj",
    "pyarrow",
    "streamlit",
    "altair",
    "pydeck",
    "ollama",
    "psycopg2",
    "PyAutoGUI",
    "Flask",
    "Werkzeug",
    "Jinja2",
    "PySide6.QtWebEngine",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineQuick",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebView",
    "PySide6.Qt3DCore",
    "PySide6.Qt3DRender",
    "PySide6.QtCharts",
    "PySide6.QtGraphs",
    "PySide6.QtDataVisualization",
    "PySide6.QtMultimedia",
    "PySide6.QtBluetooth",
    "PySide6.QtPositioning",
    "PySide6.QtLocation",
    "PySide6.QtSensors",
    "PySide6.QtTextToSpeech",
]

a = Analysis(
    [str(ROOT / "launcher.py")],
    pathex=[str(ROOT)],
    binaries=app_binaries,
    datas=app_datas,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="PersonalVault",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "assets" / "icon.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="PersonalVault",
)

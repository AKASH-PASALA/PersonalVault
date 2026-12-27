"""Application configuration for PersonalVault backend and desktop runtime.

All sensitive settings (such as master password or encryption keys) are
intentionally excluded from configuration and source code. Keys are derived
in memory at runtime using Argon2id from the user-supplied master password.
"""

from __future__ import annotations

import logging
import os
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

logger = logging.getLogger("personalvault.config")


def is_frozen() -> bool:
    """Return True when running from a PyInstaller-packaged executable."""
    return bool(getattr(sys, "frozen", False))


def get_resource_dir() -> Path:
    """Return base directory containing bundled read-only application assets/QML."""
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS).resolve()  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent


def get_user_data_root() -> Path:
    """Return persistent per-user OS application data directory outside install path."""
    if sys.platform == "win32":
        local_app_data = os.getenv("LOCALAPPDATA")
        base = Path(local_app_data) if local_app_data else (Path.home() / "AppData" / "Local")
        return (base / "PersonalVault").resolve()
    xdg = os.getenv("XDG_DATA_HOME")
    base = Path(xdg) if xdg else (Path.home() / ".local" / "share")
    return (base / "PersonalVault").resolve()


def get_default_storage_dir() -> Path:
    """Return default persistent encrypted storage directory."""
    return (get_user_data_root() / "storage").resolve()


BASE_DIR: Path = Path(__file__).resolve().parent
RESOURCE_DIR: Path = get_resource_dir()
USER_DATA_ROOT: Path = get_user_data_root()

# Load optional .env files without ever overwriting explicit environment variables.
load_dotenv(USER_DATA_ROOT / ".env", override=False)
if not is_frozen():
    load_dotenv(BASE_DIR / ".env", override=False)


def _parse_int(env_key: str, default: int, minimum: int = 1) -> int:
    raw = os.getenv(env_key)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"Environment variable {env_key} must be an integer.") from exc
    if value < minimum:
        raise ValueError(f"Environment variable {env_key} must be >= {minimum}.")
    return value


def _parse_origins(env_key: str) -> list[str]:
    raw = os.getenv(env_key, "")
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


def migrate_legacy_storage(target_dir: Path, legacy_dir: Path) -> bool:
    """Copy existing encrypted vault data from legacy_dir to target_dir safely.

    Strictly non-destructive:
    - Never deletes, moves, or modifies files in legacy_dir.
    - Never overwrites an existing database or encrypted file in target_dir.
    - Copies database (plus WAL/SHM if present) and documents/photos .enc files.
    """
    target_resolved = target_dir.resolve()
    legacy_resolved = legacy_dir.resolve()
    if target_resolved == legacy_resolved or not legacy_resolved.is_dir():
        return False

    legacy_db = legacy_resolved / "personal_vault.db"
    target_db = target_resolved / "personal_vault.db"
    if not legacy_db.is_file() or target_db.exists():
        return False

    target_resolved.mkdir(parents=True, exist_ok=True)
    for db_name in ("personal_vault.db", "personal_vault.db-wal", "personal_vault.db-shm"):
        src = legacy_resolved / db_name
        dst = target_resolved / db_name
        if src.is_file() and not dst.exists():
            shutil.copy2(src, dst)

    for sub in ("documents", "photos"):
        src_sub = legacy_resolved / sub
        dst_sub = target_resolved / sub
        dst_sub.mkdir(parents=True, exist_ok=True)
        if src_sub.is_dir():
            for entry in src_sub.iterdir():
                if entry.is_file() and entry.suffix.lower() == ".enc":
                    dst_file = dst_sub / entry.name
                    if not dst_file.exists():
                        shutil.copy2(entry, dst_file)

    logger.info("Safely copied legacy encrypted vault data into %s", target_resolved)
    return True


def ensure_persistent_storage_ready(target_dir: Path) -> bool:
    """Create persistent storage folders and migrate legacy source/portable storage once."""
    target_dir.mkdir(parents=True, exist_ok=True)
    (target_dir / "documents").mkdir(parents=True, exist_ok=True)
    (target_dir / "photos").mkdir(parents=True, exist_ok=True)

    # Skip legacy migration when caller explicitly configured a custom STORAGE_DIR/DATABASE_URL.
    if os.getenv("STORAGE_DIR") or os.getenv("DATABASE_URL"):
        return False

    candidates: list[Path] = []
    if not is_frozen():
        candidates.append(BASE_DIR / "storage")
    else:
        candidates.append(Path(sys.executable).resolve().parent / "storage")

    for candidate in candidates:
        if migrate_legacy_storage(target_dir, candidate):
            return True
    return False


@dataclass(slots=True)
class Settings:
    """Centralized runtime settings loaded from environment variables."""

    app_name: str = field(default_factory=lambda: os.getenv("APP_NAME", "PersonalVault"))
    app_version: str = field(default_factory=lambda: os.getenv("APP_VERSION", "1.0.0"))
    host: str = field(default_factory=lambda: os.getenv("HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: _parse_int("PORT", 8000, minimum=1))

    storage_dir: Path = field(
        default_factory=lambda: Path(
            os.getenv("STORAGE_DIR", str(get_default_storage_dir()))
        ).resolve()
    )
    database_url: str = field(default="")

    # Security and session settings
    session_timeout_seconds: int = field(
        default_factory=lambda: _parse_int("SESSION_TIMEOUT_SECONDS", 900, minimum=10)
    )
    max_failed_attempts: int = field(
        default_factory=lambda: _parse_int("MAX_FAILED_ATTEMPTS", 5, minimum=1)
    )
    lockout_base_seconds: int = field(
        default_factory=lambda: _parse_int("LOCKOUT_BASE_SECONDS", 30, minimum=1)
    )
    lockout_max_seconds: int = field(
        default_factory=lambda: _parse_int("LOCKOUT_MAX_SECONDS", 900, minimum=1)
    )
    min_master_password_length: int = field(
        default_factory=lambda: _parse_int("MIN_MASTER_PASSWORD_LENGTH", 12, minimum=8)
    )

    # Argon2id parameters (OWASP-aligned interactive defaults)
    argon2_time_cost: int = field(
        default_factory=lambda: _parse_int("ARGON2_TIME_COST", 3, minimum=1)
    )
    argon2_memory_cost_kib: int = field(
        default_factory=lambda: _parse_int("ARGON2_MEMORY_COST_KIB", 65536, minimum=8192)
    )
    argon2_parallelism: int = field(
        default_factory=lambda: _parse_int("ARGON2_PARALLELISM", 4, minimum=1)
    )
    argon2_hash_len: int = 32  # 256-bit AES-256 key
    argon2_salt_len: int = 32  # 256-bit random salt

    # File upload limits
    max_document_size_bytes: int = field(
        default_factory=lambda: _parse_int(
            "MAX_DOCUMENT_SIZE_BYTES", 50 * 1024 * 1024, minimum=1024
        )
    )
    max_photo_size_bytes: int = field(
        default_factory=lambda: _parse_int(
            "MAX_PHOTO_SIZE_BYTES", 20 * 1024 * 1024, minimum=1024
        )
    )

    allowed_document_extensions: frozenset[str] = frozenset(
        {
            ".pdf",
            ".txt",
            ".md",
            ".csv",
            ".json",
            ".rtf",
            ".doc",
            ".docx",
            ".xls",
            ".xlsx",
            ".odt",
            ".ods",
            ".pptx",
        }
    )
    allowed_photo_extensions: frozenset[str] = frozenset(
        {
            ".jpg",
            ".jpeg",
            ".png",
            ".webp",
            ".gif",
            ".bmp",
            ".tiff",
            ".tif",
        }
    )

    # Optional explicit CORS origins for a future local desktop frontend
    cors_origins: list[str] = field(default_factory=lambda: _parse_origins("CORS_ORIGINS"))

    def __post_init__(self) -> None:
        self.storage_dir = Path(self.storage_dir).resolve()
        if not self.database_url:
            env_db_url = os.getenv("DATABASE_URL")
            if env_db_url:
                self.database_url = env_db_url
            else:
                db_path = (self.storage_dir / "personal_vault.db").resolve()
                self.database_url = f"sqlite:///{db_path.as_posix()}"

    @property
    def documents_dir(self) -> Path:
        return self.storage_dir / "documents"

    @property
    def photos_dir(self) -> Path:
        return self.storage_dir / "photos"

    def ensure_directories(self) -> None:
        """Create local storage directories if they do not yet exist."""
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.documents_dir.mkdir(parents=True, exist_ok=True)
        self.photos_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()

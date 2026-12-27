"""Master password authentication, brute-force protection, and FastAPI guards."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from argon2.low_level import Type
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from config import settings
from database.models import VaultConfig
from security.encryption import (
    DecryptionError,
    decrypt_text,
    encrypt_text,
    zeroize_bytearray,
)
from security.key_manager import (
    InvalidSessionTokenError,
    SessionExpiredError,
    VaultLockedError,
    derive_key_argon2id,
    generate_salt,
    key_manager,
)

KEY_VERIFIER_SENTINEL: str = "personalvault-key-check-v1"
KEY_VERIFIER_AAD: bytes = b"vault:verifier"

bearer_scheme = HTTPBearer(auto_error=False)


class AuthError(Exception):
    """Base authentication error."""


class VaultAlreadyInitializedError(AuthError):
    """Raised when setup is attempted on an already initialized vault."""


class VaultNotInitializedError(AuthError):
    """Raised when unlock is attempted before master password setup."""


class WeakMasterPasswordError(AuthError):
    """Raised when a master password fails minimum security policy."""


class InvalidMasterPasswordError(AuthError):
    """Raised when the supplied master password is incorrect."""


class VaultLockoutError(AuthError):
    """Raised while brute-force cooldown lockout is active."""

    def __init__(self, message: str, retry_after_seconds: int) -> None:
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds


def _as_utc(dt: datetime | None) -> datetime | None:
    """Normalize naive datetimes returned by SQLite into timezone-aware UTC."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _build_password_hasher(
    time_cost: int | None = None,
    memory_cost_kib: int | None = None,
    parallelism: int | None = None,
) -> PasswordHasher:
    return PasswordHasher(
        time_cost=time_cost if time_cost is not None else settings.argon2_time_cost,
        memory_cost=(
            memory_cost_kib if memory_cost_kib is not None else settings.argon2_memory_cost_kib
        ),
        parallelism=parallelism if parallelism is not None else settings.argon2_parallelism,
        hash_len=32,
        salt_len=16,
        type=Type.ID,
    )


def validate_master_password_strength(password: str) -> None:
    """Enforce baseline master password policy without leaking password content."""
    if not password or not password.strip():
        raise WeakMasterPasswordError("Master password cannot be blank.")
    if len(password) < settings.min_master_password_length:
        raise WeakMasterPasswordError(
            f"Master password must be at least {settings.min_master_password_length} characters long."
        )
    if len(set(password)) < 4:
        raise WeakMasterPasswordError(
            "Master password must contain greater character variety."
        )


def hash_master_password(password: str) -> str:
    """Create a salted Argon2id hash of the master password for verification."""
    hasher = _build_password_hasher()
    return hasher.hash(password)


def verify_master_password(password: str, stored_hash: str) -> bool:
    """Verify a master password against its stored Argon2id hash."""
    hasher = _build_password_hasher()
    try:
        return hasher.verify(stored_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def get_vault_config(db: Session) -> VaultConfig | None:
    """Fetch the singleton VaultConfig record if the vault has been initialized."""
    return db.get(VaultConfig, 1)


def is_vault_initialized(db: Session) -> bool:
    """Return True if a master password has been configured."""
    return get_vault_config(db) is not None


def get_lockout_remaining_seconds(config: VaultConfig) -> int:
    """Return remaining brute-force lockout seconds, or 0 if not locked out."""
    locked_until = _as_utc(config.locked_until)
    if locked_until is None:
        return 0
    now = datetime.now(timezone.utc)
    if locked_until <= now:
        return 0
    return max(1, int((locked_until - now).total_seconds()) + 1)


def _record_failed_attempt(db: Session, config: VaultConfig) -> int:
    """Increment failed unlock attempts and apply exponential lockout backoff."""
    config.failed_attempts += 1
    retry_after = 0
    if config.failed_attempts >= settings.max_failed_attempts:
        exponent = config.failed_attempts - settings.max_failed_attempts
        duration = min(
            settings.lockout_base_seconds * (2**exponent),
            settings.lockout_max_seconds,
        )
        config.locked_until = datetime.now(timezone.utc) + timedelta(seconds=duration)
        retry_after = duration
    config.updated_at = datetime.now(timezone.utc)
    db.commit()
    return retry_after


def setup_master_password(db: Session, master_password: str) -> tuple[str, datetime]:
    """Initialize a brand new vault with a master password and start a session."""
    if is_vault_initialized(db):
        raise VaultAlreadyInitializedError("PersonalVault is already initialized.")

    validate_master_password_strength(master_password)

    password_hash = hash_master_password(master_password)
    kdf_salt = generate_salt(settings.argon2_salt_len)
    time_cost = settings.argon2_time_cost
    memory_cost_kib = settings.argon2_memory_cost_kib
    parallelism = settings.argon2_parallelism

    derived_key = derive_key_argon2id(
        master_password,
        kdf_salt,
        time_cost=time_cost,
        memory_cost_kib=memory_cost_kib,
        parallelism=parallelism,
    )
    try:
        key_verifier = encrypt_text(
            KEY_VERIFIER_SENTINEL,
            bytes(derived_key),
            aad=KEY_VERIFIER_AAD,
        )
        now = datetime.now(timezone.utc)
        config = VaultConfig(
            id=1,
            master_password_hash=password_hash,
            kdf_salt=kdf_salt,
            kdf_time_cost=time_cost,
            kdf_memory_cost_kib=memory_cost_kib,
            kdf_parallelism=parallelism,
            key_verifier=key_verifier,
            failed_attempts=0,
            locked_until=None,
            created_at=now,
            updated_at=now,
        )
        db.add(config)
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise VaultAlreadyInitializedError(
                "PersonalVault is already initialized."
            ) from exc
        return key_manager.unlock(derived_key)
    finally:
        zeroize_bytearray(derived_key)


def unlock_vault(db: Session, master_password: str) -> tuple[str, datetime]:
    """Verify master password, enforce lockout backoff, derive key, and unlock."""
    config = get_vault_config(db)
    if config is None:
        raise VaultNotInitializedError("Vault is not set up yet. Call setup first.")

    retry_after = get_lockout_remaining_seconds(config)
    if retry_after > 0:
        raise VaultLockoutError(
            f"Too many failed attempts. Try again in {retry_after} seconds.",
            retry_after_seconds=retry_after,
        )

    if not verify_master_password(master_password, config.master_password_hash):
        lockout_seconds = _record_failed_attempt(db, config)
        if lockout_seconds > 0:
            raise VaultLockoutError(
                f"Too many failed attempts. Try again in {lockout_seconds} seconds.",
                retry_after_seconds=lockout_seconds,
            )
        raise InvalidMasterPasswordError("Incorrect master password.")

    derived_key = derive_key_argon2id(
        master_password,
        config.kdf_salt,
        time_cost=config.kdf_time_cost,
        memory_cost_kib=config.kdf_memory_cost_kib,
        parallelism=config.kdf_parallelism,
    )
    try:
        try:
            sentinel = decrypt_text(
                config.key_verifier,
                bytes(derived_key),
                aad=KEY_VERIFIER_AAD,
            )
        except DecryptionError as exc:
            _record_failed_attempt(db, config)
            raise InvalidMasterPasswordError("Incorrect master password.") from exc

        if sentinel != KEY_VERIFIER_SENTINEL:
            _record_failed_attempt(db, config)
            raise InvalidMasterPasswordError("Incorrect master password.")

        config.failed_attempts = 0
        config.locked_until = None
        config.updated_at = datetime.now(timezone.utc)
        db.commit()
        return key_manager.unlock(derived_key)
    finally:
        zeroize_bytearray(derived_key)


def lock_vault(session_token: str | None) -> None:
    """Lock the active vault session and zeroize the in-memory key.

    If already locked, behaves idempotently. If unlocked, requires the valid
    active session token to prevent unauthenticated forced-lock requests.
    """
    if not key_manager.is_unlocked():
        return
    key_manager.verify_session_token(session_token)
    key_manager.lock()


def extract_bearer_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str | None:
    """Extract bearer token from Authorization header if provided."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        return None
    return credentials.credentials


def require_unlocked_key(
    token: str | None = Depends(extract_bearer_token),
) -> bytes:
    """FastAPI dependency enforcing an unlocked session with a valid bearer token."""
    try:
        return key_manager.validate_and_get_key(token)
    except VaultLockedError as exc:
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail=str(exc),
        ) from exc
    except SessionExpiredError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except InvalidSessionTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

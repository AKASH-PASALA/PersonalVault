"""Argon2id key derivation and in-memory session key management.

Encryption keys are never written to disk, database tables, logs, or source
code. The derived AES-256 key lives only in memory while the vault session is
unlocked and is overwritten with zeros upon locking or session expiration.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from argon2.low_level import Type, hash_secret_raw

from config import settings
from security.encryption import KEY_SIZE_BYTES, zeroize_bytearray


class VaultLockedError(Exception):
    """Raised when an operation requires an unlocked vault session."""


class SessionExpiredError(Exception):
    """Raised when the active vault session has exceeded its timeout."""


class InvalidSessionTokenError(Exception):
    """Raised when a presented session token does not match the active session."""


def generate_salt(length: int | None = None) -> bytes:
    """Generate a cryptographically secure random salt."""
    salt_len = length if length is not None else settings.argon2_salt_len
    return secrets.token_bytes(salt_len)


def derive_key_argon2id(
    master_password: str,
    salt: bytes,
    *,
    time_cost: int | None = None,
    memory_cost_kib: int | None = None,
    parallelism: int | None = None,
    key_len: int = KEY_SIZE_BYTES,
) -> bytearray:
    """Derive a 256-bit key from a master password and salt using Argon2id."""
    if not master_password:
        raise ValueError("Master password cannot be empty.")
    if len(salt) < 16:
        raise ValueError("Salt must be at least 16 bytes.")

    raw_key = hash_secret_raw(
        secret=master_password.encode("utf-8"),
        salt=salt,
        time_cost=time_cost if time_cost is not None else settings.argon2_time_cost,
        memory_cost=(
            memory_cost_kib if memory_cost_kib is not None else settings.argon2_memory_cost_kib
        ),
        parallelism=parallelism if parallelism is not None else settings.argon2_parallelism,
        hash_len=key_len,
        type=Type.ID,
    )
    return bytearray(raw_key)


def _hash_token(token: str) -> bytes:
    return hashlib.sha256(token.encode("utf-8")).digest()


@dataclass(frozen=True, slots=True)
class SessionInfo:
    """Non-sensitive metadata describing the active session state."""

    unlocked: bool
    expires_at: datetime | None
    seconds_remaining: int


class KeyManager:
    """Thread-safe manager for the active vault key and session token."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._active_key: bytearray | None = None
        self._session_token_digest: bytes | None = None
        self._last_activity_mono: float | None = None
        self._expires_at_utc: datetime | None = None

    def _timeout_seconds(self) -> int:
        return settings.session_timeout_seconds

    def _clear_locked(self) -> None:
        """Zeroize active key material and clear session metadata (caller holds lock)."""
        if self._active_key is not None:
            zeroize_bytearray(self._active_key)
            self._active_key = None
        self._session_token_digest = None
        self._last_activity_mono = None
        self._expires_at_utc = None

    def _is_expired_locked(self) -> bool:
        if self._active_key is None or self._last_activity_mono is None:
            return False
        elapsed = time.monotonic() - self._last_activity_mono
        return elapsed >= self._timeout_seconds()

    def _refresh_activity_locked(self) -> None:
        timeout = self._timeout_seconds()
        self._last_activity_mono = time.monotonic()
        self._expires_at_utc = datetime.now(timezone.utc) + timedelta(seconds=timeout)

    def unlock(self, derived_key: bytearray) -> tuple[str, datetime]:
        """Store a derived AES-256 key in memory and start a new session.

        Returns the plaintext bearer token (returned once to the caller) and its
        UTC expiration timestamp. Only the SHA-256 digest of the token is kept.
        """
        if len(derived_key) != KEY_SIZE_BYTES:
            raise ValueError(f"Derived key must be exactly {KEY_SIZE_BYTES} bytes.")

        with self._lock:
            self._clear_locked()
            self._active_key = bytearray(derived_key)
            token = secrets.token_urlsafe(32)
            self._session_token_digest = _hash_token(token)
            self._refresh_activity_locked()
            assert self._expires_at_utc is not None
            return token, self._expires_at_utc

    def lock(self) -> None:
        """Immediately zeroize the active key and terminate the current session."""
        with self._lock:
            self._clear_locked()

    def is_unlocked(self) -> bool:
        """Return True if a non-expired session is currently active."""
        with self._lock:
            if self._active_key is None:
                return False
            if self._is_expired_locked():
                self._clear_locked()
                return False
            return True

    def get_session_info(self) -> SessionInfo:
        """Return safe session status metadata without exposing secrets."""
        with self._lock:
            if self._active_key is None or self._last_activity_mono is None:
                return SessionInfo(unlocked=False, expires_at=None, seconds_remaining=0)
            if self._is_expired_locked():
                self._clear_locked()
                return SessionInfo(unlocked=False, expires_at=None, seconds_remaining=0)

            remaining = max(
                0,
                int(self._timeout_seconds() - (time.monotonic() - self._last_activity_mono)),
            )
            return SessionInfo(
                unlocked=True,
                expires_at=self._expires_at_utc,
                seconds_remaining=remaining,
            )

    def validate_and_get_key(self, session_token: str | None) -> bytes:
        """Verify session state and bearer token, refresh idle timeout, return key copy."""
        with self._lock:
            if self._active_key is None or self._session_token_digest is None:
                raise VaultLockedError("Vault is locked. Unlock the vault to continue.")
            if self._is_expired_locked():
                self._clear_locked()
                raise SessionExpiredError("Session has expired. Please unlock the vault again.")
            if not session_token:
                raise InvalidSessionTokenError("Missing session token.")
            candidate_digest = _hash_token(session_token)
            if not hmac.compare_digest(candidate_digest, self._session_token_digest):
                raise InvalidSessionTokenError("Invalid session token.")

            self._refresh_activity_locked()
            return bytes(self._active_key)

    def verify_session_token(self, session_token: str | None) -> None:
        """Validate bearer token without returning raw key bytes."""
        self.validate_and_get_key(session_token)


key_manager = KeyManager()

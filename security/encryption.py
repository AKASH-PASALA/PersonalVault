"""AES-256-GCM authenticated encryption primitives for PersonalVault.

Every encryption operation generates a fresh cryptographically secure 96-bit
random nonce. Optional Associated Authenticated Data (AAD) binds ciphertexts
to their logical field or file context to prevent ciphertext transplantation.
"""

from __future__ import annotations

import base64
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY_SIZE_BYTES: int = 32  # AES-256
NONCE_SIZE_BYTES: int = 12  # Recommended 96-bit nonce for GCM
TEXT_ENVELOPE_VERSION: str = "v1"
FILE_MAGIC_HEADER: bytes = b"PVLT1"
FILE_FORMAT_VERSION: bytes = b"\x01"
_FILE_PREFIX_LEN: int = len(FILE_MAGIC_HEADER) + len(FILE_FORMAT_VERSION) + NONCE_SIZE_BYTES


class EncryptionError(Exception):
    """Raised when encryption fails due to invalid inputs."""


class DecryptionError(Exception):
    """Raised when decryption fails (wrong key, tampered data, or invalid format)."""


def _validate_key(key: bytes) -> None:
    if not isinstance(key, (bytes, bytearray)) or len(key) != KEY_SIZE_BYTES:
        raise EncryptionError(f"Encryption key must be exactly {KEY_SIZE_BYTES} bytes.")


def zeroize_bytearray(buffer: bytearray) -> None:
    """Overwrite a mutable bytearray in place with zero bytes (best effort)."""
    for idx in range(len(buffer)):
        buffer[idx] = 0


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    try:
        return base64.urlsafe_b64decode(encoded.encode("ascii"))
    except (ValueError, UnicodeEncodeError) as exc:
        raise DecryptionError("Invalid base64 encoding in encrypted payload.") from exc


def encrypt_bytes(plaintext: bytes, key: bytes, aad: bytes | None = None) -> bytes:
    """Encrypt raw bytes using AES-256-GCM and return versioned binary payload.

    Binary format:
        MAGIC (5 bytes: b"PVLT1") | VERSION (1 byte: 0x01) |
        NONCE (12 bytes) | CIPHERTEXT + GCM TAG (N + 16 bytes)
    """
    _validate_key(key)
    nonce = os.urandom(NONCE_SIZE_BYTES)
    cipher = AESGCM(bytes(key))
    ciphertext = cipher.encrypt(nonce, plaintext, aad)
    return FILE_MAGIC_HEADER + FILE_FORMAT_VERSION + nonce + ciphertext


def decrypt_bytes(payload: bytes, key: bytes, aad: bytes | None = None) -> bytes:
    """Decrypt a binary AES-256-GCM payload produced by encrypt_bytes."""
    _validate_key(key)
    if len(payload) < _FILE_PREFIX_LEN + 16:
        raise DecryptionError("Encrypted file payload is truncated or invalid.")

    magic_end = len(FILE_MAGIC_HEADER)
    version_end = magic_end + len(FILE_FORMAT_VERSION)
    if payload[:magic_end] != FILE_MAGIC_HEADER:
        raise DecryptionError("Unrecognized encrypted payload header.")
    if payload[magic_end:version_end] != FILE_FORMAT_VERSION:
        raise DecryptionError("Unsupported encrypted payload version.")

    nonce = payload[version_end:_FILE_PREFIX_LEN]
    ciphertext = payload[_FILE_PREFIX_LEN:]
    cipher = AESGCM(bytes(key))
    try:
        return cipher.decrypt(nonce, ciphertext, aad)
    except InvalidTag as exc:
        raise DecryptionError("Decryption failed: invalid key or corrupted data.") from exc


def encrypt_text(plaintext: str, key: bytes, aad: bytes | None = None) -> str:
    """Encrypt UTF-8 text using AES-256-GCM and return a versioned string envelope.

    Envelope format:
        v1:<base64url(nonce)>:<base64url(ciphertext_and_tag)>
    """
    _validate_key(key)
    if not isinstance(plaintext, str):
        raise EncryptionError("Plaintext value must be a string.")

    nonce = os.urandom(NONCE_SIZE_BYTES)
    cipher = AESGCM(bytes(key))
    ciphertext = cipher.encrypt(nonce, plaintext.encode("utf-8"), aad)
    return f"{TEXT_ENVELOPE_VERSION}:{_b64url_encode(nonce)}:{_b64url_encode(ciphertext)}"


def decrypt_text(envelope: str, key: bytes, aad: bytes | None = None) -> str:
    """Decrypt a string envelope produced by encrypt_text."""
    _validate_key(key)
    if not isinstance(envelope, str):
        raise DecryptionError("Encrypted envelope must be a string.")

    parts = envelope.split(":")
    if len(parts) != 3 or parts[0] != TEXT_ENVELOPE_VERSION:
        raise DecryptionError("Unsupported or malformed encrypted text envelope.")

    nonce = _b64url_decode(parts[1])
    if len(nonce) != NONCE_SIZE_BYTES:
        raise DecryptionError("Invalid nonce length in encrypted text envelope.")

    ciphertext = _b64url_decode(parts[2])
    cipher = AESGCM(bytes(key))
    try:
        plaintext_bytes = cipher.decrypt(nonce, ciphertext, aad)
    except InvalidTag as exc:
        raise DecryptionError("Decryption failed: invalid key or corrupted data.") from exc

    try:
        return plaintext_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise DecryptionError("Decrypted data is not valid UTF-8 text.") from exc

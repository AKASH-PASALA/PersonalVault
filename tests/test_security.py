"""Unit tests for encryption, key derivation, zeroization, and password generator."""

from __future__ import annotations

import os

import pytest

from security.authentication import (
    WeakMasterPasswordError,
    validate_master_password_strength,
)
from security.encryption import (
    DecryptionError,
    EncryptionError,
    decrypt_bytes,
    decrypt_text,
    encrypt_bytes,
    encrypt_text,
    zeroize_bytearray,
)
from security.key_manager import derive_key_argon2id, generate_salt
from security.password_generator import AMBIGUOUS_CHARS, generate_password


def test_text_encrypt_decrypt_roundtrip() -> None:
    key = os.urandom(32)
    secret = "Synthetic note content with unicode: café-🔐"
    aad = b"note:content"

    encrypted = encrypt_text(secret, key, aad=aad)
    assert encrypted.startswith("v1:")
    assert secret not in encrypted

    decrypted = decrypt_text(encrypted, key, aad=aad)
    assert decrypted == secret


def test_text_encryption_uses_unique_nonce_every_time() -> None:
    key = os.urandom(32)
    first = encrypt_text("identical-plaintext", key)
    second = encrypt_text("identical-plaintext", key)
    assert first != second
    assert first.split(":")[1] != second.split(":")[1]


def test_wrong_key_decryption_fails_text_and_bytes() -> None:
    key_a = os.urandom(32)
    key_b = os.urandom(32)

    enc_text = encrypt_text("confidential-data", key_a, aad=b"ctx")
    with pytest.raises(DecryptionError):
        decrypt_text(enc_text, key_b, aad=b"ctx")

    enc_bytes = encrypt_bytes(b"binary-secret-payload", key_a, aad=b"file:document:abc.enc")
    with pytest.raises(DecryptionError):
        decrypt_bytes(enc_bytes, key_b, aad=b"file:document:abc.enc")


def test_tampered_ciphertext_or_aad_mismatch_fails() -> None:
    key = os.urandom(32)
    enc_text = encrypt_text("tamper-check", key, aad=b"note:content")

    with pytest.raises(DecryptionError):
        decrypt_text(enc_text, key, aad=b"password:secret")

    enc_bytes = bytearray(encrypt_bytes(b"integrity-check", key, aad=b"file:test"))
    enc_bytes[-1] ^= 0xFF  # Flip one bit inside GCM auth tag
    with pytest.raises(DecryptionError):
        decrypt_bytes(bytes(enc_bytes), key, aad=b"file:test")


def test_invalid_key_length_rejected() -> None:
    with pytest.raises(EncryptionError):
        encrypt_text("hello", b"short-key")
    with pytest.raises(EncryptionError):
        encrypt_bytes(b"hello", b"short-key")


def test_argon2id_derivation_deterministic_per_salt() -> None:
    salt_a = generate_salt(32)
    salt_b = generate_salt(32)
    assert salt_a != salt_b

    k1 = derive_key_argon2id(
        "SyntheticPass!123", salt_a, time_cost=1, memory_cost_kib=8192, parallelism=1
    )
    k2 = derive_key_argon2id(
        "SyntheticPass!123", salt_a, time_cost=1, memory_cost_kib=8192, parallelism=1
    )
    k3 = derive_key_argon2id(
        "SyntheticPass!123", salt_b, time_cost=1, memory_cost_kib=8192, parallelism=1
    )
    k4 = derive_key_argon2id(
        "DifferentPass!123", salt_a, time_cost=1, memory_cost_kib=8192, parallelism=1
    )

    assert len(k1) == 32
    assert k1 == k2
    assert k1 != k3
    assert k1 != k4

    zeroize_bytearray(k1)
    assert all(byte == 0 for byte in k1)


def test_password_generator_options_and_ambiguity() -> None:
    result = generate_password(
        length=28,
        include_uppercase=True,
        include_lowercase=True,
        include_digits=True,
        include_symbols=True,
        exclude_ambiguous=True,
    )
    assert len(result.password) == 28
    assert result.entropy_bits > 80
    assert result.strength == "very_strong"
    assert not any(ch in AMBIGUOUS_CHARS for ch in result.password)
    assert any(ch.isupper() for ch in result.password)
    assert any(ch.islower() for ch in result.password)
    assert any(ch.isdigit() for ch in result.password)
    assert any(not ch.isalnum() for ch in result.password)


def test_weak_master_password_rejected() -> None:
    with pytest.raises(WeakMasterPasswordError):
        validate_master_password_strength("short")
    with pytest.raises(WeakMasterPasswordError):
        validate_master_password_strength("aaaaaaaaaaaaaaa")

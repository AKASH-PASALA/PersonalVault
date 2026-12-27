"""Tests for encrypted document and photo upload, retrieval, validation, and deletion."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from config import settings
from security.encryption import DecryptionError, decrypt_bytes

SAMPLE_PDF_BYTES = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n"
SAMPLE_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0"
    b"\x00\x00\x03\x01\x01\x00\x18\xdd\x8d\xb0\x00\x00\x00\x00IEND\xaeB`\x82"
)


def test_document_upload_encrypted_on_disk_download_and_delete(
    client: TestClient,
    auth_headers: dict[str, str],
    isolated_vault: Path,
) -> None:
    upload = client.post(
        "/api/documents/upload",
        headers=auth_headers,
        files={"file": ("../../tax-2026.pdf", SAMPLE_PDF_BYTES, "application/pdf")},
        data={"category": "Finance", "is_favorite": "true"},
    )
    assert upload.status_code == 201, upload.text
    meta = upload.json()
    doc_id = meta["id"]

    # Path traversal sanitized; internal storage details not exposed
    assert meta["filename"] == "tax-2026.pdf"
    assert meta["category"] == "Finance"
    assert meta["is_favorite"] is True
    assert "stored_filename" not in meta
    assert "file_path" not in meta

    # File on disk must be encrypted with random .enc filename
    doc_files = list((isolated_vault / "documents").glob("*"))
    assert len(doc_files) == 1
    stored_file = doc_files[0]
    assert stored_file.suffix == ".enc"
    assert "tax-2026" not in stored_file.name

    raw_disk = stored_file.read_bytes()
    assert raw_disk.startswith(b"PVLT1")
    assert b"%PDF-1.4" not in raw_disk

    # Decrypting with wrong key must fail
    with pytest.raises(DecryptionError):
        decrypt_bytes(
            raw_disk,
            os.urandom(32),
            aad=f"file:document:{stored_file.name}".encode("utf-8"),
        )

    # Authorized download returns exact original bytes with safe headers
    downloaded = client.get(f"/api/documents/{doc_id}/download", headers=auth_headers)
    assert downloaded.status_code == 200
    assert downloaded.content == SAMPLE_PDF_BYTES
    assert downloaded.headers["x-content-type-options"] == "nosniff"
    assert "attachment" in downloaded.headers["content-disposition"]

    # Update metadata
    updated = client.put(
        f"/api/documents/{doc_id}",
        headers=auth_headers,
        json={"category": "Archive", "is_favorite": False},
    )
    assert updated.status_code == 200
    assert updated.json()["category"] == "Archive"

    # Delete removes DB entry and encrypted file on disk
    deleted = client.delete(f"/api/documents/{doc_id}", headers=auth_headers)
    assert deleted.status_code == 204
    assert list((isolated_vault / "documents").glob("*.enc")) == []


def test_document_upload_rejects_bad_extension_spoofed_content_empty_and_oversized(
    client: TestClient,
    auth_headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bad_ext = client.post(
        "/api/documents/upload",
        headers=auth_headers,
        files={"file": ("malware.exe", b"MZ-fake", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    spoofed = client.post(
        "/api/documents/upload",
        headers=auth_headers,
        files={"file": ("fake.pdf", b"not actually a pdf file", "application/pdf")},
    )
    assert spoofed.status_code == 400

    empty = client.post(
        "/api/documents/upload",
        headers=auth_headers,
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    assert empty.status_code == 400

    monkeypatch.setattr(settings, "max_document_size_bytes", 10)
    too_big = client.post(
        "/api/documents/upload",
        headers=auth_headers,
        files={"file": ("big.txt", b"0123456789ABCDEF", "text/plain")},
    )
    assert too_big.status_code == 413


def test_photo_upload_encrypted_retrieve_and_delete(
    client: TestClient,
    auth_headers: dict[str, str],
    isolated_vault: Path,
) -> None:
    upload = client.post(
        "/api/photos/upload",
        headers=auth_headers,
        files={"file": ("sample-pic.png", SAMPLE_PNG_BYTES, "image/png")},
        data={"category": "Family", "is_favorite": "true"},
    )
    assert upload.status_code == 201, upload.text
    photo_id = upload.json()["id"]

    photo_files = list((isolated_vault / "photos").glob("*.enc"))
    assert len(photo_files) == 1
    assert not photo_files[0].read_bytes().startswith(b"\x89PNG")

    retrieved = client.get(f"/api/photos/{photo_id}", headers=auth_headers)
    assert retrieved.status_code == 200
    assert retrieved.content == SAMPLE_PNG_BYTES
    assert retrieved.headers["content-type"] == "image/png"
    assert "inline" in retrieved.headers["content-disposition"]

    bad_photo = client.post(
        "/api/photos/upload",
        headers=auth_headers,
        files={"file": ("fake.png", b"not a real png", "image/png")},
    )
    assert bad_photo.status_code == 400

    deleted = client.delete(f"/api/photos/{photo_id}", headers=auth_headers)
    assert deleted.status_code == 204
    assert list((isolated_vault / "photos").glob("*.enc")) == []

"""Tests for Notes, Passwords, Links CRUD, filtering, search, and dashboard stats."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient


def test_notes_crud_filters_and_encryption_at_rest(
    client: TestClient,
    auth_headers: dict[str, str],
    isolated_vault: Path,
) -> None:
    plaintext_secret = "Synthetic recovery token: DEMO-9988-7766"
    create = client.post(
        "/api/notes",
        headers=auth_headers,
        json={
            "title": "Demo Recovery Codes",
            "content": plaintext_secret,
            "category": "Personal",
            "is_favorite": True,
        },
    )
    assert create.status_code == 201
    note = create.json()
    note_id = note["id"]
    assert note["content"] == plaintext_secret

    # Verify DB stores ciphertext only, never plaintext content
    conn = sqlite3.connect(isolated_vault / "test_vault.db")
    try:
        stored = conn.execute(
            "SELECT encrypted_content FROM notes WHERE id = ?", (note_id,)
        ).fetchone()[0]
    finally:
        conn.close()
    assert stored.startswith("v1:")
    assert plaintext_secret not in stored

    # Search inside encrypted content
    search_resp = client.get(
        "/api/notes", headers=auth_headers, params={"search": "DEMO-9988"}
    )
    assert search_resp.status_code == 200
    assert len(search_resp.json()) == 1

    # Category + favorite filtering
    filtered = client.get(
        "/api/notes",
        headers=auth_headers,
        params={"category": "Personal", "is_favorite": "true"},
    )
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1

    # Update note
    updated = client.put(
        f"/api/notes/{note_id}",
        headers=auth_headers,
        json={"title": "Updated Demo Note", "content": "New synthetic content", "is_favorite": False},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Updated Demo Note"
    assert updated.json()["content"] == "New synthetic content"
    assert updated.json()["is_favorite"] is False

    # Get single
    fetched = client.get(f"/api/notes/{note_id}", headers=auth_headers)
    assert fetched.status_code == 200
    assert fetched.json()["content"] == "New synthetic content"

    # Delete
    deleted = client.delete(f"/api/notes/{note_id}", headers=auth_headers)
    assert deleted.status_code == 204
    assert client.get(f"/api/notes/{note_id}", headers=auth_headers).status_code == 404


def test_passwords_crud_masking_and_encryption_at_rest(
    client: TestClient,
    auth_headers: dict[str, str],
    isolated_vault: Path,
) -> None:
    secret_pw = "FakeExample!Pass#4242"
    secret_note = "Synthetic 2FA backup note"

    # Generate password endpoint
    gen = client.post(
        "/api/passwords/generate",
        headers=auth_headers,
        json={"length": 24, "include_symbols": True},
    )
    assert gen.status_code == 200
    assert len(gen.json()["password"]) == 24

    created = client.post(
        "/api/passwords",
        headers=auth_headers,
        json={
            "website_name": "Example Portal",
            "website_url": "https://portal.example.invalid",
            "username": "demo_user@example.invalid",
            "password": secret_pw,
            "notes": secret_note,
            "category": "Work",
            "is_favorite": True,
        },
    )
    assert created.status_code == 201
    entry_id = created.json()["id"]
    assert created.json()["password"] == secret_pw

    # List endpoint omits plaintext password
    listing = client.get("/api/passwords", headers=auth_headers)
    assert listing.status_code == 200
    item = listing.json()[0]
    assert "password" not in item
    assert item["has_notes"] is True

    # Verify DB stores encrypted password and encrypted notes
    conn = sqlite3.connect(isolated_vault / "test_vault.db")
    try:
        row = conn.execute(
            "SELECT encrypted_password, encrypted_notes FROM passwords WHERE id = ?",
            (entry_id,),
        ).fetchone()
    finally:
        conn.close()
    assert secret_pw not in row[0]
    assert secret_note not in row[1]

    # Single retrieval returns decrypted values
    detail = client.get(f"/api/passwords/{entry_id}", headers=auth_headers)
    assert detail.status_code == 200
    assert detail.json()["password"] == secret_pw
    assert detail.json()["notes"] == secret_note

    # Reject unsafe URL scheme
    bad_url = client.post(
        "/api/passwords",
        headers=auth_headers,
        json={
            "website_name": "Bad Scheme",
            "website_url": "javascript:alert(1)",
            "username": "user",
            "password": "SyntheticPassword!1",
        },
    )
    assert bad_url.status_code == 422

    # Update & delete
    updated = client.put(
        f"/api/passwords/{entry_id}",
        headers=auth_headers,
        json={"password": "UpdatedFake!Pass#9999"},
    )
    assert updated.status_code == 200
    assert updated.json()["password"] == "UpdatedFake!Pass#9999"

    assert client.delete(f"/api/passwords/{entry_id}", headers=auth_headers).status_code == 204
    assert client.get(f"/api/passwords/{entry_id}", headers=auth_headers).status_code == 404


def test_links_crud_and_dashboard_stats_and_global_search(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    # Unsafe URL scheme rejected
    bad = client.post(
        "/api/links",
        headers=auth_headers,
        json={"title": "Bad Link", "url": "javascript:void(0)"},
    )
    assert bad.status_code == 422

    created = client.post(
        "/api/links",
        headers=auth_headers,
        json={
            "title": "Python Docs",
            "url": "https://docs.python.org/3/",
            "description": "Official documentation reference",
            "category": "Reference",
            "is_favorite": True,
        },
    )
    assert created.status_code == 201
    link_id = created.json()["id"]

    # Add a note to check aggregated stats & global search
    client.post(
        "/api/notes",
        headers=auth_headers,
        json={"title": "Python Tips", "content": "Use pathlib", "category": "Reference"},
    )

    stats = client.get("/api/dashboard/stats", headers=auth_headers)
    assert stats.status_code == 200
    data = stats.json()
    assert data["total_links"] == 1
    assert data["total_notes"] == 1
    assert data["total_favorites"] == 1
    assert data["categories"]["Reference"] == 2

    search = client.get("/api/search", headers=auth_headers, params={"q": "Python"})
    assert search.status_code == 200
    assert len(search.json()["links"]) == 1
    assert len(search.json()["notes"]) == 1

    updated = client.put(
        f"/api/links/{link_id}",
        headers=auth_headers,
        json={"title": "Python 3 Docs", "is_favorite": False},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Python 3 Docs"
    assert updated.json()["is_favorite"] is False

    assert client.delete(f"/api/links/{link_id}", headers=auth_headers).status_code == 204
    assert client.get(f"/api/links/{link_id}", headers=auth_headers).status_code == 404

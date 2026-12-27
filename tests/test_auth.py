"""Tests for authentication, locking, session expiration, and brute-force protection."""

from __future__ import annotations

import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from config import settings
from tests.conftest import TEST_MASTER_PASSWORD


def test_health_and_swagger_docs_accessible(client: TestClient) -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    docs = client.get("/docs")
    assert docs.status_code == 200


def test_status_before_and_after_setup(client: TestClient, isolated_vault: Path) -> None:
    status_before = client.get("/api/auth/status")
    assert status_before.status_code == 200
    assert status_before.json()["initialized"] is False
    assert status_before.json()["unlocked"] is False

    # Mismatched confirmation rejected
    mismatch = client.post(
        "/api/auth/setup",
        json={
            "master_password": TEST_MASTER_PASSWORD,
            "confirm_master_password": "Different-Password!99",
        },
    )
    assert mismatch.status_code == 400

    # Weak master password rejected
    weak = client.post(
        "/api/auth/setup",
        json={"master_password": "short", "confirm_master_password": "short"},
    )
    assert weak.status_code == 400

    # Successful setup
    setup = client.post(
        "/api/auth/setup",
        json={
            "master_password": TEST_MASTER_PASSWORD,
            "confirm_master_password": TEST_MASTER_PASSWORD,
        },
    )
    assert setup.status_code == 201
    token = setup.json()["session_token"]
    assert token

    # Double setup rejected
    second = client.post(
        "/api/auth/setup",
        json={
            "master_password": TEST_MASTER_PASSWORD,
            "confirm_master_password": TEST_MASTER_PASSWORD,
        },
    )
    assert second.status_code == 409

    # Master password must never appear in raw SQLite database bytes
    db_bytes = (isolated_vault / "test_vault.db").read_bytes()
    assert TEST_MASTER_PASSWORD.encode("utf-8") not in db_bytes

    status_after = client.get("/api/auth/status")
    assert status_after.status_code == 200
    assert status_after.json()["initialized"] is True
    assert status_after.json()["unlocked"] is True


def test_protected_endpoints_require_unlocked_session(client: TestClient) -> None:
    protected_gets = [
        "/api/notes",
        "/api/passwords",
        "/api/links",
        "/api/documents",
        "/api/photos",
        "/api/dashboard/stats",
        "/api/search?q=test",
    ]
    for path in protected_gets:
        resp = client.get(path)
        assert resp.status_code == 423, f"Expected 423 for locked {path}, got {resp.status_code}"


def test_lock_and_invalid_token_rejected(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    # Bad token while unlocked -> 401
    bad = client.get("/api/notes", headers={"Authorization": "Bearer bogus-token"})
    assert bad.status_code == 401

    # Unauthenticated lock attempt while unlocked -> 401
    bad_lock = client.post("/api/auth/lock", headers={"Authorization": "Bearer wrong"})
    assert bad_lock.status_code == 401

    # Authorized lock succeeds
    ok_lock = client.post("/api/auth/lock", headers=auth_headers)
    assert ok_lock.status_code == 200
    assert ok_lock.json()["unlocked"] is False

    # Old token no longer grants access
    after_lock = client.get("/api/notes", headers=auth_headers)
    assert after_lock.status_code == 423


def test_unlock_correct_incorrect_and_brute_force_lockout(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    client.post("/api/auth/lock", headers=auth_headers)

    # First two wrong attempts return 401 (max_failed_attempts=3 in fixture)
    r1 = client.post("/api/auth/unlock", json={"master_password": "WrongPassword!1"})
    assert r1.status_code == 401
    r2 = client.post("/api/auth/unlock", json={"master_password": "WrongPassword!2"})
    assert r2.status_code == 401

    # Third wrong attempt triggers brute-force lockout (429)
    r3 = client.post("/api/auth/unlock", json={"master_password": "WrongPassword!3"})
    assert r3.status_code == 429
    assert "Retry-After" in r3.headers

    # Even the correct password is blocked while lockout is active
    blocked = client.post("/api/auth/unlock", json={"master_password": TEST_MASTER_PASSWORD})
    assert blocked.status_code == 429

    status_resp = client.get("/api/auth/status")
    assert status_resp.json()["is_locked_out"] is True
    assert status_resp.json()["lockout_remaining_seconds"] > 0


def test_unlock_with_correct_password_succeeds(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    client.post("/api/auth/lock", headers=auth_headers)
    unlocked = client.post("/api/auth/unlock", json={"master_password": TEST_MASTER_PASSWORD})
    assert unlocked.status_code == 200
    new_token = unlocked.json()["session_token"]
    assert client.get("/api/notes", headers={"Authorization": f"Bearer {new_token}"}).status_code == 200


def test_session_auto_expires_and_locks_vault(
    client: TestClient,
    auth_headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "session_timeout_seconds", 0.2)
    time.sleep(0.3)

    expired = client.get("/api/notes", headers=auth_headers)
    assert expired.status_code == 401

    status_resp = client.get("/api/auth/status")
    assert status_resp.json()["unlocked"] is False

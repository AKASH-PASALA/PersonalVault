"""Shared pytest fixtures for isolated PersonalVault backend tests.

Uses synthetic placeholder passwords and isolated temporary SQLite/storage paths.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import create_app
from config import settings
from database import db as db_module
from security.key_manager import key_manager

TEST_MASTER_PASSWORD = "Synthetic-Vault-Pass!2026"


@pytest.fixture()
def isolated_vault(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Configure an isolated temporary vault storage directory and database."""
    storage_dir = tmp_path / "storage"
    db_path = storage_dir / "test_vault.db"
    db_url = f"sqlite:///{db_path.as_posix()}"

    monkeypatch.setattr(settings, "storage_dir", storage_dir.resolve())
    monkeypatch.setattr(settings, "database_url", db_url)
    # Use lower Argon2id cost in tests for speed while still executing real Argon2id.
    monkeypatch.setattr(settings, "argon2_time_cost", 1)
    monkeypatch.setattr(settings, "argon2_memory_cost_kib", 8192)
    monkeypatch.setattr(settings, "argon2_parallelism", 1)
    monkeypatch.setattr(settings, "max_failed_attempts", 3)
    monkeypatch.setattr(settings, "lockout_base_seconds", 30)
    monkeypatch.setattr(settings, "lockout_max_seconds", 120)
    monkeypatch.setattr(settings, "session_timeout_seconds", 60)
    monkeypatch.setattr(settings, "max_document_size_bytes", 1024 * 1024)
    monkeypatch.setattr(settings, "max_photo_size_bytes", 1024 * 1024)

    key_manager.lock()
    db_module.reconfigure_database(db_url)
    db_module.init_db()

    yield storage_dir

    key_manager.lock()
    db_module.engine.dispose()


@pytest.fixture()
def client(isolated_vault: Path) -> Iterator[TestClient]:
    """Yield a FastAPI TestClient wired to the isolated temporary vault."""
    test_app = create_app()
    with TestClient(test_app) as test_client:
        yield test_client


@pytest.fixture()
def auth_headers(client: TestClient) -> dict[str, str]:
    """Initialize and unlock the test vault, returning Authorization headers."""
    response = client.post(
        "/api/auth/setup",
        json={
            "master_password": TEST_MASTER_PASSWORD,
            "confirm_master_password": TEST_MASTER_PASSWORD,
        },
    )
    assert response.status_code == 201, response.text
    token = response.json()["session_token"]
    return {"Authorization": f"Bearer {token}"}

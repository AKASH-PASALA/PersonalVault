"""Tests for launcher lifecycle, duplicate-instance guard, and safe storage migration."""

from __future__ import annotations

import socket
from pathlib import Path

import httpx
import pytest

from config import migrate_legacy_storage, settings
from database import db as db_module
from launcher import BackendServerController, SingleInstanceLock
from security.key_manager import key_manager


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def test_single_instance_lock_prevents_duplicates(tmp_path: Path) -> None:
    lock_file = tmp_path / "pv.lock"
    first = SingleInstanceLock(lock_file)
    second = SingleInstanceLock(lock_file)
    assert first.acquire() is True
    try:
        assert second.acquire() is False
    finally:
        first.release()
    assert second.acquire() is True
    second.release()


def test_backend_controller_start_ready_and_graceful_stop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    storage_dir = tmp_path / "storage"
    db_url = f"sqlite:///{(storage_dir / 'test_launcher.db').as_posix()}"
    monkeypatch.setattr(settings, "storage_dir", storage_dir.resolve())
    monkeypatch.setattr(settings, "database_url", db_url)
    key_manager.lock()
    db_module.reconfigure_database(db_url)

    port = _find_free_port()
    controller = BackendServerController(host="127.0.0.1", port=port)
    controller.start(ready_timeout=10.0)
    try:
        resp = httpx.get(f"http://127.0.0.1:{port}/api/health", timeout=2.0)
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

        # Trying to bind a second controller on the same port must fail clearly.
        conflict = BackendServerController(host="127.0.0.1", port=port)
        with pytest.raises(RuntimeError, match="already"):
            conflict.start(ready_timeout=2.0)
    finally:
        controller.stop(timeout=5.0)
        db_module.engine.dispose()

    # After graceful shutdown, the port must stop serving.
    with pytest.raises((httpx.ConnectError, httpx.ConnectTimeout)):
        httpx.get(f"http://127.0.0.1:{port}/api/health", timeout=0.5)


def test_backend_controller_rejects_non_loopback_host() -> None:
    with pytest.raises(ValueError, match="127.0.0.1"):
        BackendServerController(host="0.0.0.0", port=8000)


def test_legacy_storage_migration_is_non_destructive(tmp_path: Path) -> None:
    legacy = tmp_path / "legacy_storage"
    target = tmp_path / "appdata_storage"
    (legacy / "documents").mkdir(parents=True)
    (legacy / "photos").mkdir(parents=True)
    (legacy / "personal_vault.db").write_bytes(b"SQLITE_PLACEHOLDER")
    (legacy / "documents" / "abc123.enc").write_bytes(b"ENC_DOC")
    (legacy / "photos" / "def456.enc").write_bytes(b"ENC_PHOTO")

    assert migrate_legacy_storage(target, legacy) is True
    assert (target / "personal_vault.db").read_bytes() == b"SQLITE_PLACEHOLDER"
    assert (target / "documents" / "abc123.enc").read_bytes() == b"ENC_DOC"
    assert (target / "photos" / "def456.enc").read_bytes() == b"ENC_PHOTO"
    # Original legacy files must remain untouched.
    assert (legacy / "personal_vault.db").exists()
    assert (legacy / "documents" / "abc123.enc").exists()

    # Subsequent migration must NOT overwrite existing target database.
    (target / "personal_vault.db").write_bytes(b"UPDATED_VAULT")
    assert migrate_legacy_storage(target, legacy) is False
    assert (target / "personal_vault.db").read_bytes() == b"UPDATED_VAULT"

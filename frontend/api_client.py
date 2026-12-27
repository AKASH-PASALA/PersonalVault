"""HTTPX REST client communicating with the existing PersonalVault FastAPI backend.

Preserves all backend authentication semantics (bearer session token, 423 Locked,
401 Unauthorized, 429 Too Many Requests with Retry-After) without modifying the
backend or persisting sensitive credentials.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import httpx

DEFAULT_API_BASE_URL: str = os.getenv("PERSONALVAULT_API_URL", "http://127.0.0.1:8000")


class ApiError(Exception):
    """Structured error raised when a backend request fails."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 0,
        retry_after: int = 0,
        is_locked: bool = False,
        is_unauthorized: bool = False,
        is_connection_error: bool = False,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.retry_after = retry_after
        self.is_locked = is_locked
        self.is_unauthorized = is_unauthorized
        self.is_connection_error = is_connection_error


class VaultApiClient:
    """Thread-safe synchronous HTTPX client for PersonalVault REST APIs."""

    def __init__(self, base_url: str = DEFAULT_API_BASE_URL, timeout: float = 20.0) -> None:
        self.base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._session_token: str | None = None
        self._client = httpx.Client(base_url=self.base_url, timeout=timeout)

    @property
    def has_token(self) -> bool:
        return bool(self._session_token)

    def set_token(self, token: str | None) -> None:
        self._session_token = token

    def clear_token(self) -> None:
        self._session_token = None

    def close(self) -> None:
        self._client.close()

    def _headers(self, include_auth: bool = True) -> dict[str, str]:
        headers: dict[str, str] = {"Accept": "application/json"}
        if include_auth and self._session_token:
            headers["Authorization"] = f"Bearer {self._session_token}"
        return headers

    def _extract_error_message(self, response: httpx.Response) -> str:
        try:
            body = response.json()
            detail = body.get("detail")
            if isinstance(detail, str) and detail.strip():
                return detail
            if isinstance(detail, list) and detail:
                first = detail[0]
                if isinstance(first, dict) and "msg" in first:
                    loc = ".".join(str(part) for part in first.get("loc", []) if part != "body")
                    return f"{loc}: {first['msg']}" if loc else str(first["msg"])
        except ValueError:
            pass
        return f"Request failed with status {response.status_code}."

    def _request(
        self,
        method: str,
        path: str,
        *,
        include_auth: bool = True,
        json_body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
        expect_bytes: bool = False,
    ) -> Any:
        filtered_params = (
            {k: v for k, v in params.items() if v is not None and v != ""}
            if params
            else None
        )
        try:
            response = self._client.request(
                method,
                path,
                headers=self._headers(include_auth=include_auth),
                json=json_body,
                params=filtered_params,
                files=files,
                data=data,
            )
        except httpx.ConnectError as exc:
            raise ApiError(
                f"Cannot reach PersonalVault backend at {self.base_url}. Ensure the server is running.",
                is_connection_error=True,
            ) from exc
        except httpx.TimeoutException as exc:
            raise ApiError(
                "Request to PersonalVault backend timed out.",
                is_connection_error=True,
            ) from exc
        except httpx.HTTPError as exc:
            raise ApiError(
                "Network communication error while contacting the backend.",
                is_connection_error=True,
            ) from exc

        if response.status_code >= 400:
            retry_after = 0
            raw_retry = response.headers.get("Retry-After")
            if raw_retry and raw_retry.isdigit():
                retry_after = int(raw_retry)
            is_locked = response.status_code == 423
            is_unauthorized = response.status_code == 401
            if is_locked or (is_unauthorized and include_auth and path != "/api/auth/unlock"):
                self._session_token = None
            raise ApiError(
                self._extract_error_message(response),
                status_code=response.status_code,
                retry_after=retry_after,
                is_locked=is_locked,
                is_unauthorized=is_unauthorized,
            )

        if response.status_code == 204:
            return None
        if expect_bytes:
            return response.content, response.headers
        return response.json()

    # ── Health & Authentication ───────────────────────────────────────────────

    def health_check(self) -> dict[str, Any]:
        return self._request("GET", "/api/health", include_auth=False)

    def get_auth_status(self) -> dict[str, Any]:
        return self._request("GET", "/api/auth/status", include_auth=False)

    def setup_vault(self, master_password: str, confirm_password: str) -> dict[str, Any]:
        result = self._request(
            "POST",
            "/api/auth/setup",
            include_auth=False,
            json_body={
                "master_password": master_password,
                "confirm_master_password": confirm_password,
            },
        )
        self._session_token = result.get("session_token")
        return result

    def unlock_vault(self, master_password: str) -> dict[str, Any]:
        result = self._request(
            "POST",
            "/api/auth/unlock",
            include_auth=False,
            json_body={"master_password": master_password},
        )
        self._session_token = result.get("session_token")
        return result

    def lock_vault(self) -> dict[str, Any]:
        try:
            return self._request("POST", "/api/auth/lock", include_auth=True)
        finally:
            self._session_token = None

    # ── Dashboard & Global Search ─────────────────────────────────────────────

    def get_dashboard_stats(self) -> dict[str, Any]:
        return self._request("GET", "/api/dashboard/stats")

    def global_search(
        self,
        query: str,
        *,
        category: str | None = None,
        is_favorite: bool | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "GET",
            "/api/search",
            params={"q": query, "category": category, "is_favorite": is_favorite},
        )

    # ── Notes ─────────────────────────────────────────────────────────────────

    def list_notes(
        self,
        *,
        search: str | None = None,
        category: str | None = None,
        is_favorite: bool | None = None,
    ) -> list[dict[str, Any]]:
        return self._request(
            "GET",
            "/api/notes",
            params={"search": search, "category": category, "is_favorite": is_favorite},
        )

    def get_note(self, note_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/notes/{note_id}")

    def create_note(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/notes", json_body=payload)

    def update_note(self, note_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", f"/api/notes/{note_id}", json_body=payload)

    def delete_note(self, note_id: int) -> None:
        self._request("DELETE", f"/api/notes/{note_id}")

    # ── Passwords ─────────────────────────────────────────────────────────────

    def generate_password(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/passwords/generate", json_body=payload)

    def list_passwords(
        self,
        *,
        search: str | None = None,
        category: str | None = None,
        is_favorite: bool | None = None,
    ) -> list[dict[str, Any]]:
        return self._request(
            "GET",
            "/api/passwords",
            params={"search": search, "category": category, "is_favorite": is_favorite},
        )

    def get_password(self, entry_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/passwords/{entry_id}")

    def create_password(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/passwords", json_body=payload)

    def update_password(self, entry_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", f"/api/passwords/{entry_id}", json_body=payload)

    def delete_password(self, entry_id: int) -> None:
        self._request("DELETE", f"/api/passwords/{entry_id}")

    # ── Links ─────────────────────────────────────────────────────────────────

    def list_links(
        self,
        *,
        search: str | None = None,
        category: str | None = None,
        is_favorite: bool | None = None,
    ) -> list[dict[str, Any]]:
        return self._request(
            "GET",
            "/api/links",
            params={"search": search, "category": category, "is_favorite": is_favorite},
        )

    def create_link(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/links", json_body=payload)

    def update_link(self, link_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", f"/api/links/{link_id}", json_body=payload)

    def delete_link(self, link_id: int) -> None:
        self._request("DELETE", f"/api/links/{link_id}")

    # ── Documents ─────────────────────────────────────────────────────────────

    def list_documents(
        self,
        *,
        search: str | None = None,
        category: str | None = None,
        is_favorite: bool | None = None,
    ) -> list[dict[str, Any]]:
        return self._request(
            "GET",
            "/api/documents",
            params={"search": search, "category": category, "is_favorite": is_favorite},
        )

    def upload_document(
        self,
        file_path: str,
        *,
        category: str = "Documents",
        is_favorite: bool = False,
    ) -> dict[str, Any]:
        path = Path(file_path)
        with open(path, "rb") as handle:
            content = handle.read()
        return self._request(
            "POST",
            "/api/documents/upload",
            files={"file": (path.name, content, "application/octet-stream")},
            data={"category": category, "is_favorite": "true" if is_favorite else "false"},
        )

    def download_document(self, doc_id: int) -> tuple[bytes, dict[str, str]]:
        content, headers = self._request(
            "GET", f"/api/documents/{doc_id}/download", expect_bytes=True
        )
        return content, dict(headers)

    def update_document(self, doc_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", f"/api/documents/{doc_id}", json_body=payload)

    def delete_document(self, doc_id: int) -> None:
        self._request("DELETE", f"/api/documents/{doc_id}")

    # ── Photos ────────────────────────────────────────────────────────────────

    def list_photos(
        self,
        *,
        search: str | None = None,
        category: str | None = None,
        is_favorite: bool | None = None,
    ) -> list[dict[str, Any]]:
        return self._request(
            "GET",
            "/api/photos",
            params={"search": search, "category": category, "is_favorite": is_favorite},
        )

    def upload_photo(
        self,
        file_path: str,
        *,
        category: str = "Photos",
        is_favorite: bool = False,
    ) -> dict[str, Any]:
        path = Path(file_path)
        with open(path, "rb") as handle:
            content = handle.read()
        return self._request(
            "POST",
            "/api/photos/upload",
            files={"file": (path.name, content, "application/octet-stream")},
            data={"category": category, "is_favorite": "true" if is_favorite else "false"},
        )

    def get_photo_bytes(self, photo_id: int) -> tuple[bytes, dict[str, str]]:
        content, headers = self._request(
            "GET", f"/api/photos/{photo_id}", expect_bytes=True
        )
        return content, dict(headers)

    def update_photo(self, photo_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", f"/api/photos/{photo_id}", json_body=payload)

    def delete_photo(self, photo_id: int) -> None:
        self._request("DELETE", f"/api/photos/{photo_id}")

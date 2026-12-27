"""Async Qt/QML bridge connecting PersonalVault QML UI to the FastAPI backend via HTTPX."""

from __future__ import annotations

import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import unquote, urlparse

from PySide6.QtCore import Property, QObject, Signal, Slot
from PySide6.QtGui import QGuiApplication

from frontend.api_client import ApiError, VaultApiClient
from frontend.image_provider import VaultImageProvider, render_pdf_preview_bytes
from frontend.recent_tracker import RecentActivityTracker


def _local_path_from_url(file_url_or_path: str) -> str:
    """Convert QML FileDialog file:/// URLs to native OS filesystem paths."""
    if file_url_or_path.startswith("file://"):
        parsed = urlparse(file_url_or_path)
        raw = unquote(parsed.path)
        # Windows file:///C:/... produces leading slash before drive letter
        if len(raw) >= 3 and raw[0] == "/" and raw[2] == ":":
            raw = raw[1:]
        return str(Path(raw))
    return file_url_or_path


def format_file_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    if num_bytes < 1024 * 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.2f} MB"
    return f"{num_bytes / (1024 * 1024 * 1024):.2f} GB"


class VaultBridge(QObject):
    """QObject exposed to QML as `vault` with background HTTPX execution."""

    # Signals for UI state reactivity
    statusChanged = Signal()
    busyChanged = Signal()
    toastRequested = Signal(str, str)  # (message, level: "info"|"success"|"error")
    unlockSucceeded = Signal()
    unlockFailed = Signal(str, int)  # (message, retry_after_seconds)
    vaultLocked = Signal(str)  # reason message
    dashboardChanged = Signal()
    notesChanged = Signal()
    noteCategoriesChanged = Signal()
    noteSaved = Signal()
    selectedNoteChanged = Signal()
    passwordsChanged = Signal()
    passwordCategoriesChanged = Signal()
    passwordSaved = Signal()
    selectedPasswordChanged = Signal()
    generatedPasswordChanged = Signal()
    linksChanged = Signal()
    documentsChanged = Signal()
    documentPreviewChanged = Signal()
    photosChanged = Signal()
    photoPreviewChanged = Signal()
    searchResultsChanged = Signal()
    recentItemsChanged = Signal()

    # Internal thread-marshaling signals
    _runOnMain = Signal(object)

    def __init__(
        self,
        api_client: VaultApiClient,
        photo_provider: VaultImageProvider,
        pdf_provider: VaultImageProvider,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._api = api_client
        self._photo_provider = photo_provider
        self._pdf_provider = pdf_provider
        self._recent = RecentActivityTracker(max_items=8)

        # Auth / status state
        self._initialized: bool = False
        self._unlocked: bool = False
        self._backend_online: bool = False
        self._is_locked_out: bool = False
        self._lockout_seconds: int = 0
        self._seconds_remaining: int = 0
        self._busy_count: int = 0
        self._status_message: str = ""
        self._image_rev: int = 1

        # Vault data state
        self._stats: dict[str, Any] = {
            "total_notes": 0,
            "total_passwords": 0,
            "total_links": 0,
            "total_documents": 0,
            "total_photos": 0,
            "total_favorites": 0,
            "total_storage_bytes": 0,
            "total_items": 0,
            "storage_label": "0 B",
            "categories": {},
        }
        self._notes: list[dict[str, Any]] = []
        self._note_categories: list[str] = []
        self._selected_note: dict[str, Any] = {}
        self._passwords: list[dict[str, Any]] = []
        self._password_categories: list[str] = []
        self._selected_password: dict[str, Any] = {}
        self._generated_password: dict[str, Any] = {}
        self._links: list[dict[str, Any]] = []
        self._documents: list[dict[str, Any]] = []
        self._document_preview: dict[str, Any] = {}
        self._photos: list[dict[str, Any]] = []
        self._photo_preview: dict[str, Any] = {}
        self._search_results: dict[str, Any] = {
            "query": "",
            "notes": [],
            "passwords": [],
            "links": [],
            "documents": [],
            "photos": [],
        }

        self._runOnMain.connect(self._execute_on_main)

    @Slot(object)
    def _execute_on_main(self, callback: Callable[[], None]) -> None:
        callback()

    def _post_main(self, callback: Callable[[], None]) -> None:
        self._runOnMain.emit(callback)

    def _inc_busy(self) -> None:
        self._busy_count += 1
        self.busyChanged.emit()

    def _dec_busy(self) -> None:
        self._busy_count = max(0, self._busy_count - 1)
        self.busyChanged.emit()

    def _run_async(
        self,
        worker: Callable[[], Any],
        on_success: Callable[[Any], None] | None = None,
        on_error: Callable[[ApiError], None] | None = None,
        *,
        show_busy: bool = True,
    ) -> None:
        if show_busy:
            self._inc_busy()

        def _target() -> None:
            try:
                result = worker()
            except ApiError as exc:
                def _handle_err() -> None:
                    if show_busy:
                        self._dec_busy()
                    if exc.is_locked or exc.is_unauthorized:
                        if self._unlocked and on_error is None:
                            self._clear_private_state()
                            self._unlocked = False
                            self.statusChanged.emit()
                            self.vaultLocked.emit(exc.message)
                            return
                        if self._unlocked and not exc.message.lower().startswith("incorrect"):
                            self._clear_private_state()
                            self._unlocked = False
                            self.statusChanged.emit()
                            self.vaultLocked.emit(exc.message)
                            return
                    if on_error is not None:
                        on_error(exc)
                    else:
                        self.toastRequested.emit(exc.message, "error")

                self._post_main(_handle_err)
                return
            except Exception:
                def _handle_unexpected() -> None:
                    if show_busy:
                        self._dec_busy()
                    self.toastRequested.emit(
                        "An unexpected local client error occurred.", "error"
                    )

                self._post_main(_handle_unexpected)
                return

            def _handle_ok() -> None:
                if show_busy:
                    self._dec_busy()
                if on_success is not None:
                    on_success(result)

            self._post_main(_handle_ok)

        threading.Thread(target=_target, daemon=True).start()

    def _clear_private_state(self) -> None:
        self._api.clear_token()
        self._photo_provider.clear()
        self._pdf_provider.clear()
        self._recent.clear()
        self._notes = []
        self._note_categories = []
        self._selected_note = {}
        self._passwords = []
        self._password_categories = []
        self._selected_password = {}
        self._generated_password = {}
        self._links = []
        self._documents = []
        self._document_preview = {}
        self._photos = []
        self._photo_preview = {}
        self._search_results = {
            "query": "",
            "notes": [],
            "passwords": [],
            "links": [],
            "documents": [],
            "photos": [],
        }
        self._stats = {
            "total_notes": 0,
            "total_passwords": 0,
            "total_links": 0,
            "total_documents": 0,
            "total_photos": 0,
            "total_favorites": 0,
            "total_storage_bytes": 0,
            "total_items": 0,
            "storage_label": "0 B",
            "categories": {},
        }
        self.notesChanged.emit()
        self.noteCategoriesChanged.emit()
        self.selectedNoteChanged.emit()
        self.passwordsChanged.emit()
        self.passwordCategoriesChanged.emit()
        self.selectedPasswordChanged.emit()
        self.generatedPasswordChanged.emit()
        self.linksChanged.emit()
        self.documentsChanged.emit()
        self.documentPreviewChanged.emit()
        self.photosChanged.emit()
        self.photoPreviewChanged.emit()
        self.dashboardChanged.emit()
        self.searchResultsChanged.emit()
        self.recentItemsChanged.emit()

    # ── Read-only Qt Properties ───────────────────────────────────────────────

    @Property(bool, notify=statusChanged)
    def initialized(self) -> bool:
        return self._initialized

    @Property(bool, notify=statusChanged)
    def unlocked(self) -> bool:
        return self._unlocked

    @Property(bool, notify=statusChanged)
    def backendOnline(self) -> bool:
        return self._backend_online

    @Property(bool, notify=statusChanged)
    def isLockedOut(self) -> bool:
        return self._is_locked_out

    @Property(int, notify=statusChanged)
    def lockoutSeconds(self) -> int:
        return self._lockout_seconds

    @Property(int, notify=statusChanged)
    def secondsRemaining(self) -> int:
        return self._seconds_remaining

    @Property(str, notify=statusChanged)
    def statusMessage(self) -> str:
        return self._status_message

    @Property(str, constant=True)
    def apiBaseUrl(self) -> str:
        return self._api.base_url

    @Property(bool, notify=busyChanged)
    def busy(self) -> bool:
        return self._busy_count > 0

    @Property("QVariantMap", notify=dashboardChanged)
    def stats(self) -> dict[str, Any]:
        return self._stats

    @Property("QVariantList", notify=recentItemsChanged)
    def recentItems(self) -> list[dict[str, Any]]:
        return self._recent.list_items()

    @staticmethod
    def _extract_categories(rows: list[dict[str, Any]]) -> list[str]:
        seen: dict[str, str] = {}
        for row in rows:
            raw = str(row.get("category") or "").strip()
            if raw and raw.lower() not in seen:
                seen[raw.lower()] = raw
        return sorted(seen.values(), key=lambda s: s.lower())

    @Property("QVariantList", notify=notesChanged)
    def notes(self) -> list[dict[str, Any]]:
        return self._notes

    @Property("QVariantList", notify=noteCategoriesChanged)
    def noteCategories(self) -> list[str]:
        return self._note_categories

    @Property("QVariantMap", notify=selectedNoteChanged)
    def selectedNote(self) -> dict[str, Any]:
        return self._selected_note

    @Property("QVariantList", notify=passwordsChanged)
    def passwords(self) -> list[dict[str, Any]]:
        return self._passwords

    @Property("QVariantList", notify=passwordCategoriesChanged)
    def passwordCategories(self) -> list[str]:
        return self._password_categories

    @Property("QVariantMap", notify=selectedPasswordChanged)
    def selectedPassword(self) -> dict[str, Any]:
        return self._selected_password

    @Property("QVariantMap", notify=generatedPasswordChanged)
    def generatedPassword(self) -> dict[str, Any]:
        return self._generated_password

    @Property("QVariantList", notify=linksChanged)
    def links(self) -> list[dict[str, Any]]:
        return self._links

    @Property("QVariantList", notify=documentsChanged)
    def documents(self) -> list[dict[str, Any]]:
        return self._documents

    @Property("QVariantMap", notify=documentPreviewChanged)
    def documentPreview(self) -> dict[str, Any]:
        return self._document_preview

    @Property("QVariantList", notify=photosChanged)
    def photos(self) -> list[dict[str, Any]]:
        return self._photos

    @Property("QVariantMap", notify=photoPreviewChanged)
    def photoPreview(self) -> dict[str, Any]:
        return self._photo_preview

    @Property("QVariantMap", notify=searchResultsChanged)
    def searchResults(self) -> dict[str, Any]:
        return self._search_results

    # ── Utility Slots ─────────────────────────────────────────────────────────

    @Slot(str)
    def copyToClipboard(self, text: str) -> None:
        if not text:
            return
        clipboard = QGuiApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(text)
            self.toastRequested.emit("Copied to clipboard.", "success")

    @Slot(int, result=str)
    def formatBytes(self, num_bytes: int) -> str:
        return format_file_size(num_bytes)

    @Slot(result=str)
    def greeting(self) -> str:
        hour = datetime.now().hour
        if hour < 12:
            return "Good morning"
        if hour < 17:
            return "Good afternoon"
        return "Good evening"

    # ── Authentication Slots ──────────────────────────────────────────────────

    @Slot()
    def checkStatus(self) -> None:
        def _on_ok(data: dict[str, Any]) -> None:
            self._backend_online = True
            self._initialized = bool(data.get("initialized", False))
            backend_unlocked = bool(data.get("unlocked", False))
            self._is_locked_out = bool(data.get("is_locked_out", False))
            self._lockout_seconds = int(data.get("lockout_remaining_seconds", 0))
            self._seconds_remaining = int(data.get("seconds_remaining", 0))
            if self._unlocked and not (backend_unlocked and self._api.has_token):
                self._clear_private_state()
                self._unlocked = False
                self.vaultLocked.emit("Session expired. Vault has been locked.")
            self._status_message = ""
            self.statusChanged.emit()

        def _on_err(exc: ApiError) -> None:
            self._backend_online = False
            self._status_message = exc.message
            self.statusChanged.emit()

        self._run_async(self._api.get_auth_status, _on_ok, _on_err, show_busy=False)

    @Slot(str, str)
    def setupVault(self, master_password: str, confirm_password: str) -> None:
        if not master_password:
            self.unlockFailed.emit("Enter a master password to initialize your vault.", 0)
            return
        if master_password != confirm_password:
            self.unlockFailed.emit("Master password confirmation does not match.", 0)
            return

        def _on_ok(_data: dict[str, Any]) -> None:
            self._backend_online = True
            self._initialized = True
            self._unlocked = True
            self._is_locked_out = False
            self._lockout_seconds = 0
            self._status_message = ""
            self.statusChanged.emit()
            self.unlockSucceeded.emit()
            self.loadAllData()
            self.toastRequested.emit("Vault initialized and unlocked.", "success")

        def _on_err(exc: ApiError) -> None:
            self.unlockFailed.emit(exc.message, exc.retry_after)

        self._run_async(
            lambda: self._api.setup_vault(master_password, confirm_password),
            _on_ok,
            _on_err,
        )

    @Slot(str)
    def unlockVault(self, master_password: str) -> None:
        if not master_password:
            self.unlockFailed.emit("Enter your master password.", 0)
            return

        def _on_ok(_data: dict[str, Any]) -> None:
            self._backend_online = True
            self._initialized = True
            self._unlocked = True
            self._is_locked_out = False
            self._lockout_seconds = 0
            self._status_message = ""
            self.statusChanged.emit()
            self.unlockSucceeded.emit()
            self.loadAllData()

        def _on_err(exc: ApiError) -> None:
            if exc.status_code == 429:
                self._is_locked_out = True
                self._lockout_seconds = max(1, exc.retry_after)
                self.statusChanged.emit()
            self.unlockFailed.emit(exc.message, exc.retry_after)

        self._run_async(lambda: self._api.unlock_vault(master_password), _on_ok, _on_err)

    @Slot()
    def lockVault(self) -> None:
        def _finish(_res: Any = None) -> None:
            self._clear_private_state()
            self._unlocked = False
            self._status_message = ""
            self.statusChanged.emit()
            self.vaultLocked.emit("Vault locked securely.")

        self._run_async(self._api.lock_vault, _finish, lambda _e: _finish(), show_busy=False)

    # ── Dashboard & Search ────────────────────────────────────────────────────

    @Slot()
    def loadAllData(self) -> None:
        self.refreshDashboard()
        self.loadNotes("", "", False)
        self.loadPasswords("", "", False)
        self.loadLinks("", "", False)
        self.loadDocuments("", "", False)
        self.loadPhotos("", "", False)

    @Slot()
    def refreshDashboard(self) -> None:
        def _on_ok(data: dict[str, Any]) -> None:
            total = (
                int(data.get("total_notes", 0))
                + int(data.get("total_passwords", 0))
                + int(data.get("total_links", 0))
                + int(data.get("total_documents", 0))
                + int(data.get("total_photos", 0))
            )
            storage_bytes = int(data.get("total_storage_bytes", 0))
            self._stats = {
                **data,
                "total_items": total,
                "storage_label": format_file_size(storage_bytes),
            }
            self.dashboardChanged.emit()

        self._run_async(self._api.get_dashboard_stats, _on_ok, show_busy=False)

    @Slot(str)
    def runGlobalSearch(self, query: str) -> None:
        cleaned = query.strip()
        if not cleaned:
            self._search_results = {
                "query": "",
                "notes": [],
                "passwords": [],
                "links": [],
                "documents": [],
                "photos": [],
            }
            self.searchResultsChanged.emit()
            return

        def _on_ok(data: dict[str, Any]) -> None:
            self._search_results = data
            self.searchResultsChanged.emit()

        self._run_async(lambda: self._api.global_search(cleaned), _on_ok)

    # ── Notes ─────────────────────────────────────────────────────────────────

    @Slot(str, str, bool)
    def loadNotes(self, search: str, category: str, favorites_only: bool) -> None:
        fav = True if favorites_only else None
        is_unfiltered = not search.strip() and not category.strip() and not favorites_only

        def _on_ok(rows: list[dict[str, Any]]) -> None:
            self._notes = rows
            self.notesChanged.emit()
            if is_unfiltered:
                cats = self._extract_categories(rows)
                if cats != self._note_categories:
                    self._note_categories = cats
                    self.noteCategoriesChanged.emit()

        self._run_async(
            lambda: self._api.list_notes(
                search=search or None,
                category=category or None,
                is_favorite=fav,
            ),
            _on_ok,
            show_busy=False,
        )

    @Slot(int)
    def selectNote(self, note_id: int) -> None:
        def _on_ok(note: dict[str, Any]) -> None:
            self._selected_note = note
            self._recent.record(
                "note",
                int(note["id"]),
                note.get("title", "Note"),
                "Personal Note",
                note.get("category", "General"),
            )
            self.selectedNoteChanged.emit()
            self.recentItemsChanged.emit()

        self._run_async(lambda: self._api.get_note(note_id), _on_ok, show_busy=False)

    @Slot()
    def clearSelectedNote(self) -> None:
        self._selected_note = {}
        self.selectedNoteChanged.emit()

    @Slot(int, str, str, str, bool)
    def saveNote(
        self, note_id: int, title: str, content: str, category: str, is_favorite: bool
    ) -> None:
        payload = {
            "title": title.strip(),
            "content": content,
            "category": category.strip() or "General",
            "is_favorite": is_favorite,
        }
        if not payload["title"]:
            self.toastRequested.emit("Note title is required.", "error")
            return

        def _on_ok(saved: dict[str, Any]) -> None:
            self._selected_note = {}
            self._recent.record(
                "note",
                int(saved["id"]),
                saved.get("title", "Note"),
                "Personal Note",
                saved.get("category", "General"),
            )
            self.selectedNoteChanged.emit()
            self.noteSaved.emit()
            self.recentItemsChanged.emit()
            self.loadNotes("", "", False)
            self.refreshDashboard()
            self.toastRequested.emit("Note encrypted and saved.", "success")

        if note_id > 0:
            self._run_async(lambda: self._api.update_note(note_id, payload), _on_ok)
        else:
            self._run_async(lambda: self._api.create_note(payload), _on_ok)

    @Slot(int)
    def deleteNote(self, note_id: int) -> None:
        def _on_ok(_res: Any) -> None:
            self._recent.remove("note", note_id)
            if self._selected_note.get("id") == note_id:
                self._selected_note = {}
                self.selectedNoteChanged.emit()
            self.recentItemsChanged.emit()
            self.loadNotes("", "", False)
            self.refreshDashboard()
            self.toastRequested.emit("Note deleted.", "info")

        self._run_async(lambda: self._api.delete_note(note_id), _on_ok)

    # ── Passwords ─────────────────────────────────────────────────────────────

    @Slot(str, str, bool)
    def loadPasswords(self, search: str, category: str, favorites_only: bool) -> None:
        fav = True if favorites_only else None
        is_unfiltered = not search.strip() and not category.strip() and not favorites_only

        def _on_ok(rows: list[dict[str, Any]]) -> None:
            self._passwords = rows
            self.passwordsChanged.emit()
            if is_unfiltered:
                cats = self._extract_categories(rows)
                if cats != self._password_categories:
                    self._password_categories = cats
                    self.passwordCategoriesChanged.emit()

        self._run_async(
            lambda: self._api.list_passwords(
                search=search or None,
                category=category or None,
                is_favorite=fav,
            ),
            _on_ok,
            show_busy=False,
        )

    @Slot(int)
    def selectPassword(self, entry_id: int) -> None:
        def _on_ok(entry: dict[str, Any]) -> None:
            self._selected_password = entry
            self._recent.record(
                "password",
                int(entry["id"]),
                entry.get("website_name", "Credential"),
                entry.get("username", ""),
                entry.get("category", "General"),
            )
            self.selectedPasswordChanged.emit()
            self.recentItemsChanged.emit()

        self._run_async(lambda: self._api.get_password(entry_id), _on_ok, show_busy=False)

    @Slot()
    def clearSelectedPassword(self) -> None:
        self._selected_password = {}
        self.selectedPasswordChanged.emit()

    @Slot(int, str, str, str, str, str, str, bool)
    def savePassword(
        self,
        entry_id: int,
        website_name: str,
        website_url: str,
        username: str,
        password: str,
        notes: str,
        category: str,
        is_favorite: bool,
    ) -> None:
        payload: dict[str, Any] = {
            "website_name": website_name.strip(),
            "website_url": website_url.strip() or None,
            "username": username.strip(),
            "notes": notes,
            "category": category.strip() or "General",
            "is_favorite": is_favorite,
        }
        if password:
            payload["password"] = password
        elif entry_id <= 0:
            self.toastRequested.emit("Password is required for new entries.", "error")
            return

        def _on_ok(saved: dict[str, Any]) -> None:
            self._selected_password = {}
            self._recent.record(
                "password",
                int(saved["id"]),
                saved.get("website_name", "Credential"),
                saved.get("username", ""),
                saved.get("category", "General"),
            )
            self.selectedPasswordChanged.emit()
            self.passwordSaved.emit()
            self.recentItemsChanged.emit()
            self.loadPasswords("", "", False)
            self.refreshDashboard()
            self.toastRequested.emit("Credential encrypted and saved.", "success")

        if entry_id > 0:
            self._run_async(lambda: self._api.update_password(entry_id, payload), _on_ok)
        else:
            self._run_async(lambda: self._api.create_password(payload), _on_ok)

    @Slot(int)
    def deletePassword(self, entry_id: int) -> None:
        def _on_ok(_res: Any) -> None:
            self._recent.remove("password", entry_id)
            if self._selected_password.get("id") == entry_id:
                self._selected_password = {}
                self.selectedPasswordChanged.emit()
            self.recentItemsChanged.emit()
            self.loadPasswords("", "", False)
            self.refreshDashboard()
            self.toastRequested.emit("Credential deleted.", "info")

        self._run_async(lambda: self._api.delete_password(entry_id), _on_ok)

    @Slot(int, bool, bool, bool, bool, bool)
    def generateStrongPassword(
        self,
        length: int,
        include_upper: bool,
        include_lower: bool,
        include_digits: bool,
        include_symbols: bool,
        exclude_ambiguous: bool,
    ) -> None:
        payload = {
            "length": length,
            "include_uppercase": include_upper,
            "include_lowercase": include_lower,
            "include_digits": include_digits,
            "include_symbols": include_symbols,
            "exclude_ambiguous": exclude_ambiguous,
        }

        def _on_ok(res: dict[str, Any]) -> None:
            self._generated_password = res
            self.generatedPasswordChanged.emit()

        self._run_async(lambda: self._api.generate_password(payload), _on_ok, show_busy=False)

    # ── Links ─────────────────────────────────────────────────────────────────

    @Slot(str, str, bool)
    def loadLinks(self, search: str, category: str, favorites_only: bool) -> None:
        fav = True if favorites_only else None

        def _on_ok(rows: list[dict[str, Any]]) -> None:
            self._links = rows
            self.linksChanged.emit()

        self._run_async(
            lambda: self._api.list_links(
                search=search or None,
                category=category or None,
                is_favorite=fav,
            ),
            _on_ok,
            show_busy=False,
        )

    @Slot(int, str, str, str, str, bool)
    def saveLink(
        self,
        link_id: int,
        title: str,
        url: str,
        description: str,
        category: str,
        is_favorite: bool,
    ) -> None:
        payload = {
            "title": title.strip(),
            "url": url.strip(),
            "description": description.strip() or None,
            "category": category.strip() or "General",
            "is_favorite": is_favorite,
        }

        def _on_ok(saved: dict[str, Any]) -> None:
            self._recent.record(
                "link",
                int(saved["id"]),
                saved.get("title", "Link"),
                saved.get("url", ""),
                saved.get("category", "General"),
            )
            self.recentItemsChanged.emit()
            self.loadLinks("", "", False)
            self.refreshDashboard()
            self.toastRequested.emit("Link saved.", "success")

        if link_id > 0:
            self._run_async(lambda: self._api.update_link(link_id, payload), _on_ok)
        else:
            self._run_async(lambda: self._api.create_link(payload), _on_ok)

    @Slot(int, bool)
    def toggleLinkFavorite(self, link_id: int, is_favorite: bool) -> None:
        def _on_ok(_res: Any) -> None:
            self.loadLinks("", "", False)
            self.refreshDashboard()

        self._run_async(
            lambda: self._api.update_link(link_id, {"is_favorite": is_favorite}),
            _on_ok,
            show_busy=False,
        )

    @Slot(int)
    def deleteLink(self, link_id: int) -> None:
        def _on_ok(_res: Any) -> None:
            self._recent.remove("link", link_id)
            self.recentItemsChanged.emit()
            self.loadLinks("", "", False)
            self.refreshDashboard()
            self.toastRequested.emit("Link deleted.", "info")

        self._run_async(lambda: self._api.delete_link(link_id), _on_ok)

    # ── Documents ─────────────────────────────────────────────────────────────

    @Slot(str, str, bool)
    def loadDocuments(self, search: str, category: str, favorites_only: bool) -> None:
        fav = True if favorites_only else None

        def _on_ok(rows: list[dict[str, Any]]) -> None:
            self._documents = [
                {**row, "size_label": format_file_size(int(row.get("file_size", 0)))}
                for row in rows
            ]
            self.documentsChanged.emit()

        self._run_async(
            lambda: self._api.list_documents(
                search=search or None,
                category=category or None,
                is_favorite=fav,
            ),
            _on_ok,
            show_busy=False,
        )

    @Slot(str, str, bool)
    def uploadDocument(self, file_url: str, category: str, is_favorite: bool) -> None:
        path = _local_path_from_url(file_url)

        def _on_ok(doc: dict[str, Any]) -> None:
            self._recent.record(
                "document",
                int(doc["id"]),
                doc.get("filename", "Document"),
                format_file_size(int(doc.get("file_size", 0))),
                doc.get("category", "Documents"),
            )
            self.recentItemsChanged.emit()
            self.loadDocuments("", "", False)
            self.refreshDashboard()
            self.toastRequested.emit("Document encrypted and stored.", "success")

        self._run_async(
            lambda: self._api.upload_document(
                path, category=category.strip() or "Documents", is_favorite=is_favorite
            ),
            _on_ok,
        )

    @Slot(int, str, str, int, str)
    def previewDocument(
        self, doc_id: int, filename: str, file_type: str, file_size: int, category: str
    ) -> None:
        def _worker() -> dict[str, Any]:
            raw_bytes, _headers = self._api.download_document(doc_id)
            preview_mode = "metadata"
            preview_text = ""
            preview_image_url = ""

            if file_type == "application/pdf" or filename.lower().endswith(".pdf"):
                image = render_pdf_preview_bytes(raw_bytes, target_width=1000)
                if image is not None:
                    self._image_rev += 1
                    key = str(doc_id)
                    self._pdf_provider.put_image(key, image)
                    preview_mode = "image"
                    preview_image_url = f"image://vaultpdf/{key}?v={self._image_rev}"
            elif file_type.startswith("text/") or filename.lower().endswith(
                (".txt", ".md", ".csv", ".json", ".rtf")
            ):
                preview_mode = "text"
                preview_text = raw_bytes[:12000].decode("utf-8", errors="replace")

            return {
                "id": doc_id,
                "filename": filename,
                "file_type": file_type,
                "file_size": file_size,
                "size_label": format_file_size(file_size),
                "category": category,
                "mode": preview_mode,
                "text": preview_text,
                "image_url": preview_image_url,
            }

        def _on_ok(preview: dict[str, Any]) -> None:
            self._document_preview = preview
            self._recent.record(
                "document",
                doc_id,
                filename,
                format_file_size(file_size),
                category,
            )
            self.documentPreviewChanged.emit()
            self.recentItemsChanged.emit()

        self._run_async(_worker, _on_ok)

    @Slot()
    def clearDocumentPreview(self) -> None:
        doc_id = self._document_preview.get("id")
        if doc_id is not None:
            self._pdf_provider.remove(str(doc_id))
        self._document_preview = {}
        self.documentPreviewChanged.emit()

    @Slot(int, str)
    def saveDocumentToDisk(self, doc_id: int, destination_url: str) -> None:
        dest = _local_path_from_url(destination_url)

        def _worker() -> str:
            raw_bytes, _headers = self._api.download_document(doc_id)
            target = Path(dest)
            target.write_bytes(raw_bytes)
            return target.name

        self._run_async(
            _worker,
            lambda name: self.toastRequested.emit(f"Saved '{name}'.", "success"),
        )

    @Slot(int, bool)
    def toggleDocumentFavorite(self, doc_id: int, is_favorite: bool) -> None:
        self._run_async(
            lambda: self._api.update_document(doc_id, {"is_favorite": is_favorite}),
            lambda _r: (self.loadDocuments("", "", False), self.refreshDashboard()),
            show_busy=False,
        )

    @Slot(int)
    def deleteDocument(self, doc_id: int) -> None:
        def _on_ok(_res: Any) -> None:
            self._pdf_provider.remove(str(doc_id))
            self._recent.remove("document", doc_id)
            if self._document_preview.get("id") == doc_id:
                self._document_preview = {}
                self.documentPreviewChanged.emit()
            self.recentItemsChanged.emit()
            self.loadDocuments("", "", False)
            self.refreshDashboard()
            self.toastRequested.emit("Document permanently deleted.", "info")

        self._run_async(lambda: self._api.delete_document(doc_id), _on_ok)

    # ── Photos ────────────────────────────────────────────────────────────────

    @Slot(str, str, bool)
    def loadPhotos(self, search: str, category: str, favorites_only: bool) -> None:
        fav = True if favorites_only else None

        def _on_ok(rows: list[dict[str, Any]]) -> None:
            enriched: list[dict[str, Any]] = []
            for row in rows:
                photo_id = int(row["id"])
                enriched.append(
                    {
                        **row,
                        "size_label": format_file_size(int(row.get("file_size", 0))),
                        "image_url": "",
                    }
                )
            self._photos = enriched
            self.photosChanged.emit()
            # Preload decrypted thumbnails asynchronously in memory (no disk writes)
            for row in rows[:24]:
                self._fetch_photo_into_cache(int(row["id"]), mark_preview=False)

        self._run_async(
            lambda: self._api.list_photos(
                search=search or None,
                category=category or None,
                is_favorite=fav,
            ),
            _on_ok,
            show_busy=False,
        )

    def _fetch_photo_into_cache(
        self,
        photo_id: int,
        *,
        mark_preview: bool = False,
        meta: dict[str, Any] | None = None,
    ) -> None:
        def _worker() -> str:
            raw_bytes, _headers = self._api.get_photo_bytes(photo_id)
            ok = self._photo_provider.put_bytes(str(photo_id), raw_bytes)
            if not ok:
                raise ApiError("Could not decode image bytes.")
            self._image_rev += 1
            return f"image://vaultphoto/{photo_id}?v={self._image_rev}"

        def _on_ok(image_url: str) -> None:
            updated = False
            for item in self._photos:
                if int(item.get("id", -1)) == photo_id:
                    item["image_url"] = image_url
                    updated = True
                    break
            if updated:
                self.photosChanged.emit()
            if mark_preview and meta is not None:
                self._photo_preview = {**meta, "image_url": image_url}
                self._recent.record(
                    "photo",
                    photo_id,
                    meta.get("filename", "Photo"),
                    format_file_size(int(meta.get("file_size", 0))),
                    meta.get("category", "Photos"),
                )
                self.photoPreviewChanged.emit()
                self.recentItemsChanged.emit()

        self._run_async(_worker, _on_ok, show_busy=mark_preview)

    @Slot(str, str, bool)
    def uploadPhoto(self, file_url: str, category: str, is_favorite: bool) -> None:
        path = _local_path_from_url(file_url)

        def _on_ok(photo: dict[str, Any]) -> None:
            self._recent.record(
                "photo",
                int(photo["id"]),
                photo.get("filename", "Photo"),
                format_file_size(int(photo.get("file_size", 0))),
                photo.get("category", "Photos"),
            )
            self.recentItemsChanged.emit()
            self.loadPhotos("", "", False)
            self.refreshDashboard()
            self.toastRequested.emit("Photo encrypted and added to gallery.", "success")

        self._run_async(
            lambda: self._api.upload_photo(
                path, category=category.strip() or "Photos", is_favorite=is_favorite
            ),
            _on_ok,
        )

    @Slot(int, str, str, int, str)
    def previewPhoto(
        self, photo_id: int, filename: str, file_type: str, file_size: int, category: str
    ) -> None:
        meta = {
            "id": photo_id,
            "filename": filename,
            "file_type": file_type,
            "file_size": file_size,
            "size_label": format_file_size(file_size),
            "category": category,
        }
        self._fetch_photo_into_cache(photo_id, mark_preview=True, meta=meta)

    @Slot()
    def clearPhotoPreview(self) -> None:
        self._photo_preview = {}
        self.photoPreviewChanged.emit()

    @Slot(int, bool)
    def togglePhotoFavorite(self, photo_id: int, is_favorite: bool) -> None:
        self._run_async(
            lambda: self._api.update_photo(photo_id, {"is_favorite": is_favorite}),
            lambda _r: (self.loadPhotos("", "", False), self.refreshDashboard()),
            show_busy=False,
        )

    @Slot(int)
    def deletePhoto(self, photo_id: int) -> None:
        def _on_ok(_res: Any) -> None:
            self._photo_provider.remove(str(photo_id))
            self._recent.remove("photo", photo_id)
            if self._photo_preview.get("id") == photo_id:
                self._photo_preview = {}
                self.photoPreviewChanged.emit()
            self.recentItemsChanged.emit()
            self.loadPhotos("", "", False)
            self.refreshDashboard()
            self.toastRequested.emit("Photo deleted.", "info")

        self._run_async(lambda: self._api.delete_photo(photo_id), _on_ok)

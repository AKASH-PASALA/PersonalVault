"""PersonalVault single-click desktop launcher.

Starts the FastAPI backend on 127.0.0.1 in a managed background thread, waits
for /api/health readiness, launches the PySide6/QML interface with no console
window, prevents duplicate instances, handles port conflicts gracefully, and
shuts down the backend cleanly on exit.
"""

from __future__ import annotations

import ctypes
import logging
import socket
import sys
import threading
import time
from pathlib import Path

import httpx
import uvicorn

# Ensure project root is importable in dev mode.
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PySide6.QtCore import QLockFile
from PySide6.QtGui import QGuiApplication

from app import create_app
from config import USER_DATA_ROOT, settings
from frontend.main import run_desktop_app, set_windows_app_user_model_id

logger = logging.getLogger("personalvault.launcher")

# Always enforce loopback-only binding for offline desktop security.
LOOPBACK_HOST = "127.0.0.1"


def _configure_logging() -> None:
    """Configure non-sensitive logging safely for both console and --noconsole modes."""
    if sys.stdout is None or sys.stderr is None:
        log_dir = USER_DATA_ROOT / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / "launcher.log"
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(name)s: %(message)s",
            filename=str(log_file),
            encoding="utf-8",
            force=True,
        )
    else:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(name)s: %(message)s",
            force=True,
        )


def show_error_dialog(title: str, message: str) -> None:
    """Show a native Windows error dialog (works with no console window)."""
    if sys.platform == "win32":
        try:
            MB_OK = 0x0
            MB_ICONERROR = 0x10
            ctypes.windll.user32.MessageBoxW(0, message, title, MB_OK | MB_ICONERROR)
            return
        except Exception:
            pass
    if sys.stderr is not None:
        print(f"[{title}] {message}", file=sys.stderr)


def show_info_dialog(title: str, message: str) -> None:
    """Show a native Windows informational dialog."""
    if sys.platform == "win32":
        try:
            MB_OK = 0x0
            MB_ICONINFORMATION = 0x40
            ctypes.windll.user32.MessageBoxW(0, message, title, MB_OK | MB_ICONINFORMATION)
            return
        except Exception:
            pass
    if sys.stdout is not None:
        print(f"[{title}] {message}")


def is_port_available(host: str, port: int) -> bool:
    """Return True if TCP (host, port) can be bound right now."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 0)
        try:
            sock.bind((host, port))
            return True
        except OSError:
            return False


def is_personalvault_running_on(host: str, port: int, timeout: float = 0.75) -> bool:
    """Check whether an existing PersonalVault backend responds on host:port."""
    try:
        resp = httpx.get(f"http://{host}:{port}/api/health", timeout=timeout)
        if resp.status_code == 200:
            data = resp.json()
            return data.get("service") == settings.app_name
    except Exception:
        return False
    return False


class SingleInstanceLock:
    """Per-user single-instance guard backed by Qt's QLockFile."""

    def __init__(self, lock_path: Path | None = None) -> None:
        self.lock_path = lock_path or (USER_DATA_ROOT / "personalvault.lock")
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = QLockFile(str(self.lock_path))
        self._lock.setStaleLockTime(30_000)
        self._acquired = False

    def acquire(self) -> bool:
        self._acquired = self._lock.tryLock(0)
        return self._acquired

    def release(self) -> None:
        if self._acquired:
            self._lock.unlock()
            self._acquired = False


class BackendServerController:
    """Runs the FastAPI app via Uvicorn in a managed daemon thread on 127.0.0.1."""

    def __init__(self, host: str = LOOPBACK_HOST, port: int | None = None) -> None:
        if host != LOOPBACK_HOST:
            raise ValueError("PersonalVault backend must bind exclusively to 127.0.0.1.")
        self.host = host
        self.port = port if port is not None else settings.port
        self._server: uvicorn.Server | None = None
        self._thread: threading.Thread | None = None
        self._startup_error: BaseException | None = None

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def start(self, ready_timeout: float = 15.0) -> None:
        """Start Uvicorn server thread and block until /api/health reports ready."""
        if not is_port_available(self.host, self.port):
            if is_personalvault_running_on(self.host, self.port):
                raise RuntimeError(
                    f"Another PersonalVault backend is already listening on {self.base_url}."
                )
            raise RuntimeError(
                f"Port {self.port} on {self.host} is already in use by another application.\n\n"
                "Close the conflicting application or set a different PORT in "
                f"{USER_DATA_ROOT / '.env'}."
            )

        fastapi_app = create_app()
        # Disable log_config and access_log so --noconsole Windows exe never crashes
        # trying to attach isatty() formatters and never logs sensitive query strings.
        uv_config = uvicorn.Config(
            app=fastapi_app,
            host=self.host,
            port=self.port,
            log_config=None,
            access_log=False,
            lifespan="on",
            workers=1,
        )
        self._server = uvicorn.Server(config=uv_config)
        self._server.install_signal_handlers = lambda: None  # type: ignore[method-assign]
        self._startup_error = None

        def _serve() -> None:
            try:
                assert self._server is not None
                self._server.run()
            except BaseException as exc:
                self._startup_error = exc
                logger.error("Backend server terminated unexpectedly: %s", exc)

        self._thread = threading.Thread(target=_serve, name="pv-backend", daemon=True)
        self._thread.start()

        deadline = time.monotonic() + ready_timeout
        health_url = f"{self.base_url}/api/health"
        with httpx.Client(timeout=1.0) as probe:
            while time.monotonic() < deadline:
                if self._startup_error is not None:
                    raise RuntimeError(
                        f"PersonalVault backend failed to start: {self._startup_error}"
                    )
                if self._thread is not None and not self._thread.is_alive():
                    raise RuntimeError("PersonalVault backend exited before becoming ready.")
                try:
                    resp = probe.get(health_url)
                    if resp.status_code == 200 and resp.json().get("status") == "ok":
                        logger.info("Backend ready at %s", self.base_url)
                        return
                except Exception:
                    pass
                time.sleep(0.08)

        self.stop()
        raise RuntimeError(
            f"PersonalVault backend did not become ready within {ready_timeout:.0f} seconds."
        )

    def stop(self, timeout: float = 5.0) -> None:
        """Signal Uvicorn to shut down gracefully (triggers lifespan key zeroization)."""
        if self._server is not None:
            self._server.should_exit = True
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=timeout)
        self._server = None
        self._thread = None


def main() -> int:
    _configure_logging()
    set_windows_app_user_model_id()

    # Create QGuiApplication early so QLockFile and Qt internals initialize cleanly.
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)

    instance_lock = SingleInstanceLock()
    if not instance_lock.acquire():
        show_info_dialog(
            "PersonalVault",
            "PersonalVault is already running.\n\nPlease switch to the open PersonalVault window.",
        )
        return 0

    backend = BackendServerController(host=LOOPBACK_HOST, port=settings.port)
    try:
        try:
            backend.start(ready_timeout=15.0)
        except Exception as exc:
            logger.error("Startup failed: %s", exc)
            show_error_dialog("PersonalVault Startup Error", str(exc))
            return 1

        return run_desktop_app(api_base_url=backend.base_url, app_instance=app)
    finally:
        backend.stop(timeout=5.0)
        instance_lock.release()


if __name__ == "__main__":
    raise SystemExit(main())

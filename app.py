"""FastAPI application entry point for PersonalVault backend."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import settings
from database.db import init_db
from routers import (
    auth_routes,
    document_routes,
    link_routes,
    note_routes,
    password_routes,
    photo_routes,
)
from security.key_manager import key_manager

# Configure minimal non-sensitive logging (never logs bodies, headers, or secrets).
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("personalvault")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize local storage/database on startup and zeroize key on shutdown."""
    init_db()
    logger.info("PersonalVault backend initialized (offline-first local mode).")
    try:
        yield
    finally:
        key_manager.lock()
        logger.info("PersonalVault locked and in-memory key cleared on shutdown.")


def create_app() -> FastAPI:
    """Create and configure the PersonalVault FastAPI application instance."""
    application = FastAPI(
        title=f"{settings.app_name} API",
        version=settings.app_version,
        description=(
            "Offline-first personal digital vault REST API with Argon2id key derivation "
            "and AES-256-GCM authenticated encryption for notes, credentials, links, "
            "documents, and photographs."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    if settings.cors_origins:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type"],
        )

    @application.middleware("http")
    async def add_security_headers(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")
            response.headers.setdefault("Pragma", "no-cache")
        return response

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(
        _request: Request,
        _exc: Exception,
    ) -> JSONResponse:
        # Never expose tracebacks or sensitive internals to clients.
        logger.error("Unhandled internal server error occurred.")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An unexpected internal error occurred."},
        )

    @application.get("/api/health", tags=["Health"], summary="Backend health check")
    def health_check() -> dict[str, str]:
        return {"status": "ok", "service": settings.app_name, "version": settings.app_version}

    application.include_router(auth_routes.router)
    application.include_router(auth_routes.vault_router)
    application.include_router(note_routes.router)
    application.include_router(password_routes.router)
    application.include_router(link_routes.router)
    application.include_router(document_routes.router)
    application.include_router(photo_routes.router)

    return application


app: FastAPI = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host=settings.host, port=settings.port, reload=False)

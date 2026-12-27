"""Database engine, session management, and initialization for PersonalVault."""

from __future__ import annotations

from collections.abc import Generator
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from config import ensure_persistent_storage_ready, get_default_storage_dir, settings


class Base(DeclarativeBase):
    """Declarative base class for all SQLAlchemy ORM models."""


def _configure_sqlite_pragmas(dbapi_connection: Any, _connection_record: Any) -> None:
    """Apply security and reliability PRAGMAs for every SQLite connection."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA secure_delete=ON;")
    finally:
        cursor.close()


def create_db_engine(database_url: str) -> Engine:
    """Create a configured SQLAlchemy engine for the given database URL."""
    connect_args: dict[str, Any] = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    db_engine = create_engine(
        database_url,
        connect_args=connect_args,
        future=True,
        pool_pre_ping=True,
    )
    if database_url.startswith("sqlite"):
        event.listen(db_engine, "connect", _configure_sqlite_pragmas)
    return db_engine


engine: Engine = create_db_engine(settings.database_url)
SessionLocal: sessionmaker[Session] = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False,
)


def reconfigure_database(database_url: str) -> None:
    """Rebind the global engine and session factory (used by automated tests)."""
    global engine, SessionLocal
    engine.dispose()
    engine = create_db_engine(database_url)
    SessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
        expire_on_commit=False,
    )


def init_db() -> None:
    """Ensure persistent storage directories exist and create database tables."""
    if settings.storage_dir.resolve() == get_default_storage_dir().resolve():
        ensure_persistent_storage_ready(settings.storage_dir)
    settings.ensure_directories()
    # Import models so metadata is populated before create_all.
    from database import models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

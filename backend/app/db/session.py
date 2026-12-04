"""Database engine and session management."""
from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings

connect_args: dict = {}
if settings.is_sqlite:
    # SQLite needs this so the same connection can be shared across threads.
    connect_args = {"check_same_thread": False}

if settings.USE_PGVECTOR and not settings.is_sqlite:
    # Register pgvector type adapters for PostgreSQL.
    try:
        import pgvector.sqlalchemy  # noqa: F401
    except ImportError:  # pragma: no cover
        pass

_engine_kwargs: dict = {"pool_pre_ping": True, "future": True}
if not settings.is_sqlite:
    _engine_kwargs.update(pool_size=settings.DB_POOL_SIZE, max_overflow=settings.DB_MAX_OVERFLOW)

engine = create_engine(settings.DATABASE_URL, connect_args=connect_args, **_engine_kwargs)

SessionLocal = sessionmaker(
    autocommit=False, autoflush=False, bind=engine, class_=Session, future=True
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables. Used for local dev and tests (Alembic in production)."""
    # Import models so they are registered on Base before create_all.
    from app.db import models  # noqa: F401
    from app.db.base import Base

    Base.metadata.create_all(bind=engine)

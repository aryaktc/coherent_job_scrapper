"""
Database engine and session management.

PostgreSQL only — no SQLite fallback.

**Supabase (recommended)**

- ``DATABASE_URL`` — Supabase transaction pooler (port ``6543``). Do **not** add
  ``pgbouncer=true`` in the URL — that flag is for Prisma only; **psycopg2 rejects it**.
- ``DIRECT_URL`` — direct Postgres (port ``5432``) for ``init_db()`` / DDL when the pooler
  rejects certain operations. Matches Supabase’s Prisma-style split.

Runtime queries always use ``DATABASE_URL``. If ``DIRECT_URL`` is set and differs from
``DATABASE_URL``, table creation uses ``DIRECT_URL`` once then disposes that engine.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Any, Generator
from urllib.parse import parse_qsl, urlparse, urlencode, urlunparse

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from src.database.models import Base
from src.utils.logger import get_logger

load_dotenv()

logger = get_logger(__name__)

# libpq / psycopg2 do not accept Prisma-only query params
_LIBPQ_UNSUPPORTED_QUERY_KEYS = frozenset({"pgbouncer"})


def _strip_invalid_libpq_query_params(url: str) -> str:
    """Drop query keys that cause ``invalid connection option "pgbouncer"`` with psycopg2."""
    if not url or "?" not in url:
        return url
    try:
        parsed = urlparse(url)
        if not parsed.query:
            return url
        pairs = [
            (k, v)
            for k, v in parse_qsl(parsed.query, keep_blank_values=True)
            if k.lower() not in _LIBPQ_UNSUPPORTED_QUERY_KEYS
        ]
        return urlunparse(parsed._replace(query=urlencode(pairs)))
    except Exception:
        return url


def _normalize_postgres_url(url: str) -> str:
    """Ensure SSL for Supabase hosts when not already in the query string."""
    if not url:
        return url
    lower = url.lower()
    if "supabase" in lower and "sslmode=" not in lower:
        sep = "&" if "?" in url else "?"
        return f"{url}{sep}sslmode=require"
    return url


def _uses_external_pooler(url: str) -> bool:
    u = url.lower()
    return "pooler.supabase.com" in u or ":6543/" in u


def _engine_kwargs_for_url(url: str) -> dict[str, Any]:
    """Pool sizing + SSL for Supabase pooler vs self-hosted Postgres."""
    kwargs: dict[str, Any] = {
        "pool_pre_ping": True,
        "pool_recycle": 3600,
    }
    if not url.startswith("postgresql"):
        return kwargs

    if _uses_external_pooler(url):
        # Supabase pooler already multiplexes; avoid a large SQLAlchemy pool on top.
        kwargs["pool_size"] = 5
        kwargs["max_overflow"] = 5
    else:
        kwargs["pool_size"] = 10
        kwargs["max_overflow"] = 20

    return kwargs


# ---------------------------------------------------------------------------
# Engine & session factory
# ---------------------------------------------------------------------------

_RAW_DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
_RAW_DIRECT_URL = os.getenv("DIRECT_URL", "").strip()

def _prepare_pg_url(url: str) -> str:
    """Sanitize for psycopg2 then add sslmode for Supabase when needed."""
    if not url:
        return url
    return _normalize_postgres_url(_strip_invalid_libpq_query_params(url))


DATABASE_URL = _prepare_pg_url(_RAW_DATABASE_URL)
DIRECT_URL = _prepare_pg_url(_RAW_DIRECT_URL) if _RAW_DIRECT_URL else ""

_engine: Engine | None = (
    create_engine(DATABASE_URL, echo=False, **_engine_kwargs_for_url(DATABASE_URL))
    if DATABASE_URL
    else None
)

_SessionLocal = (
    sessionmaker(bind=_engine, autocommit=False, autoflush=False)
    if _engine
    else None
)

if not DATABASE_URL:
    logger.warning(
        "DATABASE_URL is not set. Database operations will fail until it is configured."
    )


def get_engine() -> Engine:
    """Return the SQLAlchemy engine (``DATABASE_URL`` / pooler)."""
    if _engine is None:
        raise RuntimeError(
            "Database engine is not initialized. Set DATABASE_URL in your environment."
        )
    return _engine


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI-compatible dependency that yields a database session.

    Usage (FastAPI)::

        @router.get("/jobs")
        def list_jobs(db: Session = Depends(get_db)):
            ...
    """
    if _SessionLocal is None:
        raise RuntimeError(
            "Database session factory is not initialized. Set DATABASE_URL."
        )
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """
    Context-manager wrapper for non-FastAPI usage (scheduler, scripts).

    Usage::

        with get_session() as session:
            session.query(Job).all()
    """
    if _SessionLocal is None:
        raise RuntimeError(
            "Database session factory is not initialized. Set DATABASE_URL."
        )
    session = _SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db() -> None:
    """
    Create all tables defined in the ORM metadata.

    Uses ``DIRECT_URL`` when set (and different from ``DATABASE_URL``) so DDL runs
    against Supabase direct Postgres; otherwise uses the main engine.
    """
    ddl_url = DIRECT_URL if DIRECT_URL else DATABASE_URL
    if not ddl_url:
        raise RuntimeError(
            "Cannot initialize database: set DATABASE_URL (and optionally DIRECT_URL for Supabase)."
        )

    use_separate_ddl = bool(
        DIRECT_URL and DATABASE_URL and DIRECT_URL != DATABASE_URL
    )

    if use_separate_ddl:
        logger.info("Initializing database tables via DIRECT_URL (Supabase direct) …")
        kw = _engine_kwargs_for_url(ddl_url)
        ddl_engine = create_engine(ddl_url, echo=False, **kw)
        try:
            Base.metadata.create_all(bind=ddl_engine)
        finally:
            ddl_engine.dispose()
        logger.info("Database tables created successfully.")
        return

    if _engine is None:
        raise RuntimeError(
            "Cannot initialize database: DATABASE_URL is not set."
        )

    logger.info("Initializing database tables …")
    Base.metadata.create_all(bind=_engine)
    logger.info("Database tables created successfully.")

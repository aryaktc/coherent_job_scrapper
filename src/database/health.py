"""
Database connectivity and schema validation for startup and diagnostics.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

from src.utils.logger import get_logger

logger = get_logger(__name__)

REQUIRED_TABLES = ("jobs",)


def check_database(engine: Engine) -> dict[str, Any]:
    """
    Ping the database and verify required tables exist.

    Returns a dict suitable for logging and ``/health`` enrichment.
    """
    result: dict[str, Any] = {
        "ok": False,
        "error": None,
        "tables_present": [],
        "tables_missing": [],
        "job_count": None,
    }

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        result["ok"] = True
    except Exception as exc:
        result["error"] = str(exc)
        logger.error("Database ping failed", extra={"error": str(exc)})
        return result

    try:
        insp = inspect(engine)
        names = set(insp.get_table_names())
        for t in REQUIRED_TABLES:
            if t in names:
                result["tables_present"].append(t)
            else:
                result["tables_missing"].append(t)
        if result["tables_missing"]:
            result["ok"] = False
            logger.error(
                "Missing database tables",
                extra={"missing": result["tables_missing"]},
            )
    except Exception as exc:
        result["ok"] = False
        result["error"] = str(exc)
        logger.error("Schema inspection failed", extra={"error": str(exc)})
        return result

    try:
        with engine.connect() as conn:
            row = conn.execute(text("SELECT COUNT(*) FROM jobs")).scalar()
            result["job_count"] = int(row or 0)
    except Exception:
        result["job_count"] = None

    logger.info(
        "Database health check",
        extra={
            "ok": result["ok"],
            "tables_present": result["tables_present"],
            "job_count": result["job_count"],
        },
    )
    return result

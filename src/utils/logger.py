"""
Centralized structured logging for the Hiring Intelligence Platform.

Provides consistent, JSON-formatted logging across all modules:
- scraper
- cleaning pipeline
- database layer
- API
- AI enrichment layer

Usage:
    from src.utils.logger import get_logger
    logger = get_logger(__name__)
    logger.info("Scraping started", extra={"industry": "AI/ML", "source": "indeed"})
"""

import logging
import sys
from datetime import datetime, timezone
from pythonjsonlogger import jsonlogger


# ---------------------------------------------------------------------------
# Custom JSON formatter
# ---------------------------------------------------------------------------

class HiringPlatformFormatter(jsonlogger.JsonFormatter):
    """
    Custom JSON formatter that injects standard fields into every log record:
    - timestamp (ISO-8601 UTC)
    - service identifier
    - log level
    """

    def add_fields(self, log_record: dict, record: logging.LogRecord, message_dict: dict) -> None:
        super().add_fields(log_record, record, message_dict)

        # ISO-8601 UTC timestamp
        log_record["timestamp"] = datetime.now(timezone.utc).isoformat()
        log_record["level"] = record.levelname.upper()
        log_record["module"] = record.module
        log_record["function"] = record.funcName
        log_record["service"] = "hiring-intelligence-platform"


# ---------------------------------------------------------------------------
# Logger factory
# ---------------------------------------------------------------------------

_LOG_LEVEL = logging.INFO
_INITIALIZED_LOGGERS: dict[str, logging.Logger] = {}


def get_logger(name: str, level: int = _LOG_LEVEL) -> logging.Logger:
    """
    Return a structured JSON logger for the given module name.

    Loggers are cached so repeated calls with the same *name* return the
    identical instance.

    Parameters
    ----------
    name : str
        Typically ``__name__`` of the calling module.
    level : int
        Logging level (default: INFO).

    Returns
    -------
    logging.Logger
    """
    if name in _INITIALIZED_LOGGERS:
        return _INITIALIZED_LOGGERS[name]

    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.propagate = False  # Prevent duplicate messages from root logger

    # Stream handler → stdout with JSON formatting
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)

    formatter = HiringPlatformFormatter(
        fmt="%(timestamp)s %(level)s %(name)s %(message)s",
        rename_fields={"levelname": "level", "name": "logger"},
    )
    handler.setFormatter(formatter)

    logger.addHandler(handler)
    _INITIALIZED_LOGGERS[name] = logger

    return logger

"""
Scraper runner — orchestrates all registered source adapters.

Responsibilities:
1. Instantiate and run every source adapter.
2. Merge results into a single list of raw job dicts.
3. Save timestamped raw JSON snapshot to ``data/raw/``.
4. Return the merged list for downstream cleaning.

Adding a new source
-------------------
1. Create a new ``BaseSourceAdapter`` subclass in ``fetcher.py``.
2. Register it in ``_DEFAULT_ADAPTERS`` below.
No changes to the cleaning, database, API, or dashboard layers are needed.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.scraper.fetcher import (
    BaseSourceAdapter,
    IndeedAdapter,
    GreenhouseAdapter,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Project root directory
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_RAW_DATA_DIR = _PROJECT_ROOT / "data" / "raw"


# ---------------------------------------------------------------------------
# Default adapter registry
# ---------------------------------------------------------------------------

def _default_adapters() -> list[BaseSourceAdapter]:
    """Return the default list of source adapters to run."""
    # Indeed first (often blocked); Greenhouse JSON APIs provide reliable fallback data.
    return [
        IndeedAdapter(),
        GreenhouseAdapter(),
    ]


# ---------------------------------------------------------------------------
# ScraperRunner
# ---------------------------------------------------------------------------

class ScraperRunner:
    """
    Orchestrates scraping across all registered source adapters.

    Parameters
    ----------
    adapters : list[BaseSourceAdapter] | None
        Optional custom list of adapters. Defaults to Indeed + Greenhouse.
    """

    def __init__(self, adapters: list[BaseSourceAdapter] | None = None) -> None:
        self.adapters = adapters or _default_adapters()

    def run(self) -> list[dict[str, Any]]:
        """
        Execute all adapters and return the merged raw job list.

        Returns
        -------
        list[dict]
            Combined raw job dictionaries from all sources.
        """
        all_jobs: list[dict[str, Any]] = []
        per_source: dict[str, int] = {}

        for adapter in self.adapters:
            source_name = adapter.get_source_name()
            logger.info(
                "Starting scraper",
                extra={"event": "scraper_start", "source": source_name},
            )

            try:
                jobs = adapter.fetch_all_industries()
                all_jobs.extend(jobs)
                per_source[source_name] = len(jobs)
                logger.info(
                    f"Scraper '{source_name}' completed: {len(jobs)} jobs fetched",
                    extra={
                        "event": "scraper_complete",
                        "source": source_name,
                        "count": len(jobs),
                    },
                )
            except Exception as exc:
                # Graceful degradation: one failed adapter must not crash the pipeline
                per_source[source_name] = 0
                logger.error(
                    f"Scraper '{source_name}' failed entirely: {exc}",
                    extra={
                        "event": "scraper_failed",
                        "source": source_name,
                        "error": str(exc),
                    },
                )

        logger.info(
            f"All scrapers complete. Total raw jobs: {len(all_jobs)}",
            extra={
                "event": "scraper_batch_complete",
                "total": len(all_jobs),
                "per_source": per_source,
            },
        )

        # Save raw snapshot
        if all_jobs:
            self._save_raw_snapshot(all_jobs)

        return all_jobs

    def _save_raw_snapshot(self, jobs: list[dict[str, Any]]) -> Path:
        """
        Save a timestamped JSON snapshot of raw scraped data.

        File pattern: ``data/raw/jobs_YYYY_MM_DD.json``
        """
        _RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now(timezone.utc).strftime("%Y_%m_%d")
        filepath = _RAW_DATA_DIR / f"jobs_{timestamp}.json"

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(jobs, f, indent=2, default=str, ensure_ascii=False)

        logger.info(
            f"Raw data saved: {filepath}",
            extra={"filepath": str(filepath), "record_count": len(jobs)},
        )
        return filepath

"""
Pipeline scheduler for the Hiring Intelligence Platform.

Runs the complete ETL pipeline sequentially:
1. Scrape    → fetch raw job data from all sources
2. Clean     → normalize, parse, deduplicate
3. Load      → upsert into PostgreSQL

Designed to be triggered by:
- GitHub Actions cron (every 6 hours)
- Manual CLI invocation: ``python -m src.scheduler``
"""

from __future__ import annotations

import sys
import time
from datetime import datetime, timezone
from typing import Any

from src.utils.logger import get_logger

logger = get_logger(__name__)


def run_pipeline() -> dict[str, Any]:
    """
    Execute the full ETL pipeline.

    Returns
    -------
    dict
        Summary of pipeline execution with timing and counts.
    """
    start_time = time.time()
    pipeline_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    logger.info(
        f"═══ Pipeline started: {pipeline_id} ═══",
        extra={"pipeline_id": pipeline_id},
    )

    results = {
        "pipeline_id": pipeline_id,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "scrape_count": 0,
        "clean_count": 0,
        "load_result": {},
        "errors": [],
    }

    # ------------------------------------------------------------------
    # Step 1: Scrape
    # ------------------------------------------------------------------
    logger.info("Step 1/3: Running scrapers …")
    try:
        from src.scraper.scraper_runner import ScraperRunner

        runner = ScraperRunner()
        raw_jobs = runner.run()
        results["scrape_count"] = len(raw_jobs)
        logger.info(
            f"Scraping complete: {len(raw_jobs)} raw jobs collected",
            extra={"count": len(raw_jobs)},
        )
    except Exception as exc:
        error_msg = f"Scraping failed: {exc}"
        logger.error(error_msg)
        results["errors"].append(error_msg)
        raw_jobs = []

    if not raw_jobs:
        from src.data.demo_jobs import generate_demo_jobs

        raw_jobs = generate_demo_jobs(220)
        logger.warning(
            "No rows from live scrapers — loading deterministic demo dataset so the dashboard stays usable.",
            extra={
                "event": "pipeline_fallback_demo",
                "demo_count": len(raw_jobs),
            },
        )
        results["fallback_demo"] = True
    else:
        results["fallback_demo"] = False

    # ------------------------------------------------------------------
    # Step 2: Clean
    # ------------------------------------------------------------------
    logger.info("Step 2/3: Running cleaning pipeline …")
    try:
        from src.cleaning.transform import CleaningPipeline

        pipeline = CleaningPipeline()
        cleaned_df = pipeline.run(raw_jobs)
        results["clean_count"] = len(cleaned_df)
        logger.info(
            f"Cleaning complete: {len(cleaned_df)} clean records",
            extra={"count": len(cleaned_df)},
        )
    except Exception as exc:
        error_msg = f"Cleaning failed: {exc}"
        logger.error(error_msg)
        results["errors"].append(error_msg)
        cleaned_df = None

    # ------------------------------------------------------------------
    # Step 3: Load into database
    # ------------------------------------------------------------------
    if cleaned_df is not None and not cleaned_df.empty:
        logger.info("Step 3/3: Loading data into PostgreSQL …")
        try:
            from src.database.loader import upsert_jobs

            load_result = upsert_jobs(cleaned_df)
            results["load_result"] = load_result
            logger.info(
                f"Database load complete: {load_result}",
                extra=load_result,
            )
        except Exception as exc:
            error_msg = f"Database load failed: {exc}"
            logger.error(error_msg)
            results["errors"].append(error_msg)
    else:
        logger.warning("Skipping database load — no cleaned data available.")

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    elapsed = round(time.time() - start_time, 2)
    results["elapsed_seconds"] = elapsed
    results["completed_at"] = datetime.now(timezone.utc).isoformat()

    status = "SUCCESS" if not results["errors"] else "PARTIAL_FAILURE"
    logger.info(
        f"═══ Pipeline {status} in {elapsed}s ═══",
        extra={
            "pipeline_id": pipeline_id,
            "status": status,
            "elapsed": elapsed,
            "scrape_count": results["scrape_count"],
            "clean_count": results["clean_count"],
            "errors": len(results["errors"]),
        },
    )

    return results


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    logger.info("Running pipeline from CLI …")
    result = run_pipeline()

    if result["errors"]:
        logger.error(f"Pipeline completed with {len(result['errors'])} error(s)")
        for err in result["errors"]:
            logger.error(f"  → {err}")
        sys.exit(1)
    else:
        logger.info("Pipeline completed successfully.")
        sys.exit(0)

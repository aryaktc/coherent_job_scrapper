"""
Source-adapter fetchers for the Hiring Intelligence Platform.

This module implements the **modular source architecture** requirement:
every scraping source is a concrete subclass of ``BaseSourceAdapter``.
New sources can be added by creating a new adapter class — no changes
to the cleaning, database, API, or dashboard layers are required.

Polite-scraping protections
---------------------------
- Randomized user agents  (``fake_useragent``)
- Randomized inter-request delays
- Exponential back-off on failures  (``tenacity``)
- Per-minute request-rate cap
- Graceful degradation when a source blocks requests
"""

from __future__ import annotations

import os
import random
import time
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from fake_useragent import UserAgent
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)

from src.utils.logger import get_logger

load_dotenv()

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Constants & configuration
# ---------------------------------------------------------------------------

TARGET_INDUSTRIES: list[str] = ["AI/ML", "Fintech", "Healthcare", "Cybersecurity"]

# Indeed search query mapping per industry
INDUSTRY_SEARCH_QUERIES: dict[str, list[str]] = {
    "AI/ML": ["artificial intelligence", "machine learning", "deep learning engineer"],
    "Fintech": ["fintech", "financial technology", "payments engineer"],
    "Healthcare": ["healthcare technology", "healthtech", "biotech engineer"],
    "Cybersecurity": ["cybersecurity", "information security", "security engineer"],
}

# Curated Greenhouse company boards per industry (public boards-api JSON).
# Verified fallbacks mixed with sector anchors — 404s are skipped per board.
GREENHOUSE_BOARDS: dict[str, list[str]] = {
    "AI/ML": ["openai", "anthropic", "huggingface", "cohere", "grammarly"],
    "Fintech": ["stripe", "plaid", "brex", "ramp", "robinhood"],
    "Healthcare": ["flatiron", "tempus", "invitae", "veracyte", "allogene"],
    "Cybersecurity": ["crowdstrike", "sentinelone", "snyk", "lacework", "rapid7"],
}

# Scraping settings
MAX_REQUESTS_PER_MINUTE = int(os.getenv("MAX_REQUESTS_PER_MINUTE", "10"))
MIN_REQUEST_DELAY = float(os.getenv("MIN_REQUEST_DELAY", "2"))
MAX_REQUEST_DELAY = float(os.getenv("MAX_REQUEST_DELAY", "5"))
MAX_PAGES_PER_QUERY = 3  # Limit pagination depth per search term
REQUEST_TIMEOUT = 15  # seconds

# User agent rotation
_ua = UserAgent(fallback="Mozilla/5.0 (Windows NT 10.0; Win64; x64)")


# ---------------------------------------------------------------------------
# Rate limiter
# ---------------------------------------------------------------------------

class _RateLimiter:
    """Simple sliding-window rate limiter (requests per minute)."""

    def __init__(self, max_rpm: int) -> None:
        self.max_rpm = max_rpm
        self._timestamps: list[float] = []

    def wait_if_needed(self) -> None:
        """Block until a request slot is available."""
        now = time.time()
        # Prune timestamps older than 60 s
        self._timestamps = [t for t in self._timestamps if now - t < 60]
        if len(self._timestamps) >= self.max_rpm:
            sleep_time = 60 - (now - self._timestamps[0])
            if sleep_time > 0:
                logger.info(
                    f"Rate limit reached. Sleeping {sleep_time:.1f}s",
                    extra={"max_rpm": self.max_rpm},
                )
                time.sleep(sleep_time)
        self._timestamps.append(time.time())


_rate_limiter = _RateLimiter(MAX_REQUESTS_PER_MINUTE)


# ---------------------------------------------------------------------------
# Abstract base adapter
# ---------------------------------------------------------------------------

class BaseSourceAdapter(ABC):
    """
    Abstract interface for job-source adapters.

    Every new scraping source must subclass this and implement:
    - ``fetch_jobs()`` → return raw job dicts
    - ``get_source_name()`` → return platform identifier
    """

    @abstractmethod
    def fetch_jobs(self, industry: str, **kwargs: Any) -> list[dict[str, Any]]:
        """
        Fetch raw job data for a given industry.

        Parameters
        ----------
        industry : str
            One of the target industries.

        Returns
        -------
        list[dict]
            List of raw job dictionaries.
        """
        ...

    @abstractmethod
    def get_source_name(self) -> str:
        """Return a human-readable identifier for this source platform."""
        ...

    def fetch_all_industries(self) -> list[dict[str, Any]]:
        """Convenience: fetch jobs across all target industries."""
        all_jobs: list[dict[str, Any]] = []
        for industry in TARGET_INDUSTRIES:
            try:
                jobs = self.fetch_jobs(industry)
                all_jobs.extend(jobs)
                logger.info(
                    f"[{self.get_source_name()}] Fetched {len(jobs)} jobs for {industry}"
                )
            except Exception as exc:
                logger.error(
                    f"[{self.get_source_name()}] Failed to fetch {industry}: {exc}",
                    extra={"industry": industry},
                )
        return all_jobs


# ---------------------------------------------------------------------------
# Polite request helper
# ---------------------------------------------------------------------------

def _polite_delay() -> None:
    """Sleep for a randomized interval between configured min/max."""
    delay = random.uniform(MIN_REQUEST_DELAY, MAX_REQUEST_DELAY)
    time.sleep(delay)


def _get_random_headers() -> dict[str, str]:
    """Return browser-like headers with a randomized user-agent."""
    ua = _ua.random
    return {
        "User-Agent": ua,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Referer": "https://www.indeed.com/",
        "Cache-Control": "max-age=0",
    }


# ---------------------------------------------------------------------------
# Indeed adapter
# ---------------------------------------------------------------------------

class IndeedAdapter(BaseSourceAdapter):
    """
    Scrapes job listings from Indeed search results.

    Implements polite-scraping protections:
    - Randomized user agents
    - Random request delays (2-5 s default)
    - Exponential back-off via tenacity
    - Per-minute request-rate cap
    - Graceful degradation if Indeed blocks requests
    """

    def __init__(self) -> None:
        self.base_url = os.getenv("SCRAPE_BASE_URL", "https://www.indeed.com")

    def get_source_name(self) -> str:
        return "indeed"

    def fetch_jobs(self, industry: str, **kwargs: Any) -> list[dict[str, Any]]:
        """Fetch Indeed jobs for a single industry."""
        queries = INDUSTRY_SEARCH_QUERIES.get(industry, [industry])
        all_jobs: list[dict[str, Any]] = []

        for query in queries:
            try:
                jobs = self._search_query(query, industry)
                all_jobs.extend(jobs)
            except Exception as exc:
                logger.error(
                    f"Indeed search failed for query '{query}': {exc}",
                    extra={"industry": industry, "query": query},
                )
        return all_jobs

    def _search_query(self, query: str, industry: str) -> list[dict[str, Any]]:
        """Run a paginated Indeed search for a single query term."""
        jobs: list[dict[str, Any]] = []

        for page in range(MAX_PAGES_PER_QUERY):
            start = page * 10
            try:
                html = self._fetch_page(query, start)
                if html is None:
                    logger.warning(
                        f"Indeed returned empty page for '{query}' page {page}. Stopping."
                    )
                    break
                page_jobs = self._parse_search_results(html, industry)
                if not page_jobs:
                    break
                jobs.extend(page_jobs)
            except Exception as exc:
                logger.error(
                    f"Indeed pagination error: page={page}, query='{query}': {exc}"
                )
                break  # Graceful degradation: stop paginating on error

        return jobs

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=4, max=30),
        retry=retry_if_exception_type((requests.RequestException, ConnectionError)),
        before_sleep=before_sleep_log(logger, "WARNING"),
        reraise=True,
    )
    def _fetch_page(self, query: str, start: int = 0) -> str | None:
        """
        Fetch a single Indeed search-results page with polite protections.

        Returns raw HTML or None if blocked/empty.
        """
        _rate_limiter.wait_if_needed()
        _polite_delay()

        params = {"q": query, "start": str(start)}
        url = f"{self.base_url}/jobs"

        logger.info(
            f"Fetching Indeed page: query='{query}', start={start}",
            extra={"url": url},
        )

        response = requests.get(
            url,
            params=params,
            headers=_get_random_headers(),
            timeout=REQUEST_TIMEOUT,
        )

        if response.status_code == 403:
            logger.warning(
                "Indeed returned 403 — likely rate-limited / blocked.",
                extra={
                    "event": "indeed_blocked",
                    "status_code": 403,
                    "query": query,
                    "start": start,
                },
            )
            return None

        if response.status_code == 429:
            logger.warning(
                "Indeed returned 429 — too many requests.",
                extra={
                    "event": "indeed_rate_limit",
                    "status_code": 429,
                    "query": query,
                    "start": start,
                },
            )
            return None

        response.raise_for_status()
        logger.info(
            "Indeed page fetched",
            extra={
                "event": "indeed_page_ok",
                "bytes": len(response.content),
                "query": query,
                "start": start,
            },
        )
        return response.text

    def _parse_search_results(
        self, html: str, industry: str
    ) -> list[dict[str, Any]]:
        """Parse Indeed search-results HTML into job dicts."""
        from src.scraper.parser import IndeedParser

        parser = IndeedParser()
        return parser.parse(html, industry)


# ---------------------------------------------------------------------------
# Greenhouse adapter
# ---------------------------------------------------------------------------

class GreenhouseAdapter(BaseSourceAdapter):
    """
    Fetches jobs from Greenhouse public board APIs.

    Greenhouse exposes structured JSON at:
        https://boards-api.greenhouse.io/v1/boards/{board}/jobs

    This is significantly more reliable than HTML scraping.
    """

    API_BASE = "https://boards-api.greenhouse.io/v1/boards"

    def get_source_name(self) -> str:
        return "greenhouse"

    def fetch_jobs(self, industry: str, **kwargs: Any) -> list[dict[str, Any]]:
        """Fetch Greenhouse jobs for a single industry."""
        boards = GREENHOUSE_BOARDS.get(industry, [])
        all_jobs: list[dict[str, Any]] = []

        for board in boards:
            try:
                jobs = self._fetch_board(board, industry)
                all_jobs.extend(jobs)
            except Exception as exc:
                logger.error(
                    f"Greenhouse fetch failed for board '{board}': {exc}",
                    extra={"industry": industry, "board": board},
                )
        return all_jobs

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=15),
        retry=retry_if_exception_type((requests.RequestException, ConnectionError)),
        before_sleep=before_sleep_log(logger, "WARNING"),
        reraise=True,
    )
    def _fetch_board(self, board: str, industry: str) -> list[dict[str, Any]]:
        """Fetch all jobs from a single Greenhouse board."""
        _rate_limiter.wait_if_needed()
        _polite_delay()

        url = f"{self.API_BASE}/{board}/jobs"
        logger.info(
            f"Fetching Greenhouse board: {board}",
            extra={"url": url, "industry": industry},
        )

        response = requests.get(
            url,
            params={"content": "true"},  # Include job descriptions
            headers={
                "Accept": "application/json",
                "User-Agent": _ua.random,
                "Accept-Language": "en-US,en;q=0.9",
            },
            timeout=REQUEST_TIMEOUT,
        )

        if response.status_code == 404:
            logger.warning(f"Greenhouse board '{board}' not found (404). Skipping.")
            return []

        response.raise_for_status()
        data = response.json()

        from src.scraper.parser import GreenhouseParser

        parser = GreenhouseParser()
        return parser.parse(data, industry, board)

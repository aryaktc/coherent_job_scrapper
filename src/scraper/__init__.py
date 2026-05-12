"""
Scraper package for the Hiring Intelligence Platform.

Provides a modular source-adapter architecture so new job sources
can be added without touching the cleaning, database, API, or
dashboard layers.

Architecture
------------
- ``BaseSourceAdapter`` : Abstract interface all scrapers must implement.
- ``IndeedAdapter``     : Adapter for Indeed job listings.
- ``GreenhouseAdapter`` : Adapter for Greenhouse public job board APIs.
- ``ScraperRunner``     : Orchestrator that runs all registered adapters.
"""

from src.scraper.fetcher import BaseSourceAdapter, IndeedAdapter, GreenhouseAdapter
from src.scraper.scraper_runner import ScraperRunner

__all__ = [
    "BaseSourceAdapter",
    "IndeedAdapter",
    "GreenhouseAdapter",
    "ScraperRunner",
]

"""
Parsers for raw scraper output.

Each parser transforms source-specific raw data (HTML or JSON) into
a normalized list of job dictionaries that the cleaning pipeline can process.

The parsers are intentionally decoupled from fetchers so they can be
unit-tested with static fixtures.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from bs4 import BeautifulSoup

from src.utils.logger import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Skill keywords to detect
# ---------------------------------------------------------------------------

SKILL_KEYWORDS: list[str] = [
    "python",
    "sql",
    "aws",
    "gcp",
    "azure",
    "langchain",
    "tensorflow",
    "react",
    "node.js",
    "docker",
    "kubernetes",
    "spark",
    "pytorch",
    "java",
    "javascript",
    "typescript",
    "go",
    "rust",
    "c++",
    "scala",
    "kafka",
    "airflow",
    "snowflake",
    "databricks",
    "tableau",
    "power bi",
    "excel",
    "r",
    "matlab",
    "scikit-learn",
    "pandas",
    "numpy",
    "linux",
    "git",
    "ci/cd",
    "terraform",
    "ansible",
    "jenkins",
    "graphql",
    "rest api",
    "microservices",
    "agile",
    "scrum",
]


def extract_skills(text: str) -> list[str]:
    """
    Extract skills from a text blob using keyword matching.

    Parameters
    ----------
    text : str
        Job description, title, or any text to scan.

    Returns
    -------
    list[str]
        Deduplicated list of detected skill keywords (lowercase).
    """
    if not text:
        return []

    text_lower = text.lower()
    found: list[str] = []

    for skill in SKILL_KEYWORDS:
        # Use word-boundary regex for short keywords to avoid false positives
        if len(skill) <= 2:
            pattern = rf"\b{re.escape(skill)}\b"
            if re.search(pattern, text_lower):
                found.append(skill)
        else:
            if skill in text_lower:
                found.append(skill)

    return sorted(set(found))


# ---------------------------------------------------------------------------
# Indeed parser
# ---------------------------------------------------------------------------

class IndeedParser:
    """
    Parses Indeed search-results HTML into structured job dictionaries.

    Indeed frequently changes its HTML structure. This parser attempts
    multiple CSS selectors and degrades gracefully if elements are missing.
    """

    def parse(self, html: str, industry: str) -> list[dict[str, Any]]:
        """
        Parse a single Indeed search-results page.

        Parameters
        ----------
        html : str
            Raw HTML from an Indeed search-results page.
        industry : str
            Industry label to tag each job with.

        Returns
        -------
        list[dict]
            List of job dictionaries.
        """
        soup = BeautifulSoup(html, "lxml")
        jobs: list[dict[str, Any]] = []

        # Indeed layout variants (desktop / mosaic / mobile)
        job_cards = (
            soup.select("div.job_seen_beacon")
            or soup.select("div.slider_container div.job_seen_beacon")
            or soup.select("div[data-testid='slider_container'] div.job_seen_beacon")
            or soup.select("td.resultContent")
            or soup.select("div.resultContent")
            or soup.select("li.css-5lfssm")  # mosaic list item
            or soup.select("div.jobsearch-ResultsList > div")
            or soup.select("ul.jobsearch-ResultsList > li")
        )

        if not job_cards:
            logger.warning(
                "No job cards found in Indeed HTML. Structure may have changed.",
                extra={"event": "indeed_parse_no_cards", "html_sample_len": len(html)},
            )
            return []

        for card in job_cards:
            try:
                job = self._parse_card(card, industry)
                if job and job.get("job_url"):
                    jobs.append(job)
            except Exception as exc:
                logger.warning(f"Failed to parse Indeed job card: {exc}")
                continue  # Never let one bad card crash the pipeline

        logger.info(
            f"Parsed {len(jobs)} jobs from Indeed HTML",
            extra={
                "event": "indeed_parse_complete",
                "cards_seen": len(job_cards),
                "jobs_valid": len(jobs),
            },
        )
        return jobs

    def _parse_card(self, card: BeautifulSoup, industry: str) -> dict[str, Any] | None:
        """Extract fields from a single Indeed job card."""
        # --- Title ---
        title_el = (
            card.select_one("h2.jobTitle a") or
            card.select_one("a[data-jk]") or
            card.select_one("h2 a")
        )
        title = title_el.get_text(strip=True) if title_el else None
        if not title:
            return None

        # --- Job URL ---
        job_url = None
        if title_el and title_el.get("href"):
            href = title_el["href"]
            job_url = href if href.startswith("http") else f"https://www.indeed.com{href}"

        # --- Company ---
        company_el = (
            card.select_one("span[data-testid='company-name']") or
            card.select_one("span.companyName") or
            card.select_one("span.company")
        )
        company = company_el.get_text(strip=True) if company_el else None

        # --- Location ---
        location_el = (
            card.select_one("div[data-testid='text-location']") or
            card.select_one("div.companyLocation") or
            card.select_one("span.location")
        )
        location = location_el.get_text(strip=True) if location_el else None

        # --- Salary ---
        salary_el = (
            card.select_one("div.salary-snippet-container") or
            card.select_one("span.salary-snippet") or
            card.select_one("div[class*='salary']")
        )
        salary_text = salary_el.get_text(strip=True) if salary_el else None

        # --- Description snippet ---
        desc_el = card.select_one("div.job-snippet") or card.select_one("table td.snip")
        description = desc_el.get_text(strip=True) if desc_el else ""

        # --- Date ---
        date_el = card.select_one("span.date") or card.select_one("span[class*='date']")
        posted_text = date_el.get_text(strip=True) if date_el else None

        # --- Skills extraction ---
        full_text = f"{title} {description}"
        skills = extract_skills(full_text)

        return {
            "title": title,
            "company": company,
            "industry": industry,
            "location": location,
            "salary_text": salary_text,
            "skills": skills,
            "source": job_url,
            "source_platform": "indeed",
            "job_url": job_url,
            "posted_at": None,  # Will be parsed in cleaning
            "scraped_at": datetime.now(timezone.utc).isoformat(),
            "description": description,
        }


# ---------------------------------------------------------------------------
# Greenhouse parser
# ---------------------------------------------------------------------------

class GreenhouseParser:
    """
    Parses Greenhouse public board API JSON responses.

    Greenhouse returns well-structured JSON, making this significantly
    more reliable than HTML scraping.
    """

    def parse(
        self,
        data: dict[str, Any],
        industry: str,
        board: str,
    ) -> list[dict[str, Any]]:
        """
        Parse Greenhouse API response.

        Parameters
        ----------
        data : dict
            JSON response from ``/v1/boards/{board}/jobs?content=true``.
        industry : str
            Industry label.
        board : str
            Greenhouse board identifier (company slug).

        Returns
        -------
        list[dict]
        """
        jobs_data = data.get("jobs", [])
        jobs: list[dict[str, Any]] = []

        for item in jobs_data:
            try:
                job = self._parse_item(item, industry, board)
                if job:
                    jobs.append(job)
            except Exception as exc:
                logger.warning(
                    f"Failed to parse Greenhouse job from '{board}': {exc}"
                )
                continue

        logger.info(f"Parsed {len(jobs)} jobs from Greenhouse board '{board}'")
        return jobs

    def _parse_item(
        self,
        item: dict[str, Any],
        industry: str,
        board: str,
    ) -> dict[str, Any] | None:
        """Extract fields from a single Greenhouse job JSON object."""
        title = item.get("title")
        if not title:
            return None

        job_id = item.get("id")
        job_url = item.get("absolute_url") or \
                  f"https://boards.greenhouse.io/{board}/jobs/{job_id}"

        # --- Location ---
        location_obj = item.get("location", {})
        location = location_obj.get("name") if isinstance(location_obj, dict) else None

        # --- Company (board name as fallback) ---
        company = board.replace("-", " ").title()

        # --- Description → skills ---
        content = item.get("content", "")
        # Strip HTML tags from Greenhouse content
        if content:
            soup = BeautifulSoup(content, "lxml")
            description = soup.get_text(separator=" ", strip=True)
        else:
            description = ""

        full_text = f"{title} {description}"
        skills = extract_skills(full_text)

        # --- Posted date ---
        updated_at = item.get("updated_at")
        posted_at = None
        if updated_at:
            try:
                posted_at = datetime.fromisoformat(
                    updated_at.replace("Z", "+00:00")
                ).isoformat()
            except (ValueError, AttributeError):
                pass

        return {
            "title": title,
            "company": company,
            "industry": industry,
            "location": location,
            "salary_text": None,  # Greenhouse rarely includes salary
            "skills": skills,
            "source": job_url,
            "source_platform": "greenhouse",
            "job_url": job_url,
            "posted_at": posted_at,
            "scraped_at": datetime.now(timezone.utc).isoformat(),
            "description": description[:500] if description else None,
        }

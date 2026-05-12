"""
Data cleaning and normalization pipeline.

Transforms raw scraped job data into clean, standardized records ready
for database insertion.

Pipeline steps
--------------
1. Title normalization   → canonical job titles
2. Location normalization → canonical city names
3. Salary parsing         → (salary_min, salary_max) integers
4. Text cleaning          → lowercase skills, trim whitespace
5. Deduplication          → unique on ``job_url``
6. Timestamp coercion    → ``posted_at`` / ``scraped_at`` as UTC datetimes
7. Export                 → timestamped CSV to ``data/processed/``
"""

from __future__ import annotations

import re
from datetime import datetime, timezone, date
from pathlib import Path
from typing import Any

import pandas as pd

from src.utils.logger import get_logger

logger = get_logger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_PROCESSED_DIR = _PROJECT_ROOT / "data" / "processed"


# ═══════════════════════════════════════════════════════════════════════════
# NORMALIZATION MAPPINGS
# ═══════════════════════════════════════════════════════════════════════════

# ---------------------------------------------------------------------------
# Title normalization
# ---------------------------------------------------------------------------

_TITLE_PATTERNS: list[tuple[str, str]] = [
    # Software Engineering variants
    (r"\b(sr\.?|senior|lead|principal|staff)\s+", ""),
    (r"\b(jr\.?|junior|associate|entry[- ]level)\s+", ""),
    (r"\b(swe|software dev|software development engineer)\b", "software engineer"),
    (r"\bsoftware engineer\s*(i{1,3}|iv|[1-4]|ii|iii)\b", "software engineer"),
    (r"\bsr\b", ""),
    # Data Science variants
    (r"\b(data scientist|data science)\s*(i{1,3}|iv|[1-4])?\b", "data scientist"),
    (r"\bdata analyst\s*(i{1,3}|iv|[1-4])?\b", "data analyst"),
    (r"\bdata engineer\s*(i{1,3}|iv|[1-4])?\b", "data engineer"),
    # ML variants
    (r"\b(ml engineer|machine learning engineer)\s*(i{1,3}|iv|[1-4])?\b", "machine learning engineer"),
    (r"\b(ai engineer|artificial intelligence engineer)\b", "ai engineer"),
    # DevOps / SRE
    (r"\b(devops engineer|dev ops|site reliability engineer|sre)\b", "devops engineer"),
    (r"\bplatform engineer\b", "platform engineer"),
    # Product / Design
    (r"\bproduct manager\s*(i{1,3}|iv|[1-4])?\b", "product manager"),
    (r"\b(ux designer|ui designer|ui/ux designer|product designer)\b", "product designer"),
    # Cybersecurity
    (r"\b(security engineer|infosec engineer|information security engineer)\b", "security engineer"),
    (r"\b(security analyst|soc analyst|cybersecurity analyst)\b", "security analyst"),
    # Healthcare
    (r"\bclinical data\b", "clinical data"),
    (r"\bbioinformatics\b", "bioinformatics"),
]

# ---------------------------------------------------------------------------
# Location normalization
# ---------------------------------------------------------------------------

_LOCATION_MAP: dict[str, str] = {
    # India
    "bengaluru": "Bangalore",
    "bangalore karnataka": "Bangalore",
    "blr": "Bangalore",
    "bangalore, karnataka": "Bangalore",
    "bangalore, india": "Bangalore",
    "mumbai, maharashtra": "Mumbai",
    "new delhi": "Delhi",
    "delhi, india": "Delhi",
    "gurgaon": "Gurugram",
    "gurugram, haryana": "Gurugram",
    "noida": "Noida",
    "hyderabad": "Hyderabad",
    "hyderabad, telangana": "Hyderabad",
    "chennai": "Chennai",
    "pune": "Pune",
    "pune, maharashtra": "Pune",
    "kolkata": "Kolkata",
    # US
    "nyc": "New York",
    "new york, ny": "New York",
    "new york city": "New York",
    "manhattan, ny": "New York",
    "sf": "San Francisco",
    "san francisco, ca": "San Francisco",
    "san francisco bay area": "San Francisco",
    "la": "Los Angeles",
    "los angeles, ca": "Los Angeles",
    "seattle, wa": "Seattle",
    "austin, tx": "Austin",
    "chicago, il": "Chicago",
    "boston, ma": "Boston",
    "denver, co": "Denver",
    "washington, dc": "Washington DC",
    "dc": "Washington DC",
    "atlanta, ga": "Atlanta",
    "miami, fl": "Miami",
    "dallas, tx": "Dallas",
    # UK
    "london, uk": "London",
    "london, england": "London",
    # Remote
    "remote": "Remote",
    "work from home": "Remote",
    "anywhere": "Remote",
    "remote - us": "Remote",
    "remote - india": "Remote",
}


# ═══════════════════════════════════════════════════════════════════════════
# CLEANING PIPELINE
# ═══════════════════════════════════════════════════════════════════════════

class CleaningPipeline:
    """
    pandas-based cleaning pipeline for raw job data.

    Usage::

        pipeline = CleaningPipeline()
        cleaned_df = pipeline.run(raw_jobs_list)
    """

    def run(self, raw_jobs: list[dict[str, Any]]) -> pd.DataFrame:
        """
        Execute the full cleaning pipeline.

        Parameters
        ----------
        raw_jobs : list[dict]
            Raw job dictionaries from the scraper.

        Returns
        -------
        pd.DataFrame
            Cleaned, deduplicated DataFrame ready for DB loading.
        """
        if not raw_jobs:
            logger.warning("No raw jobs to clean.")
            return pd.DataFrame()

        logger.info(f"Starting cleaning pipeline with {len(raw_jobs)} raw records")

        df = pd.DataFrame(raw_jobs)

        # Step 1: Normalize titles
        df = self._normalize_titles(df)

        # Step 2: Normalize locations
        df = self._normalize_locations(df)

        # Step 3: Parse salaries
        df = self._parse_salaries(df)

        # Step 4: Clean text fields
        df = self._clean_text(df)

        # Step 5: Deduplicate
        df = self._deduplicate(df)

        # Step 6: Parse timestamps for DB insertion
        df = self._coerce_datetimes(df)

        # Step 7: Final column selection & ordering
        df = self._select_columns(df)

        logger.info(
            f"Cleaning complete: {len(df)} clean records",
            extra={"output_count": len(df)},
        )

        # Save processed snapshot
        self._save_processed(df)

        return df

    # ------------------------------------------------------------------
    # Step 1: Title normalization
    # ------------------------------------------------------------------

    def _normalize_titles(self, df: pd.DataFrame) -> pd.DataFrame:
        """Map variant job titles to canonical forms."""
        logger.info("Normalizing job titles …")

        def _normalize(title: str | None) -> str | None:
            if not title:
                return None
            normalized = title.lower().strip()
            # Remove extra whitespace
            normalized = re.sub(r"\s+", " ", normalized)
            # Apply pattern replacements
            for pattern, replacement in _TITLE_PATTERNS:
                normalized = re.sub(pattern, replacement, normalized, flags=re.IGNORECASE)
            return normalized.strip().title()

        df["normalized_title"] = df["title"].apply(_normalize)
        return df

    # ------------------------------------------------------------------
    # Step 2: Location normalization
    # ------------------------------------------------------------------

    def _normalize_locations(self, df: pd.DataFrame) -> pd.DataFrame:
        """Map location variants to canonical city names."""
        logger.info("Normalizing locations …")

        def _normalize(location: str | None) -> str | None:
            if not location:
                return None
            loc_lower = location.lower().strip()
            loc_lower = re.sub(r"\s+", " ", loc_lower)

            # Direct lookup
            if loc_lower in _LOCATION_MAP:
                return _LOCATION_MAP[loc_lower]

            # Partial match (check if any key is contained in the location)
            for key, canonical in _LOCATION_MAP.items():
                if key in loc_lower:
                    return canonical

            # Return cleaned original if no mapping found
            return location.strip().title()

        df["normalized_location"] = df["location"].apply(_normalize)
        return df

    # ------------------------------------------------------------------
    # Step 3: Salary parsing
    # ------------------------------------------------------------------

    def _parse_salaries(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Parse salary strings into (salary_min, salary_max) integers.

        Handles formats:
        - ₹12L - ₹18L → (1200000, 1800000)
        - $120K - $150K → (120000, 150000)
        - $120,000 - $150,000 → (120000, 150000)
        - Rs 12,00,000 - Rs 18,00,000 → (1200000, 1800000)
        """
        logger.info("Parsing salary fields …")

        if "salary_text" not in df.columns:
            df["salary_min"] = None
            df["salary_max"] = None
            return df

        salary_parsed = df["salary_text"].apply(self._parse_salary_string)
        df["salary_min"] = salary_parsed.apply(lambda x: x[0] if x else None)
        df["salary_max"] = salary_parsed.apply(lambda x: x[1] if x else None)

        return df

    @staticmethod
    def _parse_salary_string(text: str | None) -> tuple[int, int] | None:
        """Parse a single salary string into (min, max) integers."""
        if not text:
            return None

        text = text.strip()

        # --- ₹ Lakh format: ₹12L - ₹18L ---
        lakh_pattern = r"₹?\s*(\d+(?:\.\d+)?)\s*L(?:PA|akhs?)?\s*[-–to]+\s*₹?\s*(\d+(?:\.\d+)?)\s*L"
        match = re.search(lakh_pattern, text, re.IGNORECASE)
        if match:
            return (
                int(float(match.group(1)) * 100_000),
                int(float(match.group(2)) * 100_000),
            )

        # --- Single lakh: ₹15L ---
        single_lakh = r"₹?\s*(\d+(?:\.\d+)?)\s*L(?:PA|akhs?)?"
        match = re.search(single_lakh, text, re.IGNORECASE)
        if match:
            val = int(float(match.group(1)) * 100_000)
            return (val, val)

        # --- $K format: $120K - $150K ---
        k_pattern = r"\$?\s*(\d+(?:\.\d+)?)\s*[Kk]\s*[-–to]+\s*\$?\s*(\d+(?:\.\d+)?)\s*[Kk]"
        match = re.search(k_pattern, text)
        if match:
            return (
                int(float(match.group(1)) * 1_000),
                int(float(match.group(2)) * 1_000),
            )

        # --- Full numeric: $120,000 - $150,000 ---
        full_pattern = r"\$?\s*([\d,]+)\s*[-–to]+\s*\$?\s*([\d,]+)"
        match = re.search(full_pattern, text)
        if match:
            min_val = int(match.group(1).replace(",", ""))
            max_val = int(match.group(2).replace(",", ""))
            # Sanity check: skip if values are too small (likely hourly rates)
            if min_val >= 10_000:
                return (min_val, max_val)

        return None

    # ------------------------------------------------------------------
    # Step 4: Text cleaning
    # ------------------------------------------------------------------

    def _clean_text(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lowercase skills, trim whitespace, remove duplicate spaces."""
        logger.info("Cleaning text fields …")

        # Clean skills arrays
        if "skills" in df.columns:
            df["skills"] = df["skills"].apply(
                lambda x: [s.lower().strip() for s in x] if isinstance(x, list) else []
            )

        # Trim string columns
        str_columns = ["title", "company", "location", "source", "job_url"]
        for col in str_columns:
            if col in df.columns:
                df[col] = df[col].apply(
                    lambda x: re.sub(r"\s+", " ", str(x).strip()) if pd.notna(x) else None
                )

        return df

    # ------------------------------------------------------------------
    # Step 5: Deduplication
    # ------------------------------------------------------------------

    def _deduplicate(self, df: pd.DataFrame) -> pd.DataFrame:
        """Deduplicate on job_url, keeping the first occurrence."""
        before = len(df)
        df = df.drop_duplicates(subset=["job_url"], keep="first")
        # Also drop rows without a job_url
        df = df.dropna(subset=["job_url"])
        after = len(df)

        if before != after:
            logger.info(
                f"Deduplication removed {before - after} records",
                extra={"before": before, "after": after},
            )
        return df

    # ------------------------------------------------------------------
    # Step 6: Timestamp coercion
    # ------------------------------------------------------------------

    def _coerce_datetimes(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize ``posted_at`` / ``scraped_at`` to timezone-aware datetimes."""

        def _parse_one(value: Any) -> datetime | None:
            if value is None or (isinstance(value, float) and pd.isna(value)):
                return None
            if isinstance(value, datetime):
                if value.tzinfo is None:
                    return value.replace(tzinfo=timezone.utc)
                return value.astimezone(timezone.utc)
            if isinstance(value, date) and not isinstance(value, datetime):
                return datetime(value.year, value.month, value.day, tzinfo=timezone.utc)
            if isinstance(value, str):
                try:
                    normalized = value.replace("Z", "+00:00")
                    dt = datetime.fromisoformat(normalized)
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                    else:
                        dt = dt.astimezone(timezone.utc)
                    return dt
                except ValueError:
                    return None
            return None

        logger.info("Coercing timestamps …")
        for col in ("posted_at", "scraped_at"):
            if col in df.columns:
                df[col] = df[col].apply(_parse_one)

        if "scraped_at" in df.columns:
            fallback = datetime.now(timezone.utc)
            df["scraped_at"] = df["scraped_at"].apply(
                lambda x: x if x is not None else fallback
            )

        return df

    # ------------------------------------------------------------------
    # Step 7: Column selection
    # ------------------------------------------------------------------

    def _select_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Select and order columns for DB insertion."""
        target_columns = [
            "title",
            "normalized_title",
            "company",
            "industry",
            "location",
            "normalized_location",
            "salary_min",
            "salary_max",
            "skills",
            "source",
            "source_platform",
            "job_url",
            "posted_at",
            "scraped_at",
        ]

        # Only keep columns that exist
        available = [c for c in target_columns if c in df.columns]
        return df[available].reset_index(drop=True)

    # ------------------------------------------------------------------
    # Save processed data
    # ------------------------------------------------------------------

    def _save_processed(self, df: pd.DataFrame) -> None:
        """Save cleaned data as timestamped CSV."""
        _PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now(timezone.utc).strftime("%Y_%m_%d")
        filepath = _PROCESSED_DIR / f"jobs_cleaned_{timestamp}.csv"

        df.to_csv(filepath, index=False)
        logger.info(
            f"Processed data saved: {filepath}",
            extra={"filepath": str(filepath), "record_count": len(df)},
        )

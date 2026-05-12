"""
Deterministic fallback job listings for demos when live scraping returns nothing.

Produces raw-shaped dicts compatible with ``CleaningPipeline``.
"""

from __future__ import annotations

import hashlib
import random
from datetime import datetime, timedelta, timezone

INDUSTRIES = ["AI/ML", "Fintech", "Healthcare", "Cybersecurity"]

COMPANIES: dict[str, list[str]] = {
    "AI/ML": ["Nebula AI", "Tensor Grove", "Lattice Labs", "Prometheus ML", "Signal Forge"],
    "Fintech": ["Harbor Payments", "Ledger North", "Atlas Capital Tech", "Meridian FX", "Vault Rails"],
    "Healthcare": ["Helix Bioinformatics", "PulseHealth Systems", "Veridian Clinical", "Cartograph Genomics", "BridgeCare"],
    "Cybersecurity": ["IronGate Security", "Ciphermesh", "NorthStar SOC", "PhantomShield", "BlueTeam Ops"],
}

LOCATIONS = [
    "San Francisco, CA",
    "New York, NY",
    "Seattle, WA",
    "Austin, TX",
    "Boston, MA",
    "London, UK",
    "Bangalore, Karnataka",
    "Singapore",
    "Remote",
    "Chicago, IL",
    "Toronto, ON",
    "Berlin, Germany",
]

TITLE_PREFIXES = ["Senior", "Staff", "Lead", "Principal", "", "Junior"]
TITLE_CORES = [
    "Software Engineer",
    "Machine Learning Engineer",
    "Data Engineer",
    "Security Engineer",
    "Backend Engineer",
    "Platform Engineer",
    "DevOps Engineer",
    "Product Manager",
    "Data Scientist",
    "Solutions Architect",
]

SKILL_POOL = [
    "python",
    "sql",
    "aws",
    "gcp",
    "azure",
    "kubernetes",
    "docker",
    "react",
    "tensorflow",
    "pytorch",
    "kafka",
    "snowflake",
    "rust",
    "go",
    "typescript",
]

SALARY_SNIPPETS = [
    "$130K - $175K a year",
    "$160K - $210K a year",
    "$110K - $145K a year",
    "₹22L - ₹32L a year",
    "₹18L - ₹26L a year",
    "$95K - $125K a year",
    None,
]


def generate_demo_jobs(count: int = 220, seed: str = "hiring-intelligence-demo") -> list[dict]:
    """
    Build *count* synthetic raw job dicts (pre-cleaning).

    Deterministic per (*count*, *seed*) via hashed RNG.
    """
    if count < 1:
        return []

    h = hashlib.sha256(seed.encode()).digest()
    rng = random.Random(int.from_bytes(h[:8], "big"))

    jobs: list[dict] = []
    now = datetime.now(timezone.utc)

    for i in range(count):
        industry = rng.choice(INDUSTRIES)
        company = rng.choice(COMPANIES[industry])
        loc = rng.choice(LOCATIONS)
        prefix = rng.choice(TITLE_PREFIXES)
        core = rng.choice(TITLE_CORES)
        title = f"{prefix} {core}".strip()
        skills = sorted({rng.choice(SKILL_POOL) for _ in range(rng.randint(2, 6))})

        posted = now - timedelta(days=rng.randint(0, 45), hours=rng.randint(0, 23))

        slug = f"{company.lower().replace(' ', '-')}-{i}-{rng.randint(1_000_000, 9_999_999)}"
        job_url = f"https://demo.hiring-intelligence.local/jobs/{slug}"

        jobs.append(
            {
                "title": title,
                "company": company,
                "industry": industry,
                "location": loc,
                "salary_text": rng.choice(SALARY_SNIPPETS),
                "skills": skills,
                "source": job_url,
                "source_platform": rng.choice(["demo_seed", "greenhouse"]),
                "job_url": job_url,
                "posted_at": posted.isoformat(),
                "scraped_at": now.isoformat(),
                "description": (
                    f"{title} at {company}. Stack includes {', '.join(skills[:5])}. "
                    f"Collaborate across {industry} teams."
                ),
            }
        )

    return jobs

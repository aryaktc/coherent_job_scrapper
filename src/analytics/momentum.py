"""
Hiring Momentum Score™ calculation.

Formula:
    momentum = (job_growth_rate × 0.4) + (company_growth × 0.3) + (skill_growth × 0.3)

Normalized to 0–100 with labels:
    85–100: Exploding
    65–84:  Accelerating
    40–64:  Stable
    20–39:  Cooling
    0–19:   Declining
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, case, text
from sqlalchemy.orm import Session

from src.database.models import Job
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _count_unique_skills(db: Session, industry: str | None, start, end=None) -> int:
    """Count unique skills using raw SQL to avoid PG set-returning function limitation."""
    where_parts = ["skills IS NOT NULL", "created_at >= :start"]
    params: dict = {"start": start}

    if end:
        where_parts.append("created_at < :end")
        params["end"] = end
    if industry:
        where_parts.append("industry = :industry")
        params["industry"] = industry

    where = " AND ".join(where_parts)
    sql = text(f"""
        SELECT COUNT(DISTINCT skill) FROM (
            SELECT jsonb_array_elements_text(skills::jsonb) AS skill
            FROM jobs
            WHERE {where}
        ) sub
    """)
    result = db.execute(sql, params).scalar()
    return result or 0


def calculate_momentum(db: Session, industry: str | None = None, days: int = 14) -> dict:
    """
    Calculate the Hiring Momentum Score™ for a specific industry or overall.

    Returns dict with score (0–100), label, and component breakdown.
    """
    now = datetime.now(timezone.utc)
    recent_start = now - timedelta(days=days)
    prev_start = now - timedelta(days=days * 2)

    base = db.query(Job)
    if industry:
        base = base.filter(Job.industry == industry)

    # Job growth rate
    recent_jobs = base.filter(Job.created_at >= recent_start).with_entities(func.count(Job.id)).scalar() or 0
    prev_jobs = base.filter(Job.created_at >= prev_start, Job.created_at < recent_start).with_entities(func.count(Job.id)).scalar() or 0

    job_growth = _safe_growth(recent_jobs, prev_jobs)

    # Unique company growth
    recent_companies = (
        base.filter(Job.created_at >= recent_start)
        .with_entities(func.count(func.distinct(Job.company)))
        .scalar() or 0
    )
    prev_companies = (
        base.filter(Job.created_at >= prev_start, Job.created_at < recent_start)
        .with_entities(func.count(func.distinct(Job.company)))
        .scalar() or 0
    )

    company_growth = _safe_growth(recent_companies, prev_companies)

    # Skill diversity growth — use raw SQL to avoid PG limitation
    recent_skills = _count_unique_skills(db, industry, recent_start)
    prev_skills = _count_unique_skills(db, industry, prev_start, recent_start)

    skill_growth = _safe_growth(recent_skills, prev_skills)

    # Weighted score
    raw = (job_growth * 0.4) + (company_growth * 0.3) + (skill_growth * 0.3)

    # Normalize to 0–100
    score = max(0, min(100, _normalize_score(raw)))

    return {
        "score": round(score, 1),
        "label": _classify(score),
        "industry": industry or "Overall",
        "components": {
            "job_growth_pct": round(job_growth, 1),
            "company_growth_pct": round(company_growth, 1),
            "skill_growth_pct": round(skill_growth, 1),
        },
        "period_days": days,
        "recent_jobs": recent_jobs,
        "prev_jobs": prev_jobs,
    }


def calculate_all_momentum(db: Session, days: int = 14) -> list[dict]:
    """Calculate momentum for all industries plus overall."""
    results = [calculate_momentum(db, industry=None, days=days)]

    industries = [
        r[0] for r in
        db.query(Job.industry).filter(Job.industry.isnot(None)).distinct().all()
    ]

    for ind in sorted(industries):
        results.append(calculate_momentum(db, industry=ind, days=days))

    return results


# ═══════════════════════════════════════════════════════════════════════════
# Helpers
# ═══════════════════════════════════════════════════════════════════════════

def _safe_growth(recent: int, previous: int) -> float:
    """Calculate growth percentage safely."""
    if previous == 0:
        return 50.0 if recent > 0 else 0.0
    return ((recent - previous) / previous) * 100


def _normalize_score(raw: float) -> float:
    """Normalize a raw growth percentage into 0–100 range."""
    # Map [-100, +200] → [0, 100] with sigmoid-like curve
    # Center at 0% growth = 50 score
    return 50 + (raw / 4)


def _classify(score: float) -> str:
    """Classify momentum score."""
    if score >= 85:
        return "Exploding"
    elif score >= 65:
        return "Accelerating"
    elif score >= 40:
        return "Stable"
    elif score >= 20:
        return "Cooling"
    else:
        return "Declining"

"""
Trend detection engine.

Compares recent vs previous periods to identify:
- Rising / declining industries
- Emerging / fading skills
- Hiring accelerations and slowdowns
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, text, case
from sqlalchemy.orm import Session

from src.database.models import Job
from src.database.pg_json import jsonb_skills_array_elements
from src.utils.logger import get_logger

logger = get_logger(__name__)


def detect_industry_trends(db: Session, days: int = 7) -> list[dict]:
    """
    Compare last N days vs previous N days for each industry.

    Returns a list of dicts with classification:
    Exploding (>50%), Accelerating (>20%), Growing (>0%), Stable (0%), Cooling (<0%), Declining (<-20%)
    """
    now = datetime.now(timezone.utc)
    recent_start = now - timedelta(days=days)
    previous_start = now - timedelta(days=days * 2)

    stats = (
        db.query(
            Job.industry,
            func.count(
                case((Job.created_at >= recent_start, Job.id), else_=None)
            ).label("recent"),
            func.count(
                case(
                    ((Job.created_at >= previous_start) & (Job.created_at < recent_start), Job.id),
                    else_=None,
                )
            ).label("previous"),
            func.count(Job.id).label("total"),
        )
        .filter(Job.industry.isnot(None))
        .group_by(Job.industry)
        .all()
    )

    results = []
    for s in stats:
        growth = 0.0
        if s.previous and s.previous > 0:
            growth = round(((s.recent - s.previous) / s.previous) * 100, 1)

        results.append({
            "industry": s.industry,
            "recent": s.recent,
            "previous": s.previous,
            "total": s.total,
            "growth_pct": growth,
            "classification": _classify_growth(growth),
            "direction": "up" if growth > 0 else ("down" if growth < 0 else "flat"),
        })

    return sorted(results, key=lambda x: x["growth_pct"], reverse=True)


def detect_skill_trends(db: Session, days: int = 7, limit: int = 20) -> list[dict]:
    """
    Compare skill demand between recent and previous periods.
    """
    now = datetime.now(timezone.utc)
    recent_start = now - timedelta(days=days)
    previous_start = now - timedelta(days=days * 2)

    # Recent skills
    recent_rows = (
        db.query(
            jsonb_skills_array_elements(Job.skills).label("skill"),
            func.count().label("count"),
        )
        .filter(Job.skills.isnot(None), Job.created_at >= recent_start)
        .group_by(text("skill"))
        .order_by(text("count DESC"))
        .limit(limit * 2)
        .all()
    )
    recent_skills = {r.skill: r.count for r in recent_rows}

    previous_rows = (
        db.query(
            jsonb_skills_array_elements(Job.skills).label("skill"),
            func.count().label("count"),
        )
        .filter(
            Job.skills.isnot(None),
            Job.created_at >= previous_start,
            Job.created_at < recent_start,
        )
        .group_by(text("skill"))
        .order_by(text("count DESC"))
        .limit(limit * 2)
        .all()
    )
    previous_skills = {r.skill: r.count for r in previous_rows}

    rk = list(recent_skills.keys())[:limit]
    pk = list(previous_skills.keys())[:limit]
    all_skills = set(rk) | set(pk)

    results = []
    for skill in all_skills:
        recent = recent_skills.get(skill, 0)
        prev = previous_skills.get(skill, 0)
        growth = 0.0
        if prev > 0:
            growth = round(((recent - prev) / prev) * 100, 1)
        elif recent > 0:
            growth = 100.0

        results.append({
            "skill": skill,
            "recent": recent,
            "previous": prev,
            "growth_pct": growth,
            "classification": _classify_skill_trend(growth),
            "is_emerging": prev == 0 and recent > 0,
        })

    return sorted(results, key=lambda x: x["growth_pct"], reverse=True)[:limit]


def get_hiring_velocity(db: Session, days: int = 30) -> list[dict]:
    """
    Calculate daily hiring counts for trend line charts.
    """
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=days)

    daily = (
        db.query(
            func.date_trunc("day", Job.created_at).label("date"),
            func.count(Job.id).label("count"),
        )
        .filter(Job.created_at >= start)
        .group_by(text("date"))
        .order_by(text("date"))
        .all()
    )

    date_map = {(now - timedelta(days=i)).strftime("%Y-%m-%d"): 0 for i in range(days-1, -1, -1)}
    for r in daily:
        if r.date:
            d_str = r.date.strftime("%Y-%m-%d")
            if d_str in date_map:
                date_map[d_str] = r.count

    return [{"date": k, "count": v} for k, v in date_map.items()]


def get_industry_velocity(db: Session, days: int = 30) -> list[dict]:
    """
    Calculate daily hiring counts per industry for multi-line charts.
    """
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=days)

    daily = (
        db.query(
            func.date_trunc("day", Job.created_at).label("date"),
            Job.industry,
            func.count(Job.id).label("count"),
        )
        .filter(Job.created_at >= start, Job.industry.isnot(None))
        .group_by(text("date"), Job.industry)
        .order_by(text("date"))
        .all()
    )

    industries = {r.industry for r in daily if r.industry}
    results = []
    
    for ind in industries:
        date_map = {(now - timedelta(days=i)).strftime("%Y-%m-%d"): 0 for i in range(days-1, -1, -1)}
        for r in daily:
            if r.industry == ind and r.date:
                d_str = r.date.strftime("%Y-%m-%d")
                if d_str in date_map:
                    date_map[d_str] = r.count
                    
        for k, v in date_map.items():
            results.append({"date": k, "industry": ind, "count": v})
            
    return results


# ═══════════════════════════════════════════════════════════════════════════
# Helpers
# ═══════════════════════════════════════════════════════════════════════════

def _classify_growth(pct: float) -> str:
    if pct > 50:
        return "Exploding"
    elif pct > 20:
        return "Accelerating"
    elif pct > 0:
        return "Growing"
    elif pct == 0:
        return "Stable"
    elif pct > -20:
        return "Cooling"
    else:
        return "Declining"


def _classify_skill_trend(pct: float) -> str:
    if pct > 50:
        return "Rising Fast"
    elif pct > 10:
        return "Rising"
    elif pct > -10:
        return "Stable"
    elif pct > -30:
        return "Declining"
    else:
        return "Fading"

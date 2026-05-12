"""
Reusable aggregation queries for the analytics engine.

All database queries used by the dashboard are centralized here
to keep the frontend layer thin and purely presentational.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from sqlalchemy import func, text, case
from sqlalchemy.orm import Session

from src.database.models import Job
from src.database.pg_json import jsonb_skills_array_elements, skills_contains_skill
from src.utils.logger import get_logger

logger = get_logger(__name__)


# ═══════════════════════════════════════════════════════════════════════════
# Core aggregations
# ═══════════════════════════════════════════════════════════════════════════

def get_overview_kpis(db: Session, filters: dict | None = None) -> dict[str, Any]:
    """Return top-level KPI metrics for the executive overview."""
    q = _apply_filters(db.query(Job), filters)

    total_jobs = q.with_entities(func.count(Job.id)).scalar() or 0
    total_companies = q.with_entities(func.count(func.distinct(Job.company))).scalar() or 0
    total_locations = q.with_entities(func.count(func.distinct(Job.normalized_location))).scalar() or 0
    total_industries = q.with_entities(func.count(func.distinct(Job.industry))).scalar() or 0

    now = datetime.now(timezone.utc)
    seven_days = now - timedelta(days=7)
    fourteen_days = now - timedelta(days=14)
    thirty_days = now - timedelta(days=30)

    recent_7d = q.filter(Job.created_at >= seven_days).with_entities(func.count(Job.id)).scalar() or 0
    previous_7d = (
        q.filter(Job.created_at >= fourteen_days, Job.created_at < seven_days)
        .with_entities(func.count(Job.id))
        .scalar() or 0
    )
    recent_30d = q.filter(Job.created_at >= thirty_days).with_entities(func.count(Job.id)).scalar() or 0

    wow_growth = None
    if previous_7d > 0:
        wow_growth = round(((recent_7d - previous_7d) / previous_7d) * 100, 1)

    avg_salary = (
        q.filter(Job.salary_max.isnot(None))
        .with_entities(func.avg(Job.salary_max))
        .scalar()
    )

    remote_count = (
        q.filter(Job.normalized_location == "Remote")
        .with_entities(func.count(Job.id))
        .scalar() or 0
    )

    return {
        "total_jobs": total_jobs,
        "total_companies": total_companies,
        "total_locations": total_locations,
        "total_industries": total_industries,
        "recent_7d": recent_7d,
        "previous_7d": previous_7d,
        "recent_30d": recent_30d,
        "wow_growth": wow_growth,
        "avg_salary": int(avg_salary) if avg_salary else None,
        "remote_count": remote_count,
        "remote_pct": round(remote_count / max(total_jobs, 1) * 100, 1),
    }


def get_industry_breakdown(db: Session, filters: dict | None = None) -> list[dict]:
    """Return per-industry job counts with growth rates."""
    now = datetime.now(timezone.utc)
    thirty_days = now - timedelta(days=30)
    sixty_days = now - timedelta(days=60)

    base = _apply_filters(db.query(Job), filters)

    stats = (
        base.with_entities(
            Job.industry,
            func.count(Job.id).label("total"),
            func.count(
                case((Job.created_at >= thirty_days, Job.id), else_=None)
            ).label("recent"),
            func.count(
                case(
                    ((Job.created_at >= sixty_days) & (Job.created_at < thirty_days), Job.id),
                    else_=None,
                )
            ).label("previous"),
            func.avg(Job.salary_max).label("avg_salary"),
            func.count(func.distinct(Job.company)).label("companies"),
        )
        .filter(Job.industry.isnot(None))
        .group_by(Job.industry)
        .all()
    )

    results = []
    for s in stats:
        growth = None
        if s.previous and s.previous > 0:
            growth = round(((s.recent - s.previous) / s.previous) * 100, 1)

        results.append({
            "industry": s.industry,
            "total": s.total,
            "recent": s.recent,
            "previous": s.previous,
            "growth_pct": growth,
            "avg_salary": int(s.avg_salary) if s.avg_salary else None,
            "companies": s.companies,
        })

    return sorted(results, key=lambda x: x["total"], reverse=True)


def get_top_skills(db: Session, limit: int = 25, filters: dict | None = None) -> list[dict]:
    """Return top skills across all jobs."""
    base = _apply_filters(db.query(Job), filters)
    total = base.with_entities(func.count(Job.id)).scalar() or 0

    skill_data = (
        base.with_entities(
            jsonb_skills_array_elements(Job.skills).label("skill"),
            func.count().label("count"),
        )
        .filter(Job.skills.isnot(None))
        .group_by(text("skill"))
        .order_by(text("count DESC"))
        .limit(limit)
        .all()
    )

    return [
        {
            "skill": r.skill,
            "count": r.count,
            "pct": round(r.count / max(total, 1) * 100, 1),
        }
        for r in skill_data
    ]


def get_top_locations(db: Session, limit: int = 20, filters: dict | None = None) -> list[dict]:
    """Return top hiring locations."""
    base = _apply_filters(db.query(Job), filters)
    total = base.with_entities(func.count(Job.id)).scalar() or 0

    loc_data = (
        base.with_entities(
            Job.normalized_location,
            func.count(Job.id).label("count"),
        )
        .filter(Job.normalized_location.isnot(None))
        .group_by(Job.normalized_location)
        .order_by(text("count DESC"))
        .limit(limit)
        .all()
    )

    return [
        {
            "location": r.normalized_location,
            "count": r.count,
            "pct": round(r.count / max(total, 1) * 100, 1),
        }
        for r in loc_data
    ]


def get_top_companies(db: Session, limit: int = 15, filters: dict | None = None) -> list[dict]:
    """Return top hiring companies."""
    base = _apply_filters(db.query(Job), filters)

    data = (
        base.with_entities(
            Job.company,
            func.count(Job.id).label("count"),
            func.count(func.distinct(Job.industry)).label("industries"),
        )
        .filter(Job.company.isnot(None))
        .group_by(Job.company)
        .order_by(text("count DESC"))
        .limit(limit)
        .all()
    )

    return [
        {"company": r.company, "count": r.count, "industries": r.industries}
        for r in data
    ]


def get_skills_by_industry(db: Session, top_n_skills: int = 15, filters: dict | None = None) -> dict:
    """Return a matrix of skill × industry counts for heatmap."""
    base = _apply_filters(db.query(Job), filters)

    industries = sorted([
        r[0] for r in
        base.with_entities(Job.industry).filter(Job.industry.isnot(None)).distinct().all()
    ])

    top_skills = get_top_skills(db, limit=top_n_skills, filters=filters)
    skill_names = [s["skill"] for s in top_skills]

    matrix = []
    for skill in skill_names:
        row = []
        for ind in industries:
            count = (
                base.filter(
                    Job.industry == ind,
                    skills_contains_skill(Job.skills, skill),
                )
                .with_entities(func.count(Job.id))
                .scalar() or 0
            )
            row.append(count)
        matrix.append(row)

    return {
        "matrix": matrix,
        "industries": industries,
        "skills": skill_names,
    }


def get_location_industry_matrix(db: Session, top_n: int = 10, filters: dict | None = None) -> list[dict]:
    """Return a location × industry cross-tab."""
    base = _apply_filters(db.query(Job), filters)

    locations = get_top_locations(db, limit=top_n, filters=filters)
    industries = sorted([
        r[0] for r in
        base.with_entities(Job.industry).filter(Job.industry.isnot(None)).distinct().all()
    ])

    rows = []
    for loc in locations:
        rd = {"Location": loc["location"], "Total": loc["count"]}
        for ind in industries:
            count = (
                base.filter(
                    Job.normalized_location == loc["location"],
                    Job.industry == ind,
                )
                .with_entities(func.count(Job.id))
                .scalar() or 0
            )
            rd[ind] = count
        rows.append(rd)
    return rows


def get_recent_jobs(db: Session, limit: int = 25, filters: dict | None = None) -> list[dict]:
    """Return the most recent job listings."""
    base = _apply_filters(db.query(Job), filters)

    jobs = base.order_by(Job.created_at.desc()).limit(limit).all()

    return [
        {
            "title": j.normalized_title or j.title,
            "company": j.company or "—",
            "industry": j.industry or "—",
            "location": j.normalized_location or j.location or "—",
            "salary": _fmt_salary(j.salary_min, j.salary_max),
            "skills": ", ".join(j.skills[:5]) if j.skills else "—",
            "source": (j.source_platform or "—").title(),
            "posted": j.created_at.strftime("%Y-%m-%d") if j.created_at else "—",
        }
        for j in jobs
    ]


def get_filter_options(db: Session) -> dict[str, list[str]]:
    """Return unique values for all filter dropdowns."""
    def _unique(col):
        try:
            return [r[0] for r in db.query(col).filter(col.isnot(None)).distinct().order_by(col).all() if r[0]]
        except Exception:
            return []

    return {
        "industries": _unique(Job.industry),
        "locations": _unique(Job.normalized_location),
        "companies": _unique(Job.company)[:100],
        "sources": _unique(Job.source_platform),
    }


# ═══════════════════════════════════════════════════════════════════════════
# Helpers
# ═══════════════════════════════════════════════════════════════════════════

def _apply_filters(query, filters: dict | None):
    """Apply optional filters to a SQLAlchemy query."""
    if not filters:
        return query

    if filters.get("industry"):
        query = query.filter(Job.industry == filters["industry"])
    if filters.get("location"):
        query = query.filter(Job.normalized_location == filters["location"])
    if filters.get("company"):
        query = query.filter(Job.company == filters["company"])
    if filters.get("skill"):
        query = query.filter(skills_contains_skill(Job.skills, filters["skill"]))
    if filters.get("source"):
        query = query.filter(Job.source_platform == filters["source"])
    if filters.get("search"):
        term = f"%{filters['search']}%"
        query = query.filter(
            (Job.title.ilike(term)) | (Job.company.ilike(term)) | (Job.normalized_title.ilike(term))
        )
    return query


def _fmt_salary(smin, smax) -> str:
    if smin and smax:
        return f"${smin:,} – ${smax:,}"
    elif smax:
        return f"Up to ${smax:,}"
    elif smin:
        return f"From ${smin:,}"
    return "—"

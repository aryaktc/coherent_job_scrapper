"""
Versioned API routes for the Hiring Intelligence Platform.

All endpoints are mounted under ``/api/v1/`` via the main app.

Endpoints
---------
- GET /health               → API health status
- GET /jobs                  → Paginated, filterable job listings
- GET /jobs/{id}             → Single job by ID
- GET /stats/hiring-trends   → Jobs per industry, growth rates
- GET /stats/top-skills      → Most demanded skills
- GET /stats/top-locations   → Top hiring cities
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, text, case
from sqlalchemy.orm import Session

from src.database.db import get_db
from src.database.models import Job
from src.database.pg_json import jsonb_skills_array_elements, skills_contains_skill
from src.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()


# ═══════════════════════════════════════════════════════════════════════════
# PYDANTIC RESPONSE MODELS
# ═══════════════════════════════════════════════════════════════════════════

class HealthResponse(BaseModel):
    status: str = "healthy"


class JobResponse(BaseModel):
    id: int
    title: str
    normalized_title: Optional[str] = None
    company: Optional[str] = None
    industry: Optional[str] = None
    location: Optional[str] = None
    normalized_location: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    skills: Optional[list[str]] = None
    source: Optional[str] = None
    source_platform: Optional[str] = None
    job_url: str
    posted_at: Optional[datetime] = None
    scraped_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    last_updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class PaginatedJobsResponse(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int
    data: list[JobResponse]


class IndustryTrend(BaseModel):
    industry: str
    total_jobs: int
    recent_jobs: int  # Last 30 days
    growth_rate_pct: Optional[float] = None


class HiringTrendsResponse(BaseModel):
    total_jobs: int
    industries: list[IndustryTrend]
    period: str = "last 30 days"


class SkillCount(BaseModel):
    skill: str
    count: int
    percentage: float


class TopSkillsResponse(BaseModel):
    total_jobs_analyzed: int
    skills: list[SkillCount]


class LocationCount(BaseModel):
    location: str
    count: int
    percentage: float


class TopLocationsResponse(BaseModel):
    total_jobs: int
    locations: list[LocationCount]


# ═══════════════════════════════════════════════════════════════════════════
# ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════

# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@router.get("/health", response_model=HealthResponse, tags=["health"])
async def health():
    """API v1 health check."""
    return HealthResponse()


# ---------------------------------------------------------------------------
# Jobs — list with filtering & pagination
# ---------------------------------------------------------------------------

@router.get("/jobs", response_model=PaginatedJobsResponse, tags=["jobs"])
async def list_jobs(
    industry: Optional[str] = Query(None, description="Filter by industry"),
    location: Optional[str] = Query(None, description="Filter by normalized location"),
    skill: Optional[str] = Query(None, description="Filter by skill (contained in skills array)"),
    company: Optional[str] = Query(None, description="Filter by company name (case-insensitive)"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Results per page"),
    db: Session = Depends(get_db),
):
    """
    List jobs with optional filtering and pagination.

    Supports filters: industry, location, skill, company.
    """
    query = db.query(Job)

    # Apply filters
    if industry:
        query = query.filter(Job.industry.ilike(f"%{industry}%"))
    if location:
        query = query.filter(Job.normalized_location.ilike(f"%{location}%"))
    if skill:
        query = query.filter(skills_contains_skill(Job.skills, skill))
    if company:
        query = query.filter(Job.company.ilike(f"%{company}%"))

    # Total count
    total = query.count()
    total_pages = max(1, (total + page_size - 1) // page_size)

    # Paginate
    offset = (page - 1) * page_size
    jobs = query.order_by(Job.created_at.desc()).offset(offset).limit(page_size).all()

    return PaginatedJobsResponse(
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        data=[JobResponse.model_validate(j) for j in jobs],
    )


# ---------------------------------------------------------------------------
# Jobs — single by ID
# ---------------------------------------------------------------------------

@router.get("/jobs/{job_id}", response_model=JobResponse, tags=["jobs"])
async def get_job(job_id: int, db: Session = Depends(get_db)):
    """Return a single job by ID."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job with id={job_id} not found")
    return JobResponse.model_validate(job)


# ---------------------------------------------------------------------------
# Stats — hiring trends
# ---------------------------------------------------------------------------

@router.get("/stats/hiring-trends", response_model=HiringTrendsResponse, tags=["stats"])
async def hiring_trends(db: Session = Depends(get_db)):
    """
    Return hiring trend statistics.

    - Total jobs per industry
    - Recent jobs (last 30 days)
    - Growth rate percentage
    """
    total_jobs = db.query(func.count(Job.id)).scalar() or 0

    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
    sixty_days_ago = datetime.now(timezone.utc) - timedelta(days=60)

    # Jobs per industry
    industry_stats = (
        db.query(
            Job.industry,
            func.count(Job.id).label("total_jobs"),
            func.count(
                case(
                    (Job.created_at >= thirty_days_ago, Job.id),
                    else_=None,
                )
            ).label("recent_jobs"),
            func.count(
                case(
                    (
                        (Job.created_at >= sixty_days_ago) & (Job.created_at < thirty_days_ago),
                        Job.id,
                    ),
                    else_=None,
                )
            ).label("previous_period_jobs"),
        )
        .filter(Job.industry.isnot(None))
        .group_by(Job.industry)
        .all()
    )

    industries = []
    for row in industry_stats:
        growth_rate = None
        if row.previous_period_jobs and row.previous_period_jobs > 0:
            growth_rate = round(
                ((row.recent_jobs - row.previous_period_jobs) / row.previous_period_jobs) * 100,
                1,
            )

        industries.append(
            IndustryTrend(
                industry=row.industry,
                total_jobs=row.total_jobs,
                recent_jobs=row.recent_jobs,
                growth_rate_pct=growth_rate,
            )
        )

    return HiringTrendsResponse(
        total_jobs=total_jobs,
        industries=sorted(industries, key=lambda x: x.total_jobs, reverse=True),
    )


# ---------------------------------------------------------------------------
# Stats — top skills
# ---------------------------------------------------------------------------

@router.get("/stats/top-skills", response_model=TopSkillsResponse, tags=["stats"])
async def top_skills(
    limit: int = Query(20, ge=1, le=50, description="Number of top skills to return"),
    db: Session = Depends(get_db),
):
    """
    Return the most demanded skills across all job postings.

    Skills are extracted from the JSONB ``skills`` column and aggregated.
    """
    total_jobs = db.query(func.count(Job.id)).scalar() or 0

    # Unnest JSONB array and count occurrences
    skill_counts = (
        db.query(
            jsonb_skills_array_elements(Job.skills).label("skill"),
            func.count().label("count"),
        )
        .filter(Job.skills.isnot(None))
        .group_by(text("skill"))
        .order_by(text("count DESC"))
        .limit(limit)
        .all()
    )

    skills = []
    for row in skill_counts:
        pct = round((row.count / total_jobs) * 100, 1) if total_jobs > 0 else 0.0
        skills.append(SkillCount(skill=row.skill, count=row.count, percentage=pct))

    return TopSkillsResponse(total_jobs_analyzed=total_jobs, skills=skills)


# ---------------------------------------------------------------------------
# Stats — top locations
# ---------------------------------------------------------------------------

@router.get("/stats/top-locations", response_model=TopLocationsResponse, tags=["stats"])
async def top_locations(
    limit: int = Query(20, ge=1, le=50, description="Number of top locations"),
    db: Session = Depends(get_db),
):
    """Return the top hiring cities by job count."""
    total_jobs = db.query(func.count(Job.id)).scalar() or 0

    location_counts = (
        db.query(
            Job.normalized_location,
            func.count(Job.id).label("count"),
        )
        .filter(Job.normalized_location.isnot(None))
        .group_by(Job.normalized_location)
        .order_by(text("count DESC"))
        .limit(limit)
        .all()
    )

    locations = []
    for row in location_counts:
        pct = round((row.count / total_jobs) * 100, 1) if total_jobs > 0 else 0.0
        locations.append(
            LocationCount(location=row.normalized_location, count=row.count, percentage=pct)
        )

    return TopLocationsResponse(total_jobs=total_jobs, locations=locations)

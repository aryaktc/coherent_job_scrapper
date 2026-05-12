"""
Anomaly detection for hiring patterns.

Detects:
- Unusual hiring spikes (>2σ above mean)
- Sudden drops (>2σ below mean)
- Regional surges
- Skill demand anomalies

All detection is statistical — no ML training required.
"""

from __future__ import annotations

import statistics
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, text
from sqlalchemy.orm import Session

from src.database.models import Job
from src.database.pg_json import jsonb_skills_array_elements
from src.utils.logger import get_logger

logger = get_logger(__name__)


def detect_anomalies(db: Session, days: int = 30, threshold: float = 1.5) -> list[dict]:
    """
    Detect anomalies in hiring data across multiple dimensions.

    Returns a list of anomaly dicts with type, description, severity.
    """
    anomalies = []

    anomalies.extend(_detect_industry_anomalies(db, days, threshold))
    anomalies.extend(_detect_location_anomalies(db, days, threshold))
    anomalies.extend(_detect_skill_anomalies(db, days, threshold))

    return sorted(anomalies, key=lambda x: _severity_order(x["severity"]))


def _detect_industry_anomalies(db: Session, days: int, threshold: float) -> list[dict]:
    """Detect unusual changes in industry hiring volume."""
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=days)

    # Daily counts per industry
    industries = [
        r[0] for r in
        db.query(Job.industry).filter(Job.industry.isnot(None)).distinct().all()
    ]

    anomalies = []
    for ind in industries:
        daily = (
            db.query(
                func.date_trunc("day", Job.created_at).label("date"),
                func.count(Job.id).label("count"),
            )
            .filter(Job.industry == ind, Job.created_at >= start)
            .group_by(text("date"))
            .order_by(text("date"))
            .all()
        )

        if len(daily) < 3:
            continue

        counts = [r.count for r in daily]
        mean = statistics.mean(counts)
        stdev = statistics.stdev(counts) if len(counts) > 1 else 0

        if stdev == 0:
            continue

        # Check last entry
        latest = counts[-1]
        z_score = (latest - mean) / stdev

        if z_score > threshold:
            anomalies.append({
                "type": "hiring_spike",
                "dimension": "industry",
                "entity": ind,
                "severity": "high" if z_score > 2.5 else "medium",
                "description": f"{ind} saw a hiring spike: {latest} new postings vs avg {mean:.0f}/day "
                               f"({z_score:.1f}σ above mean).",
                "z_score": round(z_score, 2),
                "recommendation": f"Investigate whether {ind} is entering a talent acquisition phase.",
            })
        elif z_score < -threshold:
            anomalies.append({
                "type": "hiring_drop",
                "dimension": "industry",
                "entity": ind,
                "severity": "high" if z_score < -2.5 else "medium",
                "description": f"{ind} hiring dropped sharply: {latest} postings vs avg {mean:.0f}/day "
                               f"({abs(z_score):.1f}σ below mean).",
                "z_score": round(z_score, 2),
                "recommendation": f"Monitor {ind} for potential market headwinds or seasonal adjustment.",
            })

    return anomalies


def _detect_location_anomalies(db: Session, days: int, threshold: float) -> list[dict]:
    """Detect unusual regional surges."""
    now = datetime.now(timezone.utc)
    recent_start = now - timedelta(days=days // 2)
    prev_start = now - timedelta(days=days)

    locations = (
        db.query(
            Job.normalized_location,
            func.count(
                func.nullif(func.sign(
                    func.extract("epoch", Job.created_at - recent_start)
                ), -1)
            ).label("recent"),
        )
        .filter(
            Job.normalized_location.isnot(None),
            Job.created_at >= prev_start,
        )
        .group_by(Job.normalized_location)
        .having(func.count(Job.id) >= 3)
        .all()
    )

    anomalies = []
    for loc in locations:
        recent = (
            db.query(func.count(Job.id))
            .filter(Job.normalized_location == loc.normalized_location, Job.created_at >= recent_start)
            .scalar() or 0
        )
        prev = (
            db.query(func.count(Job.id))
            .filter(
                Job.normalized_location == loc.normalized_location,
                Job.created_at >= prev_start,
                Job.created_at < recent_start,
            )
            .scalar() or 0
        )

        if prev > 0 and recent > 0:
            change = ((recent - prev) / prev) * 100
            if abs(change) > 100:
                anomalies.append({
                    "type": "regional_surge" if change > 0 else "regional_decline",
                    "dimension": "location",
                    "entity": loc.normalized_location,
                    "severity": "medium",
                    "description": f"{loc.normalized_location}: {'+' if change > 0 else ''}{change:.0f}% "
                                   f"change ({prev} → {recent} postings in {days // 2} days).",
                    "z_score": 0,
                    "recommendation": f"Monitor {loc.normalized_location} for emerging opportunity or risk.",
                })

    return anomalies


def _detect_skill_anomalies(db: Session, days: int, threshold: float) -> list[dict]:
    """Detect skills with unusual demand changes."""
    now = datetime.now(timezone.utc)
    recent = now - timedelta(days=days // 2)
    prev = now - timedelta(days=days)

    recent_skills = {
        r.skill: r.count
        for r in db.query(
            jsonb_skills_array_elements(Job.skills).label("skill"),
            func.count().label("count"),
        )
        .filter(Job.skills.isnot(None), Job.created_at >= recent)
        .group_by(text("skill"))
        .all()
    }

    prev_skills = {
        r.skill: r.count
        for r in db.query(
            jsonb_skills_array_elements(Job.skills).label("skill"),
            func.count().label("count"),
        )
        .filter(Job.skills.isnot(None), Job.created_at >= prev, Job.created_at < recent)
        .group_by(text("skill"))
        .all()
    }

    anomalies = []
    for skill in set(recent_skills) | set(prev_skills):
        r = recent_skills.get(skill, 0)
        p = prev_skills.get(skill, 0)

        if p > 2 and r > 2:
            change = ((r - p) / p) * 100
            if abs(change) > 80:
                anomalies.append({
                    "type": "skill_surge" if change > 0 else "skill_decline",
                    "dimension": "skill",
                    "entity": skill,
                    "severity": "low",
                    "description": f"{skill.title()}: {'+' if change > 0 else ''}{change:.0f}% demand change.",
                    "z_score": 0,
                    "recommendation": f"{'Invest in' if change > 0 else 'Monitor'} {skill} capabilities.",
                })

    return anomalies


def _severity_order(severity: str) -> int:
    return {"high": 0, "medium": 1, "low": 2}.get(severity, 3)

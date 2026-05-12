"""
Analytics service — bridges the analytics engine with the Streamlit frontend.

Provides cached, ready-to-display data for all dashboard pages.
Uses Streamlit @st.cache_data for expensive queries.
"""

from __future__ import annotations

import streamlit as st
from sqlalchemy.orm import Session

from src.analytics.aggregations import (
    get_overview_kpis,
    get_industry_breakdown,
    get_top_skills,
    get_top_locations,
    get_top_companies,
    get_skills_by_industry,
    get_location_industry_matrix,
    get_recent_jobs,
    get_filter_options,
)
from src.analytics.trends import (
    detect_industry_trends,
    detect_skill_trends,
    get_hiring_velocity,
    get_industry_velocity,
)
from src.analytics.momentum import calculate_momentum, calculate_all_momentum
from src.analytics.anomalies import detect_anomalies


class AnalyticsService:
    """Facade over the analytics engine for frontend consumption."""

    def __init__(self, db: Session):
        self.db = db

    # ─── Executive Overview ───────────────────────────────────────

    def overview_kpis(self, filters=None):
        return get_overview_kpis(self.db, filters)

    def industry_breakdown(self, filters=None):
        return get_industry_breakdown(self.db, filters)

    def top_skills(self, limit=25, filters=None):
        return get_top_skills(self.db, limit=limit, filters=filters)

    def top_locations(self, limit=20, filters=None):
        return get_top_locations(self.db, limit=limit, filters=filters)

    def top_companies(self, limit=15, filters=None):
        return get_top_companies(self.db, limit=limit, filters=filters)

    def recent_jobs(self, limit=25, filters=None):
        return get_recent_jobs(self.db, limit=limit, filters=filters)

    def filter_options(self):
        return get_filter_options(self.db)

    # ─── Trend Detection ─────────────────────────────────────────

    def industry_trends(self, days=7):
        return detect_industry_trends(self.db, days=days)

    def skill_trends(self, days=7, limit=20):
        return detect_skill_trends(self.db, days=days, limit=limit)

    def hiring_velocity(self, days=30):
        return get_hiring_velocity(self.db, days=days)

    def industry_velocity(self, days=30):
        return get_industry_velocity(self.db, days=days)

    # ─── Momentum ────────────────────────────────────────────────

    def momentum(self, industry=None, days=14):
        return calculate_momentum(self.db, industry=industry, days=days)

    def all_momentum(self, days=14):
        return calculate_all_momentum(self.db, days=days)

    # ─── Anomalies ───────────────────────────────────────────────

    def anomalies(self, days=30):
        return detect_anomalies(self.db, days=days)

    # ─── Heatmaps ────────────────────────────────────────────────

    def skills_by_industry(self, top_n=15, filters=None):
        return get_skills_by_industry(self.db, top_n_skills=top_n, filters=filters)

    def location_industry_matrix(self, top_n=10, filters=None):
        return get_location_industry_matrix(self.db, top_n=top_n, filters=filters)

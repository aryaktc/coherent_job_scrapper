"""
Industry Intelligence — deep-dive analysis with growth classification,
velocity charts, salary distributions, and remote hiring analysis.
"""

from __future__ import annotations

import sys
import os

import streamlit as st
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.database.db import get_session
from frontend.services.analytics_service import AnalyticsService
from frontend.components.metrics import metric_row, section_header, empty_state, kpi_card
from frontend.components.charts import bar_chart, donut_chart, line_chart
from frontend.components.tables import data_table
from frontend.utils.formatting import (
    fmt_number, fmt_pct, trend_arrow, momentum_emoji, momentum_color, industry_icon,
)
from frontend.utils.constants import GROWTH_CLASSES


def render(filters: dict | None = None):
    """Render the Industry Intelligence page."""
    section_header(
        "🏭 Industry Intelligence",
        "Deep-dive analysis of hiring patterns across target industries",
    )

    try:
        with get_session() as db:
            svc = AnalyticsService(db)
            kpis = svc.overview_kpis(filters)

            if kpis["total_jobs"] == 0:
                empty_state()
                return

            # ─── Industry Selector ────────────────────────
            industries = svc.industry_breakdown(filters)
            industry_names = [i["industry"] for i in industries]

            selected = st.selectbox(
                "Select Industry",
                options=["All Industries"] + industry_names,
                key="industry_selector",
            )

            st.markdown("---")

            if selected == "All Industries":
                _render_all(svc, industries, filters)
            else:
                _render_single(svc, selected, filters)

    except Exception as exc:
        st.error(f"Failed to load data: {exc}")


def _render_all(svc: AnalyticsService, industries: list[dict], filters):
    """Cross-industry comparison view."""

    # ─── Trend Classification Cards ──────────────
    trends = svc.industry_trends(days=7)

    if trends:
        cols = st.columns(len(trends))
        for i, t in enumerate(trends):
            with cols[i]:
                cls = GROWTH_CLASSES.get(t["classification"], GROWTH_CLASSES["Stable"])
                st.markdown(f"""
                <div class="kpi-card" style="border-color: {cls['color']}30;">
                    <div class="kpi-icon">{industry_icon(t['industry'])}</div>
                    <div class="kpi-label">{t['industry']}</div>
                    <div class="kpi-value">{t['total']:,}</div>
                    <div class="momentum-badge" style="background: {cls['bg']}; color: {cls['color']};">
                        {cls['emoji']} {t['classification']}
                    </div>
                    <div class="kpi-delta {'up' if (t.get('growth_pct') or 0) > 0 else 'down'}" style="margin-top: 4px;">
                        {trend_arrow(t['growth_pct'])} {fmt_pct(t['growth_pct'])} (7d)
                    </div>
                </div>
                """, unsafe_allow_html=True)

    st.markdown("")

    # ─── Velocity Chart (multi-line) ──────────────
    velocity = svc.industry_velocity(days=30)
    if velocity:
        fig = line_chart(velocity, "date", "count", color="industry",
                         title="Industry Hiring Velocity (30 Days)")
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # ─── Charts ──────────────────────────────────
    col1, col2 = st.columns(2)

    with col1:
        data = [{"Industry": i["industry"], "Total Jobs": i["total"]} for i in industries]
        fig = bar_chart(data, "Industry", "Total Jobs", "Total Listings by Industry")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        data = [{"Industry": i["industry"], "Recent (30d)": i["recent"]} for i in industries]
        fig = bar_chart(data, "Industry", "Recent (30d)", "New Listings (Last 30 Days)")
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # ─── Growth Analysis Table ────────────────────
    section_header("📊 Growth Analysis")

    growth_data = []
    for ind in industries:
        momentum = svc.momentum(industry=ind["industry"])
        growth_data.append({
            "Industry": ind["industry"],
            "Total Jobs": ind["total"],
            "Recent (30d)": ind["recent"],
            "Growth %": fmt_pct(ind.get("growth_pct")),
            "Companies": ind["companies"],
            "Avg Salary": f"${ind['avg_salary']:,}" if ind.get("avg_salary") else "—",
            "Momentum": f"{momentum['score']:.0f} ({momentum['label']})",
        })

    data_table(growth_data, export_key="industry_analysis")


def _render_single(svc: AnalyticsService, industry: str, filters):
    """Single industry deep-dive."""
    # Apply industry filter
    ind_filters = {**(filters or {}), "industry": industry}

    kpis = svc.overview_kpis(ind_filters)
    momentum = svc.momentum(industry=industry)

    # ─── KPI Row ──────────────────────────────────
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        kpi_card(industry_icon(industry), "Total Jobs", fmt_number(kpis["total_jobs"]))
    with c2:
        kpi_card("🏢", "Companies", fmt_number(kpis["total_companies"]))
    with c3:
        kpi_card("💰", "Avg Salary", f"${kpis['avg_salary']:,}" if kpis.get("avg_salary") else "N/A")
    with c4:
        kpi_card("🏠", "Remote %", f"{kpis['remote_pct']}%")
    with c5:
        kpi_card(
            momentum_emoji(momentum["label"]),
            "Momentum",
            f"{momentum['score']:.0f}",
            delta=momentum["label"],
            delta_class="up" if momentum["score"] >= 50 else "down",
        )

    st.markdown("")

    col1, col2 = st.columns(2)

    # Top companies
    companies = svc.top_companies(limit=10, filters=ind_filters)
    if companies:
        with col1:
            data = [{"Company": c["company"], "Jobs": c["count"]} for c in companies]
            fig = bar_chart(data, "Company", "Jobs", f"Top Companies — {industry}", orientation="h")
            st.plotly_chart(fig, use_container_width=True)

    # Top skills in this industry
    skills = svc.top_skills(limit=10, filters=ind_filters)
    if skills:
        with col2:
            data = [{"Skill": s["skill"].title(), "Demand": s["count"]} for s in skills]
            fig = bar_chart(data, "Skill", "Demand", f"Top Skills — {industry}", orientation="h")
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # ─── Remote vs On-site ────────────────────────
    section_header("🏠 Remote vs On-Site")
    remote = kpis["remote_count"]
    onsite = kpis["total_jobs"] - remote

    col_r, col_o = st.columns(2)
    with col_r:
        fig = donut_chart(
            [{"Type": "Remote", "Jobs": remote}, {"Type": "On-Site", "Jobs": onsite}],
            "Type", "Jobs", "Work Mode Distribution",
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_o:
        # Top locations for this industry
        locations = svc.top_locations(limit=8, filters=ind_filters)
        if locations:
            data = [{"Location": l["location"], "Jobs": l["count"]} for l in locations]
            fig = bar_chart(data, "Location", "Jobs", f"Top Locations — {industry}", orientation="h")
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # ─── Job Listings ─────────────────────────────
    section_header(f"📋 {industry} Job Listings")
    recent = svc.recent_jobs(limit=25, filters=ind_filters)
    data_table(recent, export_key=f"{industry.lower().replace('/', '_')}_jobs")

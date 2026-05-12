"""
Executive Overview — consulting-style executive snapshot.

KPIs, momentum score, trend arrows, industry breakdown,
top companies, and recent listings.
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
from frontend.components.charts import bar_chart, donut_chart, line_chart, gauge_chart
from frontend.components.tables import data_table
from frontend.utils.formatting import (
    fmt_number, fmt_pct, fmt_delta, trend_arrow, momentum_emoji, momentum_color, industry_icon,
)


def render(filters: dict | None = None):
    """Render the Executive Overview page."""
    section_header(
        "🏠 Executive Overview",
        "Real-time labor market intelligence across target industries",
    )

    try:
        with get_session() as db:
            svc = AnalyticsService(db)
            kpis = svc.overview_kpis(filters)

            if kpis["total_jobs"] == 0:
                empty_state()
                return

            # ─── Momentum Score ───────────────────────────
            momentum = svc.momentum()

            # ─── Top Row KPIs ─────────────────────────────
            c1, c2, c3, c4, c5, c6 = st.columns(6)

            with c1:
                kpi_card("📋", "Jobs Tracked", fmt_number(kpis["total_jobs"]))
            with c2:
                kpi_card("🏭", "Industries", fmt_number(kpis["total_industries"]))
            with c3:
                wow = kpis.get("wow_growth")
                delta_cls = "up" if wow and wow > 0 else ("down" if wow and wow < 0 else "neutral")
                delta_txt = fmt_pct(wow) if wow is not None else "—"
                kpi_card("📈", "WoW Growth", delta_txt, delta=f"vs prev week", delta_class=delta_cls)
            with c4:
                kpi_card("🏢", "Companies", fmt_number(kpis["total_companies"]))
            with c5:
                kpi_card("📍", "Locations", fmt_number(kpis["total_locations"]))
            with c6:
                m_emoji = momentum_emoji(momentum["label"])
                m_color = momentum_color(momentum["label"])
                kpi_card(
                    m_emoji, "Momentum Score™",
                    f"{momentum['score']:.0f}",
                    delta=momentum["label"], delta_class="up" if momentum["score"] >= 50 else "down",
                )

            st.markdown("")

            # ─── Momentum Gauge + Trend Line ──────────────
            col_gauge, col_trend = st.columns([1, 2])

            with col_gauge:
                fig = gauge_chart(momentum["score"], "Hiring Momentum Score™")
                st.plotly_chart(fig, use_container_width=True)

                # Component breakdown
                comps = momentum["components"]
                st.markdown(f"""
                <div class="insight-card">
                    <div style="font-size: 0.8rem; color: #94a3b8; margin-bottom: 6px;">Score Breakdown</div>
                    <div style="font-size: 0.82rem; color: #e2e8f0;">
                        📊 Job Growth: <strong>{comps['job_growth_pct']:+.1f}%</strong> (×0.4)<br>
                        🏢 Company Growth: <strong>{comps['company_growth_pct']:+.1f}%</strong> (×0.3)<br>
                        🛠️ Skill Growth: <strong>{comps['skill_growth_pct']:+.1f}%</strong> (×0.3)
                    </div>
                </div>
                """, unsafe_allow_html=True)

            with col_trend:
                velocity = svc.hiring_velocity(days=30)
                if velocity:
                    fig = line_chart(velocity, "date", "count", title="Hiring Velocity (30 Days)")
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("Not enough data for trend visualization.")

            st.markdown("---")

            # ─── Industry Breakdown ───────────────────────
            industries = svc.industry_breakdown(filters)

            if industries:
                # Industry KPI cards with growth arrows
                ind_cols = st.columns(len(industries))
                for i, ind in enumerate(industries):
                    with ind_cols[i]:
                        icon = industry_icon(ind["industry"])
                        arrow = trend_arrow(ind.get("growth_pct"))
                        growth_txt = fmt_pct(ind.get("growth_pct")) if ind.get("growth_pct") is not None else "—"
                        growth = ind.get("growth_pct") or 0
                        delta_cls = "up" if growth > 0 else ("down" if growth < 0 else "neutral")
                        kpi_card(icon, ind["industry"], fmt_number(ind["total"]),
                                 delta=f"{arrow} {growth_txt}", delta_class=delta_cls)

                st.markdown("")

                col1, col2 = st.columns(2)

                with col1:
                    data = [{"Industry": i["industry"], "Jobs": i["total"]} for i in industries]
                    fig = bar_chart(data, "Industry", "Jobs", "Jobs by Industry")
                    st.plotly_chart(fig, use_container_width=True)

                with col2:
                    fig = donut_chart(
                        [{"Industry": i["industry"], "Jobs": i["total"]} for i in industries],
                        "Industry", "Jobs", "Industry Distribution",
                    )
                    st.plotly_chart(fig, use_container_width=True)

            st.markdown("---")

            # ─── Top Companies + Top Skills ───────────────
            col3, col4 = st.columns(2)

            with col3:
                companies = svc.top_companies(limit=10, filters=filters)
                if companies:
                    data = [{"Company": c["company"], "Jobs": c["count"]} for c in companies]
                    fig = bar_chart(data, "Company", "Jobs", "Top 10 Hiring Companies", orientation="h")
                    st.plotly_chart(fig, use_container_width=True)

            with col4:
                skills = svc.top_skills(limit=10, filters=filters)
                if skills:
                    data = [{"Skill": s["skill"].title(), "Mentions": s["count"]} for s in skills]
                    fig = bar_chart(data, "Skill", "Mentions", "Top 10 Skills", orientation="h")
                    st.plotly_chart(fig, use_container_width=True)

            st.markdown("---")

            # ─── Recent Listings ──────────────────────────
            section_header("📋 Recent Job Listings", "Latest postings across all industries")
            recent = svc.recent_jobs(limit=25, filters=filters)
            data_table(recent, export_key="recent_jobs")

    except Exception as exc:
        st.error(f"Failed to load data: {exc}")
        st.info("Make sure DATABASE_URL is configured and the database has been populated.")

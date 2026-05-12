"""
Geographic Intelligence — hiring hotspots, regional growth,
remote vs on-site analysis, and location × industry cross-tab.
"""

from __future__ import annotations

import sys
import os

import streamlit as st
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.database.db import get_session
from frontend.services.analytics_service import AnalyticsService
from frontend.components.metrics import section_header, empty_state, kpi_card
from frontend.components.charts import bar_chart, donut_chart
from frontend.components.tables import data_table
from frontend.utils.formatting import fmt_number


def render(filters: dict | None = None):
    """Render the Geographic Intelligence page."""
    section_header(
        "🌍 Geographic Intelligence",
        "Hiring hotspots, regional growth, and geographic distribution",
    )

    try:
        with get_session() as db:
            svc = AnalyticsService(db)
            kpis = svc.overview_kpis(filters)

            if kpis["total_jobs"] == 0:
                empty_state()
                return

            locations = svc.top_locations(limit=20, filters=filters)

            if not locations:
                empty_state("No location data available.")
                return

            # ─── KPIs ────────────────────────────────────
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                kpi_card("📍", "Unique Locations", fmt_number(len(locations)))
            with c2:
                kpi_card("🏠", "Remote Jobs", fmt_number(kpis["remote_count"]))
            with c3:
                kpi_card("🏢", "On-Site Jobs", fmt_number(kpis["total_jobs"] - kpis["remote_count"]))
            with c4:
                kpi_card("🌐", "Remote %", f"{kpis['remote_pct']}%")

            st.markdown("")

            # ─── Tabs ────────────────────────────────────
            tab1, tab2, tab3 = st.tabs(["📊 Top Locations", "🏠 Remote Analysis", "🗺️ Cross-Tab"])

            with tab1:
                _render_locations(locations)

            with tab2:
                _render_remote(kpis, locations)

            with tab3:
                _render_crosstab(svc, filters)

    except Exception as exc:
        st.error(f"Failed to load data: {exc}")


def _render_locations(locations: list[dict]):
    """Top hiring locations visualization."""
    col1, col2 = st.columns(2)

    with col1:
        data = [{"Location": l["location"], "Jobs": l["count"]} for l in locations[:15]]
        fig = bar_chart(data, "Location", "Jobs", "Top Hiring Locations", height=500, orientation="h")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        top5 = locations[:5]
        other = sum(l["count"] for l in locations[5:])
        data = [{"Location": l["location"], "Jobs": l["count"]} for l in top5]
        if other > 0:
            data.append({"Location": "Other", "Jobs": other})
        fig = donut_chart(data, "Location", "Jobs", "Distribution (Top 5 + Other)")
        st.plotly_chart(fig, use_container_width=True)

    # Location rankings
    st.markdown("---")
    ranking = [
        {
            "Rank": i + 1,
            "Location": l["location"],
            "Jobs": l["count"],
            "Share": f"{l['pct']}%",
        }
        for i, l in enumerate(locations)
    ]
    data_table(ranking, title="Location Rankings", export_key="location_rankings")


def _render_remote(kpis: dict, locations: list[dict]):
    """Remote vs on-site breakdown."""
    remote = kpis["remote_count"]
    onsite = kpis["total_jobs"] - remote

    col1, col2 = st.columns(2)

    with col1:
        fig = donut_chart(
            [{"Mode": "Remote", "Jobs": remote}, {"Mode": "On-Site", "Jobs": onsite}],
            "Mode", "Jobs", "Work Mode Distribution",
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown(f"""
        <div class="insight-card">
            <div style="font-size: 0.85rem; color: #94a3b8; margin-bottom: 8px; text-transform: uppercase; font-weight: 600;">
                Remote Work Analysis
            </div>
            <div style="font-size: 0.9rem; color: #e2e8f0; line-height: 1.8;">
                📊 <strong>{remote:,}</strong> of {kpis['total_jobs']:,} jobs ({kpis['remote_pct']}%) are remote<br>
                🏢 <strong>{onsite:,}</strong> jobs require physical presence<br>
                📍 Top on-site location: <strong>{locations[0]['location'] if locations else 'N/A'}</strong>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # On-site only locations
        onsite_locations = [l for l in locations if l["location"].lower() != "remote"]
        if onsite_locations:
            data = [{"Location": l["location"], "Jobs": l["count"]} for l in onsite_locations[:8]]
            fig = bar_chart(data, "Location", "Jobs", "Top On-Site Locations", orientation="h", height=350)
            st.plotly_chart(fig, use_container_width=True)


def _render_crosstab(svc: AnalyticsService, filters):
    """Location × Industry cross-tabulation."""
    section_header("🗺️ Location × Industry Matrix")

    matrix = svc.location_industry_matrix(top_n=10, filters=filters)
    if matrix:
        data_table(matrix, export_key="location_industry_matrix")
    else:
        st.info("Insufficient data for cross-tabulation.")

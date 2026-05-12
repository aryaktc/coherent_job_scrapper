"""
Skills Intelligence — technology demand patterns, trending skills,
cross-industry heatmap, and skill growth analysis.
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
from frontend.components.charts import bar_chart, heatmap
from frontend.components.tables import data_table
from frontend.utils.formatting import fmt_number, fmt_pct, trend_arrow
from frontend.utils.constants import GROWTH_CLASSES


def render(filters: dict | None = None):
    """Render the Skills Intelligence page."""
    section_header(
        "🛠️ Skills Intelligence",
        "Technology demand patterns and cross-industry skill analysis",
    )

    try:
        with get_session() as db:
            svc = AnalyticsService(db)
            kpis = svc.overview_kpis(filters)

            if kpis["total_jobs"] == 0:
                empty_state()
                return

            skills = svc.top_skills(limit=25, filters=filters)

            if not skills:
                empty_state("No skill data found. Ensure job descriptions are being parsed.")
                return

            # ─── KPI Cards ────────────────────────────────
            top = skills[0] if skills else {}
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                kpi_card("🛠️", "Unique Skills", fmt_number(len(skills)))
            with c2:
                kpi_card("🏆", "Top Skill", top.get("skill", "—").title())
            with c3:
                kpi_card("📊", "Jobs Analyzed", fmt_number(kpis["total_jobs"]))
            with c4:
                kpi_card("📈", "Top Demand %", f"{top.get('pct', 0)}%")

            st.markdown("")

            # ─── Tabs ────────────────────────────────────
            tab1, tab2, tab3 = st.tabs(["📊 Skill Rankings", "🔥 Skill Trends", "🗺️ Industry Heatmap"])

            with tab1:
                _render_rankings(skills, kpis["total_jobs"], filters)

            with tab2:
                _render_trends(svc, filters)

            with tab3:
                _render_heatmap(svc, filters)

    except Exception as exc:
        st.error(f"Failed to load data: {exc}")


def _render_rankings(skills: list[dict], total_jobs: int, filters):
    """Top skills bar chart + ranking table."""
    col1, col2 = st.columns([2, 1])

    with col1:
        data = [{"Skill": s["skill"].title(), "Mentions": s["count"]} for s in skills[:20]]
        fig = bar_chart(data, "Skill", "Mentions", "Top 20 In-Demand Skills", height=550, orientation="h")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("### 📋 Skill Rankings")
        ranking = [
            {
                "Rank": i + 1,
                "Skill": s["skill"].title(),
                "Count": s["count"],
                "% of Jobs": f"{s['pct']}%",
            }
            for i, s in enumerate(skills[:20])
        ]
        data_table(ranking, export_key="skill_rankings")

    # ─── Skill Categories ──────────────────────────
    st.markdown("---")
    section_header("🔗 Skill Clusters", "Skills that frequently appear together")

    categories = _categorize_skills(skills)
    cols = st.columns(len(categories))
    for i, (cat_name, cat_skills) in enumerate(categories.items()):
        with cols[i]:
            skill_list = ", ".join(f"**{s}**" for s in cat_skills[:5])
            st.markdown(f"""
            <div class="insight-card">
                <div style="font-size: 0.75rem; color: #667eea; font-weight: 600; margin-bottom: 4px; text-transform: uppercase;">
                    {cat_name}
                </div>
                <div style="font-size: 0.82rem; color: #e2e8f0;">
                    {skill_list}
                </div>
            </div>
            """, unsafe_allow_html=True)


def _render_trends(svc: AnalyticsService, filters):
    """Skill growth and trend detection."""
    st.markdown("")
    section_header("📈 Skill Trend Detection", "Comparing recent vs previous 7-day period")

    trends = svc.skill_trends(days=7, limit=20)

    if not trends:
        st.info("Insufficient historical data for trend detection.")
        return

    # Rising skills
    rising = [t for t in trends if (t.get("growth_pct") or 0) > 0]
    declining = [t for t in trends if (t.get("growth_pct") or 0) < 0]

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 📈 Rising Skills")
        if rising:
            for t in rising[:8]:
                cls = GROWTH_CLASSES.get(t["classification"], GROWTH_CLASSES["Stable"])
                emerging = " 🆕" if t.get("is_emerging") else ""
                st.markdown(f"""
                <div class="anomaly-card">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <span style="font-weight: 600; color: #e2e8f0;">{t['skill'].title()}{emerging}</span>
                        <span class="momentum-badge" style="background: {cls['bg']}; color: {cls['color']};">
                            {trend_arrow(t['growth_pct'])} {fmt_pct(t['growth_pct'])}
                        </span>
                    </div>
                    <div style="font-size: 0.75rem; color: #94a3b8; margin-top: 4px;">
                        {t['previous']} → {t['recent']} mentions
                    </div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No rising skills detected in this period.")

    with col2:
        st.markdown("#### 📉 Declining Skills")
        if declining:
            for t in declining[:8]:
                cls = GROWTH_CLASSES.get(t["classification"], GROWTH_CLASSES["Declining"])
                st.markdown(f"""
                <div class="anomaly-card">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <span style="font-weight: 600; color: #e2e8f0;">{t['skill'].title()}</span>
                        <span class="momentum-badge" style="background: {cls['bg']}; color: {cls['color']};">
                            {trend_arrow(t['growth_pct'])} {fmt_pct(t['growth_pct'])}
                        </span>
                    </div>
                    <div style="font-size: 0.75rem; color: #94a3b8; margin-top: 4px;">
                        {t['previous']} → {t['recent']} mentions
                    </div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No declining skills detected in this period.")

    # Full table
    st.markdown("---")
    trend_data = [
        {
            "Skill": t["skill"].title(),
            "Recent": t["recent"],
            "Previous": t["previous"],
            "Growth %": fmt_pct(t["growth_pct"]),
            "Trend": t["classification"],
            "Emerging": "Yes" if t.get("is_emerging") else "No",
        }
        for t in trends
    ]
    data_table(trend_data, title="Full Trend Data", export_key="skill_trends")


def _render_heatmap(svc: AnalyticsService, filters):
    """Skills × Industry heatmap."""
    st.markdown("")
    section_header("🗺️ Skills × Industry Heatmap", "Cross-industry skill demand patterns")

    heatmap_data = svc.skills_by_industry(top_n=12, filters=filters)

    if heatmap_data["matrix"] and heatmap_data["industries"]:
        fig = heatmap(
            heatmap_data["matrix"],
            heatmap_data["industries"],
            [s.title() for s in heatmap_data["skills"]],
            "Skill Demand by Industry",
            height=500,
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Insufficient data for heatmap visualization.")


def _categorize_skills(skills: list[dict]) -> dict[str, list[str]]:
    """Categorize skills into technology clusters."""
    skill_names = {s["skill"].lower() for s in skills}

    categories = {
        "☁️ Cloud & Infra": [],
        "🤖 AI & Data": [],
        "💻 Languages": [],
        "🔧 DevOps": [],
    }

    cloud = {"aws", "gcp", "azure", "cloud", "s3", "ec2", "lambda"}
    ai_data = {"python", "tensorflow", "pytorch", "spark", "sql", "pandas", "numpy",
               "scikit-learn", "machine learning", "deep learning", "nlp", "langchain", "llm"}
    languages = {"java", "javascript", "typescript", "go", "rust", "c++", "c#", "ruby",
                 "scala", "kotlin", "swift", "php", "r"}
    devops = {"docker", "kubernetes", "terraform", "jenkins", "ci/cd", "ansible",
              "helm", "prometheus", "grafana", "linux"}

    for s in skills:
        name = s["skill"].lower()
        title = s["skill"].title()
        if name in cloud:
            categories["☁️ Cloud & Infra"].append(title)
        elif name in ai_data:
            categories["🤖 AI & Data"].append(title)
        elif name in languages:
            categories["💻 Languages"].append(title)
        elif name in devops:
            categories["🔧 DevOps"].append(title)

    return {k: v for k, v in categories.items() if v}

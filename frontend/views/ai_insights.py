"""
AI Insights — AI-powered market analysis, anomaly detection,
executive briefings, and market signals.
"""

from __future__ import annotations

import sys
import os

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.database.db import get_session
from frontend.services.analytics_service import AnalyticsService
from frontend.components.metrics import section_header, empty_state, kpi_card
from frontend.utils.formatting import severity_emoji, momentum_emoji, momentum_color
from src.ai.enrich import AIEnricher


def render(filters: dict | None = None):
    """Render the AI Insights page."""
    section_header(
        "🤖 AI Insights",
        "AI-powered labor market analysis, anomaly detection, and executive briefings",
    )

    try:
        with get_session() as db:
            svc = AnalyticsService(db)
            kpis = svc.overview_kpis(filters)

            if kpis["total_jobs"] == 0:
                empty_state()
                return

            # ─── AI Engine Status ─────────────────────────
            enricher = AIEnricher()
            mode_label = "🟢 OpenAI Connected" if enricher.is_available else "🟡 Rule-Based Fallback"
            st.markdown(f"""
            <div class="insight-card" style="border-left-color: {'#22c55e' if enricher.is_available else '#f59e0b'};">
                <span style="font-weight: 600; color: #e2e8f0;">AI Engine</span>: {mode_label}
            </div>
            """, unsafe_allow_html=True)

            st.markdown("")

            # ─── Build analytics data ─────────────────────
            industries = svc.industry_breakdown(filters)
            skills = svc.top_skills(limit=20, filters=filters)
            locations = svc.top_locations(limit=10, filters=filters)

            stats = {
                "total_jobs": kpis["total_jobs"],
                "industries": [
                    {
                        "industry": i["industry"],
                        "total_jobs": i["total"],
                        "recent_jobs": i["recent"],
                        "growth_rate_pct": i.get("growth_pct"),
                    }
                    for i in industries
                ],
            }
            top_skills = [{"skill": s["skill"], "count": s["count"]} for s in skills]
            top_locations = [{"location": l["location"], "count": l["count"]} for l in locations]

            # ─── Tabs ────────────────────────────────────
            tab1, tab2, tab3, tab4, tab5 = st.tabs([
                "📋 Executive Briefing",
                "📈 Trend Analysis",
                "🛠️ Skill Analysis",
                "⚡ Market Signals",
                "🔍 Anomalies",
            ])

            with tab1:
                _render_briefing(enricher, stats, top_skills, top_locations)

            with tab2:
                _render_trends(enricher, stats)

            with tab3:
                _render_skills(enricher, top_skills)

            with tab4:
                _render_signals(enricher, stats)

            with tab5:
                _render_anomalies(svc)

    except Exception as exc:
        st.error(f"Failed to load AI insights: {exc}")


def _render_briefing(enricher, stats, top_skills, top_locations):
    """Executive briefing tab."""
    st.markdown("### 📋 Executive Briefing")
    st.markdown("")

    with st.spinner("Generating executive briefing…"):
        briefing = enricher.generate_executive_briefing(stats, top_skills, top_locations)

    st.markdown(briefing)


def _render_trends(enricher, stats):
    """Trend analysis tab."""
    st.markdown("### 📈 Hiring Trend Analysis")
    st.markdown("")

    with st.spinner("Analyzing hiring trends…"):
        summary = enricher.generate_trend_summary(stats)

    st.markdown(summary)


def _render_skills(enricher, top_skills):
    """Skill analysis tab."""
    st.markdown("### 🛠️ Skill Demand Analysis")
    st.markdown("")

    with st.spinner("Analyzing skill demand patterns…"):
        analysis = enricher.generate_skill_analysis(top_skills)

    st.markdown(analysis)


def _render_signals(enricher, stats):
    """Market signals tab."""
    st.markdown("### ⚡ Market Signals")
    st.markdown("")

    with st.spinner("Generating market signals…"):
        signals = enricher.generate_market_signals(stats.get("industries", []))

    if not signals:
        st.info("No market signals generated.")
        return

    for sig in signals:
        conf = sig.get("confidence", "medium")
        conf_color = {"high": "#22c55e", "medium": "#f59e0b", "low": "#94a3b8"}.get(conf, "#94a3b8")
        icon = "🟢" if conf == "high" else "🟡" if conf == "medium" else "⚪"

        st.markdown(f"""
        <div class="anomaly-card" style="border-left: 3px solid {conf_color};">
            <div style="font-weight: 600; font-size: 1rem; color: #e2e8f0; margin-bottom: 4px;">
                {icon} {sig.get('signal', '')}
            </div>
            <div style="font-size: 0.85rem; color: #cbd5e1; margin-bottom: 6px;">
                {sig.get('insight', '')}
            </div>
            <span class="momentum-badge" style="background: rgba(102,126,234,0.1); color: {conf_color};">
                Confidence: {conf.title()}
            </span>
        </div>
        """, unsafe_allow_html=True)


def _render_anomalies(svc: AnalyticsService):
    """Anomaly detection tab."""
    st.markdown("### 🔍 Anomaly Detection")
    st.markdown("*Statistical analysis of unusual hiring patterns (z-score based)*")
    st.markdown("")

    with st.spinner("Scanning for anomalies…"):
        anomalies = svc.anomalies(days=30)

    if not anomalies:
        st.markdown("""
        <div class="insight-card" style="border-left-color: #22c55e;">
            <span style="font-weight: 600; color: #22c55e;">✅ No Anomalies Detected</span><br>
            <span style="color: #94a3b8; font-size: 0.85rem;">
                Hiring patterns are within expected ranges across all dimensions.
            </span>
        </div>
        """, unsafe_allow_html=True)
        return

    st.markdown(f"**{len(anomalies)} anomalies detected** across industries, locations, and skills.")
    st.markdown("")

    for a in anomalies:
        sev = a["severity"]
        sev_color = {"high": "#ef4444", "medium": "#f59e0b", "low": "#3b82f6"}.get(sev, "#94a3b8")
        emoji = severity_emoji(sev)

        st.markdown(f"""
        <div class="anomaly-card" style="border-left: 3px solid {sev_color};">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="font-weight: 600; color: #e2e8f0;">
                    {emoji} {a['entity']}
                </span>
                <span class="momentum-badge" style="background: rgba(102,126,234,0.1); color: {sev_color};">
                    {a['type'].replace('_', ' ').title()} • {sev.title()}
                </span>
            </div>
            <div style="font-size: 0.85rem; color: #cbd5e1; margin-top: 6px;">
                {a['description']}
            </div>
            <div style="font-size: 0.78rem; color: #94a3b8; margin-top: 4px; font-style: italic;">
                💡 {a.get('recommendation', '')}
            </div>
        </div>
        """, unsafe_allow_html=True)

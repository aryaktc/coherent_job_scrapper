"""
Reusable sidebar component with global filters and search.
"""

from __future__ import annotations

import streamlit as st
from frontend.utils.constants import APP_TITLE, APP_VERSION, COLORS


def render_sidebar(filter_options: dict) -> dict:
    """
    Render the sidebar with branding, navigation, search, and filters.

    Returns the current filter state.
    """
    # ─── Branding ─────────────────────────────────────
    st.sidebar.markdown(f"""
    <div style="text-align: center; padding: 0.5rem 0 1.5rem 0;">
        <div style="font-size: 2rem; margin-bottom: 4px;">📊</div>
        <h1 style="font-size: 1.2rem; background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin: 0; font-weight: 700;">
            {APP_TITLE}
        </h1>
        <p style="color: #64748b; font-size: 0.65rem; margin-top: 2px; letter-spacing: 1px; text-transform: uppercase;">
            Labor Market Signals • v{APP_VERSION}
        </p>
    </div>
    """, unsafe_allow_html=True)

    # ─── Search ──────────────────────────────────────
    st.sidebar.markdown("### 🔍 Search")
    search = st.sidebar.text_input(
        "Search jobs, companies, skills",
        value="",
        placeholder="e.g., Machine Learning, Google",
        key="global_search",
        label_visibility="collapsed",
    )

    # ─── Filters ─────────────────────────────────────
    st.sidebar.markdown("### 🎯 Filters")

    with st.sidebar.expander("Industry & Location", expanded=True):
        industry = st.selectbox(
            "Industry",
            options=["All"] + filter_options.get("industries", []),
            key="f_industry",
        )
        location = st.selectbox(
            "Location",
            options=["All"] + filter_options.get("locations", []),
            key="f_location",
        )

    with st.sidebar.expander("Company & Skill", expanded=False):
        company = st.selectbox(
            "Company",
            options=["All"] + filter_options.get("companies", [])[:80],
            key="f_company",
        )
        skill = st.text_input(
            "Skill keyword",
            value="",
            placeholder="e.g., python, aws",
            key="f_skill",
        )

    # ─── Footer ──────────────────────────────────────
    st.sidebar.markdown("---")
    st.sidebar.markdown(
        f'<p style="color: #475569; font-size: 0.65rem; text-align: center;">'
        f'Built for consulting & investment firms<br>'
        f'Powered by live data</p>',
        unsafe_allow_html=True,
    )

    return {
        "industry": industry if industry != "All" else None,
        "location": location if location != "All" else None,
        "company": company if company != "All" else None,
        "skill": skill.strip().lower() if skill and skill.strip() else None,
        "search": search.strip() if search and search.strip() else None,
    }

"""
Filter components for the Streamlit dashboard sidebar.
"""

from __future__ import annotations

from typing import Any, Optional

import streamlit as st
from sqlalchemy import func
from sqlalchemy.orm import Session

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.database.models import Job


def render_filters(db: Session) -> dict[str, Any]:
    """
    Render sidebar filter widgets and return selected filter values.

    Parameters
    ----------
    db : Session
        Active database session.

    Returns
    -------
    dict
        Filter values: industry, location, company, skill.
    """
    st.sidebar.markdown("### 🔍 Filters")

    # --- Industry filter ---
    industries = _get_unique_values(db, Job.industry)
    selected_industry = st.sidebar.selectbox(
        "Industry",
        options=["All"] + industries,
        index=0,
        key="filter_industry",
    )

    # --- Location filter ---
    locations = _get_unique_values(db, Job.normalized_location)
    selected_location = st.sidebar.selectbox(
        "Location",
        options=["All"] + locations,
        index=0,
        key="filter_location",
    )

    # --- Company filter ---
    companies = _get_unique_values(db, Job.company)
    selected_company = st.sidebar.selectbox(
        "Company",
        options=["All"] + companies[:50],  # Limit dropdown size
        index=0,
        key="filter_company",
    )

    # --- Skill filter ---
    selected_skill = st.sidebar.text_input(
        "Skill (keyword)",
        value="",
        placeholder="e.g., python, aws, docker",
        key="filter_skill",
    )

    return {
        "industry": selected_industry if selected_industry != "All" else None,
        "location": selected_location if selected_location != "All" else None,
        "company": selected_company if selected_company != "All" else None,
        "skill": selected_skill.strip().lower() if selected_skill.strip() else None,
    }


def _get_unique_values(db: Session, column) -> list[str]:
    """Get sorted unique non-null values for a column."""
    try:
        results = (
            db.query(column)
            .filter(column.isnot(None))
            .distinct()
            .order_by(column)
            .all()
        )
        return [r[0] for r in results if r[0]]
    except Exception:
        return []

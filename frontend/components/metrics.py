"""
Metric card components for the Streamlit dashboard.

Provides styled KPI metric displays with delta indicators.
"""

from __future__ import annotations

from typing import Optional

import streamlit as st


def kpi_card(
    icon: str,
    label: str,
    value: str,
    delta: str = "",
    delta_class: str = "neutral",
) -> None:
    """
    Render a single premium KPI card.

    Parameters
    ----------
    icon : str
        Emoji icon.
    label : str
        Metric label.
    value : str
        Main display value.
    delta : str
        Delta text (e.g., "+12.5%" or "Accelerating").
    delta_class : str
        "up", "down", or "neutral".
    """
    delta_html = ""
    if delta:
        delta_html = f'<div class="kpi-delta {delta_class}">{delta}</div>'

    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-icon">{icon}</div>
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            {delta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def metric_row(
    metrics: list[dict],
    columns: int = 4,
) -> None:
    """
    Render a row of metric cards.

    Parameters
    ----------
    metrics : list[dict]
        Each dict should have keys: label, value, delta (optional), icon (optional).
    columns : int
        Number of columns to distribute metrics across.
    """
    cols = st.columns(columns)

    for i, metric in enumerate(metrics):
        col_idx = i % columns
        with cols[col_idx]:
            kpi_card(
                icon=metric.get("icon", "📊"),
                label=metric.get("label", ""),
                value=str(metric.get("value", 0)),
                delta=metric.get("delta", ""),
                delta_class=metric.get("delta_class", "neutral"),
            )


def section_header(title: str, subtitle: str = "") -> None:
    """Render a styled section header."""
    st.markdown(f"## {title}")
    if subtitle:
        st.markdown(
            f'<p style="color: #94a3b8; margin-top: -10px; font-size: 0.9rem;">{subtitle}</p>',
            unsafe_allow_html=True,
        )


def insight_box(content: str) -> None:
    """Render a styled insight callout box."""
    st.markdown(
        f"""
        <div class="insight-card">
            {content}
        </div>
        """,
        unsafe_allow_html=True,
    )


def empty_state(message: str = "No data available for the selected criteria.") -> None:
    """Render an empty state placeholder."""
    st.markdown(
        f"""
        <div style="text-align: center; padding: 4rem 2rem; color: #64748b;">
            <div style="font-size: 3rem; margin-bottom: 1rem;">📭</div>
            <p style="font-size: 1.1rem;">{message}</p>
            <p style="font-size: 0.85rem;">Try adjusting your filters in the sidebar. If your database is completely empty, run <code>python -m src.scheduler</code> to collect data.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

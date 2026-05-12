"""
Reusable chart components for the Streamlit dashboard.

All charts use Plotly for interactive, premium-quality visualizations
with a consistent dark color scheme.
"""

from __future__ import annotations

from typing import Any, Optional

import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# ---------------------------------------------------------------------------
# Color palette
# ---------------------------------------------------------------------------

COLORS = {
    "primary": "#667eea",
    "secondary": "#764ba2",
    "accent": "#f093fb",
    "success": "#48bb78",
    "warning": "#ecc94b",
    "danger": "#fc8181",
    "info": "#63b3ed",
    "bg_dark": "#0f0f23",
    "bg_card": "#1a1a3e",
    "text_primary": "#e2e8f0",
    "text_secondary": "#94a3b8",
    "grid": "rgba(148, 163, 184, 0.1)",
}

GRADIENT_COLORS = [
    "#667eea", "#764ba2", "#f093fb", "#63b3ed",
    "#48bb78", "#ecc94b", "#fc8181", "#9f7aea",
    "#38b2ac", "#ed8936",
]

_LAYOUT_DEFAULTS = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Inter, sans-serif", color=COLORS["text_primary"]),
    margin=dict(l=40, r=40, t=60, b=40),
    xaxis=dict(gridcolor=COLORS["grid"], zerolinecolor=COLORS["grid"]),
    yaxis=dict(gridcolor=COLORS["grid"], zerolinecolor=COLORS["grid"]),
    legend=dict(
        bgcolor="rgba(0,0,0,0)",
        font=dict(color=COLORS["text_secondary"]),
    ),
)


def _apply_layout(fig: go.Figure, title: str = "", height: int = 400) -> go.Figure:
    """Apply consistent layout defaults to a Plotly figure."""
    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color=COLORS["text_primary"])),
        height=height,
        **_LAYOUT_DEFAULTS,
    )
    return fig


# ---------------------------------------------------------------------------
# Chart functions
# ---------------------------------------------------------------------------

def bar_chart(
    data: list[dict[str, Any]],
    x: str,
    y: str,
    title: str = "",
    color: str | None = None,
    height: int = 400,
    orientation: str = "v",
) -> go.Figure:
    """Create a styled bar chart."""
    import pandas as pd
    df = pd.DataFrame(data)
    if df.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="No data for this chart",
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
            showarrow=False,
            font=dict(color=COLORS["text_secondary"], size=14),
        )
        return _apply_layout(fig, title, height)

    if orientation == "h":
        fig = px.bar(
            df, x=y, y=x, orientation="h",
            color=color or x,
            color_discrete_sequence=GRADIENT_COLORS,
        )
    else:
        fig = px.bar(
            df, x=x, y=y,
            color=color or x,
            color_discrete_sequence=GRADIENT_COLORS,
        )

    fig.update_traces(marker_line_width=0, opacity=0.9)
    return _apply_layout(fig, title, height)


def donut_chart(
    data: list[dict[str, Any]],
    names: str,
    values: str,
    title: str = "",
    height: int = 400,
) -> go.Figure:
    """Create a styled donut chart."""
    import pandas as pd
    df = pd.DataFrame(data)
    if df.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="No data for this chart",
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
            showarrow=False,
            font=dict(color=COLORS["text_secondary"], size=14),
        )
        return _apply_layout(fig, title, height)

    fig = px.pie(
        df, names=names, values=values, hole=0.55,
        color_discrete_sequence=GRADIENT_COLORS,
    )
    fig.update_traces(
        textinfo="percent+label",
        textfont_size=12,
        marker=dict(line=dict(color=COLORS["bg_dark"], width=2)),
    )
    return _apply_layout(fig, title, height)


def line_chart(
    data: list[dict[str, Any]],
    x: str,
    y: str,
    color: str | None = None,
    title: str = "",
    height: int = 400,
) -> go.Figure:
    """Create a styled line chart with area fill."""
    import pandas as pd
    df = pd.DataFrame(data)
    if df.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="No data for this chart",
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
            showarrow=False,
            font=dict(color=COLORS["text_secondary"], size=14),
        )
        return _apply_layout(fig, title, height)

    fig = px.area(
        df, x=x, y=y, color=color,
        color_discrete_sequence=GRADIENT_COLORS,
    )
    fig.update_traces(line_width=2)
    return _apply_layout(fig, title, height)


def heatmap(
    data: list[list[Any]],
    x_labels: list[str],
    y_labels: list[str],
    title: str = "",
    height: int = 500,
) -> go.Figure:
    """Create a styled heatmap."""
    fig = go.Figure(
        data=go.Heatmap(
            z=data,
            x=x_labels,
            y=y_labels,
            colorscale=[
                [0, COLORS["bg_card"]],
                [0.5, COLORS["primary"]],
                [1, COLORS["accent"]],
            ],
            hovertemplate="Skill: %{y}<br>Industry: %{x}<br>Count: %{z}<extra></extra>",
        )
    )
    return _apply_layout(fig, title, height)


def gauge_chart(
    value: float,
    title: str = "",
    max_value: float = 100,
    suffix: str = "%",
) -> go.Figure:
    """Create a gauge / indicator chart."""
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=value,
            number=dict(suffix=suffix, font=dict(size=28, color=COLORS["text_primary"])),
            gauge=dict(
                axis=dict(range=[0, max_value], tickcolor=COLORS["text_secondary"]),
                bar=dict(color=COLORS["primary"]),
                bgcolor=COLORS["bg_card"],
                borderwidth=0,
                steps=[
                    dict(range=[0, max_value * 0.33], color="rgba(252,129,129,0.2)"),
                    dict(range=[max_value * 0.33, max_value * 0.66], color="rgba(236,201,75,0.2)"),
                    dict(range=[max_value * 0.66, max_value], color="rgba(72,187,120,0.2)"),
                ],
            ),
            title=dict(text=title, font=dict(size=14, color=COLORS["text_secondary"])),
        )
    )
    fig.update_layout(
        height=250,
        margin=dict(l=20, r=20, t=40, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif"),
    )
    return fig

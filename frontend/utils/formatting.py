"""
Formatting utilities for the Streamlit dashboard.
"""


def fmt_number(n: int | float | None, prefix: str = "", suffix: str = "") -> str:
    """Format a number with commas and optional prefix/suffix."""
    if n is None:
        return "N/A"
    if isinstance(n, float):
        return f"{prefix}{n:,.1f}{suffix}"
    return f"{prefix}{n:,}{suffix}"


def fmt_salary(smin: int | None, smax: int | None) -> str:
    """Format a salary range for display."""
    if smin and smax:
        return f"${smin:,} – ${smax:,}"
    elif smax:
        return f"Up to ${smax:,}"
    elif smin:
        return f"From ${smin:,}"
    return "—"


def fmt_pct(value: float | None, decimals: int = 1) -> str:
    """Format a percentage value."""
    if value is None:
        return "N/A"
    sign = "+" if value > 0 else ""
    return f"{sign}{value:.{decimals}f}%"


def fmt_delta(current: int, previous: int) -> str:
    """Format a delta as arrow + percentage."""
    if previous == 0:
        return "↑ New" if current > 0 else "—"
    pct = ((current - previous) / previous) * 100
    arrow = "↑" if pct > 0 else ("↓" if pct < 0 else "→")
    return f"{arrow} {abs(pct):.1f}%"


def trend_arrow(value: float | None) -> str:
    """Return a colored trend arrow for a growth value."""
    if value is None:
        return "→"
    if value > 20:
        return "🔺"
    elif value > 0:
        return "📈"
    elif value == 0:
        return "➡️"
    elif value > -20:
        return "📉"
    else:
        return "🔻"


def momentum_emoji(label: str) -> str:
    """Return emoji for momentum classification."""
    return {
        "Exploding": "🔥",
        "Accelerating": "🚀",
        "Stable": "⚖️",
        "Cooling": "❄️",
        "Declining": "📉",
    }.get(label, "📊")


def momentum_color(label: str) -> str:
    """Return hex color for momentum label."""
    return {
        "Exploding": "#ef4444",
        "Accelerating": "#22c55e",
        "Stable": "#3b82f6",
        "Cooling": "#f59e0b",
        "Declining": "#6b7280",
    }.get(label, "#94a3b8")


def severity_emoji(severity: str) -> str:
    """Return emoji for anomaly severity."""
    return {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(severity, "⚪")


def industry_icon(industry: str) -> str:
    """Return an emoji icon for an industry."""
    return {
        "AI/ML": "🤖",
        "Fintech": "💳",
        "Healthcare": "🏥",
        "Cybersecurity": "🔒",
    }.get(industry, "📊")

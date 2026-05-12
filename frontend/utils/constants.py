"""
Constants for the Hiring Intelligence Platform frontend.
"""

APP_TITLE = "Hiring Intelligence Platform"
APP_SUBTITLE = "Labor Market Signals for Consulting & Investment Firms"
APP_VERSION = "2.0"

TARGET_INDUSTRIES = ["AI/ML", "Fintech", "Healthcare", "Cybersecurity"]

# Color palette
COLORS = {
    "primary": "#667eea",
    "secondary": "#764ba2",
    "accent": "#f093fb",
    "success": "#22c55e",
    "warning": "#f59e0b",
    "danger": "#ef4444",
    "info": "#3b82f6",
    "bg_dark": "#0f0f23",
    "bg_card": "#1a1a3e",
    "text_primary": "#e2e8f0",
    "text_muted": "#94a3b8",
    "grid": "rgba(148, 163, 184, 0.1)",
    "border": "rgba(102, 126, 234, 0.15)",
}

GRADIENT_COLORS = [
    "#667eea", "#764ba2", "#f093fb", "#3b82f6",
    "#22c55e", "#f59e0b", "#ef4444", "#9f7aea",
    "#38b2ac", "#ed8936",
]

GROWTH_CLASSES = {
    "Exploding":     {"color": "#ef4444", "emoji": "🔥", "bg": "rgba(239,68,68,0.12)"},
    "Accelerating":  {"color": "#22c55e", "emoji": "🚀", "bg": "rgba(34,197,94,0.12)"},
    "Growing":       {"color": "#3b82f6", "emoji": "📈", "bg": "rgba(59,130,246,0.12)"},
    "Stable":        {"color": "#94a3b8", "emoji": "⚖️",  "bg": "rgba(148,163,184,0.12)"},
    "Cooling":       {"color": "#f59e0b", "emoji": "❄️",  "bg": "rgba(245,158,11,0.12)"},
    "Declining":     {"color": "#6b7280", "emoji": "📉", "bg": "rgba(107,114,128,0.12)"},
}

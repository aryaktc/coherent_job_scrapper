"""
Hiring Intelligence Platform — Streamlit Dashboard v2.0

Premium multi-page dashboard for labor-market intelligence.
Connects directly to PostgreSQL for live data.

Pages:
- Executive Overview
- Industry Intelligence
- Skills Intelligence
- Geographic Intelligence
- AI Insights
"""

import os
import sys

import streamlit as st
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv()

# ═══════════════════════════════════════════════════════════════════════════
# Page config — must be first Streamlit call
# ═══════════════════════════════════════════════════════════════════════════

st.set_page_config(
    page_title="Hiring Intelligence Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ═══════════════════════════════════════════════════════════════════════════
# Premium CSS
# ═══════════════════════════════════════════════════════════════════════════

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    /* Global */
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0a0a1a 0%, #111132 50%, #0f0f23 100%);
        border-right: 1px solid rgba(102,126,234,0.08);
    }

    /* Main content */
    .main .block-container { padding-top: 1.5rem; max-width: 1500px; }

    /* Headers */
    h1 {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 50%, #f093fb 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 700;
        font-size: 2rem;
    }
    h2 { color: #e2e8f0; font-weight: 600; font-size: 1.3rem; }
    h3 { color: #cbd5e1; font-weight: 600; font-size: 1.1rem; }

    /* Dividers */
    hr { border-color: rgba(102, 126, 234, 0.12); margin: 1.5rem 0; }

    /* Metric cards */
    [data-testid="stMetricValue"] { font-size: 1.8rem; font-weight: 700; }
    [data-testid="stMetricLabel"] {
        font-size: 0.75rem; font-weight: 500;
        text-transform: uppercase; letter-spacing: 0.5px;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] { gap: 4px; }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px 8px 0 0;
        padding: 8px 16px;
        font-weight: 500;
    }

    /* Tables */
    .dataframe { border-radius: 8px; overflow: hidden; }
    .dataframe th { background: rgba(102,126,234,0.1) !important; }

    /* Plotly charts */
    .stPlotlyChart { border-radius: 12px; overflow: hidden; }

    /* Custom KPI card */
    .kpi-card {
        background: linear-gradient(135deg, rgba(102,126,234,0.06) 0%, rgba(118,75,162,0.06) 100%);
        border: 1px solid rgba(102,126,234,0.12);
        border-radius: 14px;
        padding: 1.1rem 1rem;
        text-align: center;
        transition: all 0.2s ease;
    }
    .kpi-card:hover {
        border-color: rgba(102,126,234,0.3);
        transform: translateY(-1px);
    }
    .kpi-icon { font-size: 1.3rem; margin-bottom: 2px; }
    .kpi-label {
        font-size: 0.65rem; color: #94a3b8;
        text-transform: uppercase; letter-spacing: 0.8px; font-weight: 600;
    }
    .kpi-value {
        font-size: 1.6rem; font-weight: 700; color: #e2e8f0;
        margin: 2px 0; line-height: 1.2;
    }
    .kpi-delta { font-size: 0.72rem; font-weight: 500; }
    .kpi-delta.up { color: #22c55e; }
    .kpi-delta.down { color: #ef4444; }
    .kpi-delta.neutral { color: #94a3b8; }

    /* Insight card */
    .insight-card {
        background: linear-gradient(135deg, rgba(102,126,234,0.08) 0%, rgba(118,75,162,0.08) 100%);
        border-left: 3px solid #667eea;
        padding: 1rem 1.2rem;
        border-radius: 0 10px 10px 0;
        margin: 0.8rem 0;
    }

    /* Momentum badge */
    .momentum-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 0.3px;
    }

    /* Anomaly card */
    .anomaly-card {
        background: rgba(15,15,35,0.5);
        border: 1px solid rgba(102,126,234,0.1);
        border-radius: 10px;
        padding: 1rem;
        margin-bottom: 0.6rem;
    }

    /* Expander styling */
    .streamlit-expanderHeader {
        font-weight: 600;
        font-size: 0.9rem;
    }

    /* Button styling */
    .stDownloadButton > button {
        font-size: 0.75rem;
        padding: 4px 12px;
        border-radius: 6px;
    }
</style>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
# Database + sidebar
# ═══════════════════════════════════════════════════════════════════════════

from src.database.db import get_session
from src.analytics.aggregations import get_filter_options
from frontend.components.sidebar import render_sidebar

try:
    with get_session() as db:
        options = get_filter_options(db)
except Exception:
    options = {"industries": [], "locations": [], "companies": [], "sources": []}

# Render sidebar and get filter state
filters = render_sidebar(options)

# Navigation
page = st.sidebar.radio(
    "Navigation",
    [
        "🏠 Executive Overview",
        "🏭 Industry Intelligence",
        "🛠️ Skills Intelligence",
        "🌍 Geographic Intelligence",
        "🤖 AI Insights",
    ],
    label_visibility="collapsed",
)

# ═══════════════════════════════════════════════════════════════════════════
# Page routing
# ═══════════════════════════════════════════════════════════════════════════

if page == "🏠 Executive Overview":
    from frontend.views.executive_overview import render
    render(filters)
elif page == "🏭 Industry Intelligence":
    from frontend.views.industry_intelligence import render
    render(filters)
elif page == "🛠️ Skills Intelligence":
    from frontend.views.skills_intelligence import render
    render(filters)
elif page == "🌍 Geographic Intelligence":
    from frontend.views.geographic_intelligence import render
    render(filters)
elif page == "🤖 AI Insights":
    from frontend.views.ai_insights import render
    render(filters)

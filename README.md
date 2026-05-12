# 📊 Coherent Job Scraper & Hiring Intelligence Platform

### Comprehensive Labor Market Signals for Consulting & Investment Firms

A production-grade B2B intelligence platform and job scraper that tracks hiring activity across industries, aggregates data via modular scraping pipelines, and generates actionable, AI-enriched labor-market insights. This project serves as the submission for the Coherent Job Scraper assignment.

---

## 🎯 Business Problem

Consulting firms and investment firms use hiring activity as a **leading indicator** of:

- **Industry growth** — Which sectors are expanding?
- **AI adoption** — Who's investing in AI talent?
- **Business expansion** — Where are companies scaling?
- **Economic momentum** — Is hiring accelerating or decelerating?
- **Technology trends** — What skills are in demand?

This platform helps analysts identify:
- Which industries are heating up
- Which technologies are in demand
- Where hiring is accelerating
- What skills are trending

### Target Industries
| Industry | Focus Areas |
|---|---|
| 🤖 AI/ML | Artificial intelligence, machine learning, deep learning |
| 💳 Fintech | Financial technology, payments, digital banking |
| 🏥 Healthcare | Health tech, biotech, clinical technology |
| 🔒 Cybersecurity | Information security, threat detection, compliance |

---

## 🏗️ Architecture

```
Data Sources → Scraper Adapters → Cleaning Pipeline → PostgreSQL → API + Dashboard
                                                                  ↓
                                                            AI Enrichment
```

See [docs/architecture.md](docs/architecture.md) for the full system architecture diagram.

### Key Design Principles
- **Modular source adapters** — New job sources can be added without changing downstream layers
- **PostgreSQL only** — No SQLite fallback; consistent SQL dialect everywhere
- **Polite scraping** — Randomized delays, user agents, exponential backoff, rate limiting
- **API versioning** — All endpoints under `/api/v1/`
- **Structured logging** — JSON-formatted logs across all modules
- **Graceful degradation** — One failed source never crashes the pipeline

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11, FastAPI, SQLAlchemy |
| Database | PostgreSQL (Supabase) |
| Scraping | requests, BeautifulSoup4, tenacity |
| Data Processing | pandas |
| Dashboard | Streamlit, Plotly |
| AI Layer | OpenAI API (optional, with rule-based fallback) |
| Automation | GitHub Actions (cron every 6 hours) |
| Deployment | Render (API), Supabase (DB), Streamlit Cloud (Dashboard) |

---

## 📁 Project Structure

```
hiring-intelligence-platform/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
│
├── data/
│   ├── raw/                    # Timestamped raw JSON snapshots
│   └── processed/              # Cleaned CSV exports
│
├── src/
│   ├── scraper/
│   │   ├── __init__.py         # BaseSourceAdapter exports
│   │   ├── fetcher.py          # Indeed + Greenhouse adapters
│   │   ├── parser.py           # HTML/JSON parsers + skills extraction
│   │   └── scraper_runner.py   # Orchestrator
│   │
│   ├── cleaning/
│   │   ├── __init__.py
│   │   └── transform.py        # Full cleaning pipeline
│   │
│   ├── database/
│   │   ├── __init__.py
│   │   ├── models.py           # SQLAlchemy ORM (jobs table)
│   │   ├── db.py               # Engine/session management
│   │   └── loader.py           # UPSERT logic
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── main.py             # FastAPI app
│   │   └── routes.py           # Versioned API routes
│   │
│   ├── ai/
│   │   ├── __init__.py
│   │   └── enrich.py           # AI enrichment (OpenAI + fallback)
│   │
│   ├── utils/
│   │   ├── __init__.py
│   │   └── logger.py           # Structured JSON logging
│   │
│   └── scheduler.py            # ETL pipeline orchestrator
│
├── frontend/
│   ├── app.py                  # Streamlit main app
│   ├── pages/
│   │   ├── executive_overview.py
│   │   ├── industry_intelligence.py
│   │   ├── skills_intelligence.py
│   │   ├── geographic_intelligence.py
│   │   └── ai_insights.py
│   └── components/
│       ├── charts.py
│       ├── filters.py
│       └── metrics.py
│
├── tests/
│   ├── test_scraper.py
│   ├── test_cleaning.py
│   └── test_api.py
│
├── docs/
│   ├── architecture.md
│   ├── cleaning_decisions.md
│   └── ai_writeup.md
│
└── .github/
    └── workflows/
        └── pipeline.yml        # Cron automation (every 6 hours)
```

---

## 🚀 Setup Instructions

### Prerequisites
- Python 3.11+
- PostgreSQL database (local or Supabase)
- Git

### 1. Clone & Install

```bash
git clone https://github.com/your-org/hiring-intelligence-platform.git
cd hiring-intelligence-platform
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your database credentials
```

Required variables:
```env
DATABASE_URL=postgresql://user:password@host:5432/hiring_intelligence
```

Optional:
```env
OPENAI_API_KEY=sk-your-key-here  # For AI insights
```

### 3. Initialize Database

```bash
python -c "from src.database.db import init_db; init_db()"
```

### 4. Run the Pipeline

```bash
python -m src.scheduler
```

### 5. Start the API

```bash
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

### 6. Launch the Dashboard

```bash
cd hiring-intelligence-platform
streamlit run frontend/app.py
```

---

## 📡 API Documentation

Base URL: `http://localhost:8000`

### Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/api/v1/health` | API v1 health check |
| GET | `/api/v1/jobs` | List jobs (paginated, filterable) |
| GET | `/api/v1/jobs/{id}` | Get single job |
| GET | `/api/v1/stats/hiring-trends` | Industry hiring trends |
| GET | `/api/v1/stats/top-skills` | Most demanded skills |
| GET | `/api/v1/stats/top-locations` | Top hiring locations |

### Query Parameters (GET /api/v1/jobs)

| Parameter | Type | Description |
|---|---|---|
| industry | string | Filter by industry |
| location | string | Filter by normalized location |
| skill | string | Filter by skill (JSONB contains) |
| company | string | Filter by company name |
| page | int | Page number (default: 1) |
| page_size | int | Results per page (default: 20, max: 100) |

### Example

```bash
# List AI/ML jobs in Bangalore
curl "http://localhost:8000/api/v1/jobs?industry=AI/ML&location=Bangalore"

# Get top skills
curl "http://localhost:8000/api/v1/stats/top-skills?limit=10"
```

Interactive docs at: `http://localhost:8000/docs`

---

## 🖥️ Dashboard

The Streamlit dashboard provides five intelligence pages:

1. **Executive Overview** — KPIs, industry breakdown, top companies
2. **Industry Intelligence** — Per-industry deep dive with growth analysis
3. **Skills Intelligence** — Skill demand heatmap, cross-industry patterns
4. **Geographic Intelligence** — Hiring hotspots, remote vs on-site analysis
5. **AI Insights** — AI-powered trend summaries, market signals, executive briefings

---

## 🤖 AI Layer

The platform includes an optional AI enrichment layer powered by OpenAI.

- **With API key**: GPT-4o-mini generates professional analyst-grade insights
- **Without API key**: Rule-based fallback generates insights from statistics

See [docs/ai_writeup.md](docs/ai_writeup.md) for details.

---

## 🚢 Deployment

### API → Render
1. Connect GitHub repo to Render
2. Set build command: `pip install -r requirements.txt`
3. Set start command: `uvicorn src.api.main:app --host 0.0.0.0 --port $PORT`
4. Add environment variables: `DATABASE_URL`, `OPENAI_API_KEY`

### Database → Supabase
1. Create a new Supabase project
2. Copy the PostgreSQL connection string
3. Set as `DATABASE_URL` in all environments

### Dashboard → Streamlit Cloud
1. Connect GitHub repo to Streamlit Cloud
2. Set main file: `frontend/app.py`
3. Add secrets: `DATABASE_URL`, `OPENAI_API_KEY`

---

## 🧪 Testing

```bash
pytest tests/ -v
```

Tests cover:
- **Scraper**: Skills extraction, HTML/JSON parsing, mocked HTTP
- **Cleaning**: Title normalization, location normalization, salary parsing, deduplication
- **API**: All endpoints with mocked database

---

## ⚙️ Environment Variables

| Variable | Required | Description |
|---|---|---|
| DATABASE_URL | ✅ | PostgreSQL connection string |
| OPENAI_API_KEY | ❌ | OpenAI API key for AI insights |
| SCRAPE_BASE_URL | ❌ | Indeed base URL (default: indeed.com) |
| MAX_REQUESTS_PER_MINUTE | ❌ | Rate limit (default: 10) |
| MIN_REQUEST_DELAY | ❌ | Min delay between requests in seconds (default: 2) |
| MAX_REQUEST_DELAY | ❌ | Max delay between requests in seconds (default: 5) |
| API_HOST | ❌ | API host (default: 0.0.0.0) |
| API_PORT | ❌ | API port (default: 8000) |

---

## 🚫 Non-Goals

This project intentionally does **NOT** include:

- Real-time streaming pipelines
- Distributed scraping infrastructure
- Kubernetes orchestration
- Large-scale ML training
- Multi-tenant authentication

The project prioritizes:

- ✅ Reliability
- ✅ Clean architecture
- ✅ Production-ready fundamentals
- ✅ Maintainability
- ✅ Clear business value

within the assignment scope.

---

## 📄 License

MIT License. See LICENSE for details.

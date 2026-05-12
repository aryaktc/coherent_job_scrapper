# 📊 Coherent Job Scraper & Hiring Intelligence Platform

### Comprehensive Labor Market Signals for Consulting & Investment Firms

A production-grade B2B intelligence platform and job scraper that tracks hiring activity across industries, aggregates data via modular scraping pipelines, and generates actionable, AI-enriched labor-market insights. This project serves as the submission for the Coherent Job Scraper assignment.

---

## 🚀 Live Demo

**Frontend Dashboard:** [https://aryakjobscrapper.streamlit.app/](https://aryakjobscrapper.streamlit.app/)

**API Documentation:** [https://aryak-job-scrapper.onrender.com/docs](https://aryak-job-scrapper.onrender.com/docs)

---

## 📈 Dashboard Preview

> **Note:** High-quality PNG screenshots of the deployed dashboard should be placed in the `screenshots/` folder.

![Executive Overview](screenshots/executive-overview.png)

![Skills Intelligence](screenshots/skills-intelligence.png)

![Geographic Intelligence](screenshots/geographic-intelligence.png)

![AI Insights](screenshots/ai-insights.png)

---

## 🎥 Demo Video

[▶️ Watch Full Demo](https://your-demo-link-here)

*A 5–8 minute walkthrough covering:*
- Architecture explanation
- Dashboard walkthrough
- Scraper demonstration
- AI insights showcase

---

## ✨ Key Features

- **Automated multi-source job scraping**
- **Hiring intelligence analytics**
- **AI-powered market insights**
- **Skills demand tracking**
- **Geographic hiring intelligence**
- **FastAPI REST APIs**
- **Streamlit analytics dashboard**
- **PostgreSQL-backed ETL pipeline**
- **Scheduled automation with GitHub Actions**
- **Hiring Momentum Score™**

---

## 💼 Business Value

Designed specifically to empower consulting firms, investment firms, market analysts, and strategy teams. This platform helps organizations:

- **Identify fast-growing industries** before they hit mainstream reports.
- **Track AI adoption** across traditional and non-traditional sectors.
- **Analyze hiring acceleration** as a leading indicator of business expansion.
- **Monitor technology trends** to understand where venture capital and enterprise budgets are flowing.
- **Understand labor market signals** to make data-driven investment and consulting recommendations.

---

## 💡 Example Insights

- 📈 **“AI/ML hiring increased 42% week-over-week.”**
- 🚀 **“AWS and Kubernetes demand surged in fintech.”**
- 🌍 **“Bangalore remains the leading AI hiring hub.”**
- 🔒 **“Cybersecurity hiring accelerated across enterprise companies.”**

---

## 🏗️ System Architecture

![Architecture Diagram](screenshots/architecture-diagram.png)

*Data Sources → Scraper Adapters → Cleaning Pipeline → PostgreSQL → API + Dashboard → AI Enrichment*

See [`docs/architecture.md`](docs/architecture.md) for the full system architecture documentation.

### Key Design Principles
- **Modular source adapters:** New job sources can be added without changing downstream layers.
- **PostgreSQL only:** No SQLite fallback; consistent SQL dialect everywhere.
- **Polite scraping:** Randomized delays, user agents, exponential backoff, rate limiting.
- **API versioning:** All endpoints under `/api/v1/`.
- **Structured logging:** JSON-formatted logs across all modules.
- **Graceful degradation:** One failed source never crashes the pipeline.

---

## ⚙️ Engineering Challenges & Solutions

- **Indeed scraping reliability:** Overcame dynamic rendering and anti-bot measures using sophisticated headers, user-agent rotation, and fallback parsing logic.
- **Rate limiting:** Implemented robust exponential backoff, jitter, and polite scraping delays via the `tenacity` library to prevent IP bans.
- **Data normalization:** Designed a flexible transformation layer to clean messy job titles, extract standardized skill lists from unstructured text, and parse highly variable salary strings.
- **API scalability:** Utilized FastAPI's asynchronous architecture paired with SQLAlchemy connection pooling to handle high-concurrency analytical queries.
- **Dashboard performance:** Optimized complex PostgreSQL aggregations directly in the database (e.g., date truncation and conditional counts) to keep Streamlit rendering lightning fast.
- **Graceful failure handling:** Built isolated runner components so that if one adapter fails or timeouts, the orchestrator safely logs the error and continues with other sources.

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python 3.11, FastAPI, SQLAlchemy |
| **Database** | PostgreSQL (Supabase) |
| **Scraping** | requests, BeautifulSoup4, tenacity |
| **Data Processing** | pandas |
| **Dashboard** | Streamlit, Plotly |
| **AI Layer** | OpenAI API (optional, with rule-based fallback) |
| **Automation** | GitHub Actions (cron every 6 hours) |
| **Deployment** | Render (API), Supabase (DB), Streamlit Cloud (Dashboard) |

---

## 📁 Project Structure

```text
hiring-intelligence-platform/
├── data/
│   ├── raw/                    # Timestamped raw JSON snapshots
│   └── processed/              # Cleaned CSV exports
├── src/
│   ├── scraper/                # Fetchers, parsers, orchestrator
│   ├── cleaning/               # ETL transformation logic
│   ├── database/               # ORM models, session management, upserts
│   ├── api/                    # FastAPI routes and endpoints
│   ├── ai/                     # OpenAI integration and prompt engineering
│   └── utils/                  # Structured JSON logger
├── frontend/
│   ├── app.py                  # Streamlit entry point
│   ├── views/                  # Dashboard pages (Executive, Industry, Skills, etc.)
│   └── components/             # Reusable UI charts, tables, metrics
├── tests/                      # Pytest suite (scraper, cleaning, API)
├── docs/                       # Architectural decisions and AI writeups
└── .github/workflows/          # Cron automation (every 6 hours)
```

---

## 🚀 Setup Instructions

### Prerequisites
- Python 3.11+
- PostgreSQL database (local or Supabase)
- Git

### 1. Clone & Install

```bash
git clone https://github.com/aryaktc/coherent_job_scrapper.git
cd coherent_job_scrapper
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Required variables:
```env
DATABASE_URL=postgresql://user:password@host:5432/postgres
```

Optional variables for AI insights:
```env
OPENAI_API_KEY=sk-your-key-here
```

### 3. Initialize & Run

```bash
# Initialize DB tables
python -c "from src.database.db import init_db; init_db()"

# Run the scraping pipeline
python -m src.scheduler

# Start the API
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# Launch the Dashboard
streamlit run frontend/app.py
```

---

## 📡 API Documentation

**Base URL:** `http://localhost:8000`

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | API health check |
| GET | `/api/v1/jobs` | List jobs (paginated, filterable) |
| GET | `/api/v1/stats/hiring-trends` | Industry hiring trends |
| GET | `/api/v1/stats/top-skills` | Most demanded skills |
| GET | `/api/v1/stats/top-locations` | Top hiring locations |

**Example Queries:**
```bash
# List AI/ML jobs in Bangalore
curl "http://localhost:8000/api/v1/jobs?industry=AI/ML&location=Bangalore"

# Get top 10 skills
curl "http://localhost:8000/api/v1/stats/top-skills?limit=10"
```

Interactive documentation available at `/docs`.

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

## 🚀 Future Improvements

- **Additional job sources:** Expand adapters to LinkedIn, Glassdoor, and niche boards like Wellfound.
- **Real-time streaming:** Migrate batch ETL to Kafka/Redpanda for continuous ingestion.
- **Advanced ML forecasting:** Implement predictive models for skill demand 6–12 months out.
- **Alert systems:** Automated Slack/Email notifications when specific hiring anomalies occur.
- **Executive PDF reports:** Automated generation of stylized monthly industry briefings.
- **Historical trend warehousing:** Snowflake integration for multi-year comparative analysis.
- **Semantic search:** Vectorize job descriptions with pgvector for natural language query capabilities.

---

## 🤝 Built For

Designed as a production-grade labor market intelligence platform for:
- Consulting firms
- Investment analysts
- Market intelligence teams
- Strategy professionals

---

## 📄 License

MIT License. See LICENSE for details.

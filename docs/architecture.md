# Architecture — Hiring Intelligence Platform

## System Overview

The Hiring Intelligence Platform is a labor-market intelligence SaaS system that
collects, normalizes, and analyzes hiring data across four target industries:
AI/ML, Fintech, Healthcare, and Cybersecurity.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    DATA SOURCES                                  │
│                                                                  │
│   ┌──────────────┐    ┌───────────────────┐                     │
│   │    Indeed     │    │   Greenhouse API  │                     │
│   │  (HTML Scrape)│    │   (JSON API)      │                     │
│   └──────┬───────┘    └────────┬──────────┘                     │
│          │                     │                                 │
│          └──────────┬──────────┘                                │
│                     ▼                                            │
│          ┌─────────────────────┐                                │
│          │   Source Adapters   │  ← Modular adapter pattern     │
│          │  (BaseSourceAdapter)│                                 │
│          └──────────┬──────────┘                                │
└─────────────────────┼───────────────────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    ETL PIPELINE                                  │
│                                                                  │
│   ┌────────────┐   ┌────────────┐   ┌────────────────┐         │
│   │  Scraper   │──▶│  Cleaner   │──▶│  DB Loader     │         │
│   │  Runner    │   │  Pipeline  │   │  (UPSERT)      │         │
│   └────────────┘   └────────────┘   └────────┬───────┘         │
│                                               │                  │
│   Raw JSON → data/raw/    CSV → data/processed/                 │
└───────────────────────────────────────────────┼─────────────────┘
                                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    DATA LAYER                                    │
│                                                                  │
│   ┌──────────────────────────────────────────────────────┐      │
│   │              PostgreSQL (Supabase)                    │      │
│   │                                                      │      │
│   │  jobs table:                                         │      │
│   │  - id, title, normalized_title, company, industry    │      │
│   │  - location, normalized_location                     │      │
│   │  - salary_min, salary_max                            │      │
│   │  - skills (JSONB), source, source_platform           │      │
│   │  - job_url (UNIQUE), posted_at                       │      │
│   │  - scraped_at, created_at, last_updated_at           │      │
│   │                                                      │      │
│   │  Indexes: industry, location, posted_at, company,    │      │
│   │           job_url (unique), skills (GIN)             │      │
│   └──────────────────────────────────────────────────────┘      │
└─────────────────────────────────────────────────────────────────┘
                      │                    │
                      ▼                    ▼
┌──────────────────────────┐  ┌──────────────────────────────────┐
│     FastAPI Backend      │  │     Streamlit Dashboard          │
│                          │  │                                  │
│  /api/v1/health          │  │  - Executive Overview            │
│  /api/v1/jobs            │  │  - Industry Intelligence         │
│  /api/v1/jobs/{id}       │  │  - Skills Intelligence           │
│  /api/v1/stats/trends    │  │  - Geographic Intelligence       │
│  /api/v1/stats/skills    │  │  - AI Insights                   │
│  /api/v1/stats/locations │  │                                  │
│                          │  │  Components: charts, filters,    │
│  Deploy: Render          │  │  metrics                         │
└──────────────────────────┘  │                                  │
                              │  Deploy: Streamlit Cloud         │
          ┌───────────────────┤                                  │
          ▼                   └──────────────────────────────────┘
┌──────────────────────────┐
│     AI Enrichment        │
│     (OpenAI API)         │
│                          │
│  - Trend summaries       │
│  - Skill analysis        │
│  - Market signals        │
│  - Executive briefings   │
│                          │
│  Fallback: rule-based    │
└──────────────────────────┘
```

## Key Design Decisions

### 1. Modular Source Architecture
All scraping logic uses the `BaseSourceAdapter` abstract class. New job sources
can be added by creating a new adapter — no changes to cleaning, database, API,
or dashboard layers are needed.

### 2. PostgreSQL Only
No SQLite fallback. PostgreSQL is used consistently across local development,
staging, and production to avoid SQL dialect inconsistencies.

### 3. Polite Scraping
- Randomized user agents (fake-useragent)
- Randomized request delays (2-5s configurable)
- Exponential backoff (tenacity)
- Per-minute rate limiting
- Graceful degradation if sources block requests

### 4. API Versioning
All API endpoints are versioned under `/api/v1/` to support future breaking changes
without disrupting existing consumers.

### 5. UPSERT Strategy
Uses PostgreSQL `INSERT ... ON CONFLICT(job_url) DO UPDATE` for idempotent data loading.
Updates salary, skills, and timestamps on conflict.

### 6. Structured Logging
Centralized JSON-formatted logging via `src/utils/logger.py` across all modules.

### 7. No Git Auto-Commit
GitHub Actions pipeline only updates PostgreSQL. Raw/processed data files remain
local development artifacts — no repository bloat or merge conflicts.

## Data Flow

1. **Scheduler** triggers pipeline (cron or manual)
2. **Scrapers** fetch raw data from Indeed + Greenhouse
3. **Raw JSON** saved to `data/raw/` (local only)
4. **Cleaner** normalizes titles, locations, salaries; extracts skills; deduplicates
5. **Processed CSV** saved to `data/processed/` (local only)
6. **Loader** upserts clean records into PostgreSQL
7. **API** serves data to consumers
8. **Dashboard** visualizes data with Plotly charts
9. **AI layer** generates insights (OpenAI or rule-based fallback)

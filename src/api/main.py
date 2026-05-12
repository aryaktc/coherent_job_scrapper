"""
FastAPI application entry point.

Production-grade setup with:
- CORS middleware for cross-origin dashboard access
- Lifespan handler for database initialization
- API versioning (``/api/v1/``)
- Health endpoint at root level
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import router as v1_router
from src.database.db import init_db, get_engine
from src.database.health import check_database
from src.utils.logger import get_logger

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Lifespan (startup / shutdown)
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: initialize DB on startup."""
    logger.info("Application starting up — initializing database …")
    try:
        init_db()
        logger.info("Database initialization complete.")
        eng = get_engine()
        health = check_database(eng)
        if not health.get("ok"):
            logger.error(
                "Database health check failed",
                extra={"health": health},
            )
        else:
            logger.info(
                "Database health OK",
                extra={
                    "job_count": health.get("job_count"),
                    "tables_present": health.get("tables_present"),
                },
            )
    except Exception as exc:
        logger.error(f"Database initialization failed: {exc}")
    yield
    logger.info("Application shutting down.")


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Hiring Intelligence Platform",
    description=(
        "Labor-market intelligence API providing real-time hiring data, "
        "trend analysis, and AI-powered insights for consulting and "
        "investment firms."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — allow Streamlit dashboard and local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Root health check (unversioned)
# ---------------------------------------------------------------------------

@app.get("/health", tags=["health"])
async def health_check():
    """Root-level health check endpoint."""
    return {"status": "healthy"}


# ---------------------------------------------------------------------------
# Versioned API routes
# ---------------------------------------------------------------------------

app.include_router(v1_router, prefix="/api/v1")

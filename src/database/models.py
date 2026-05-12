"""
SQLAlchemy ORM models for the Hiring Intelligence Platform.

Defines the ``jobs`` table with all required columns, constraints,
and performance indexes (including GIN index on JSONB skills column).
"""

from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    Text,
    DateTime,
    Index,
    func,
)
from sqlalchemy import JSON
from sqlalchemy.orm import DeclarativeBase


# ---------------------------------------------------------------------------
# Base class
# ---------------------------------------------------------------------------

class Base(DeclarativeBase):
    """Declarative base for all ORM models."""
    pass


# ---------------------------------------------------------------------------
# Jobs model
# ---------------------------------------------------------------------------

class Job(Base):
    """
    Represents a single job posting scraped from an external source.

    Attributes
    ----------
    id : int
        Auto-incrementing primary key.
    title : str
        Original job title as scraped.
    normalized_title : str | None
        Cleaned / canonical job title.
    company : str | None
        Hiring company name.
    industry : str | None
        Target industry classification (AI/ML, Fintech, Healthcare, Cybersecurity).
    location : str | None
        Original location string.
    normalized_location : str | None
        Cleaned / canonical location.
    salary_min : int | None
        Minimum salary (annual, in local currency units).
    salary_max : int | None
        Maximum salary (annual, in local currency units).
    skills : list[str] | None
        Extracted skills stored as a JSONB array.
    source : str | None
        Source URL of the job posting.
    source_platform : str | None
        Platform name (e.g. "indeed", "greenhouse").
    job_url : str
        Unique URL identifying this posting (used for dedup / upsert).
    posted_at : datetime | None
        When the job was originally posted.
    scraped_at : datetime
        When this record was first scraped.
    created_at : datetime
        When this record was inserted into the database.
    last_updated_at : datetime
        When this record was last updated.
    """

    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(Text, nullable=False)
    normalized_title = Column(Text, nullable=True)
    company = Column(Text, nullable=True)
    industry = Column(Text, nullable=True)
    location = Column(Text, nullable=True)
    normalized_location = Column(Text, nullable=True)
    salary_min = Column(Integer, nullable=True)
    salary_max = Column(Integer, nullable=True)
    skills = Column(JSON, nullable=True, default=list)
    source = Column(Text, nullable=True)
    source_platform = Column(Text, nullable=True)
    job_url = Column(Text, unique=True, nullable=False)
    posted_at = Column(DateTime(timezone=True), nullable=True)
    scraped_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    last_updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # ------------------------------------------------------------------
    # Performance indexes
    # ------------------------------------------------------------------
    __table_args__ = (
        Index("ix_jobs_industry", "industry"),
        Index("ix_jobs_normalized_location", "normalized_location"),
        Index("ix_jobs_posted_at", "posted_at"),
        Index("ix_jobs_company", "company"),
        Index("ix_jobs_job_url", "job_url", unique=True),
        Index("ix_jobs_skills_gin", "skills"),
    )

    def __repr__(self) -> str:
        return (
            f"<Job(id={self.id}, title='{self.title}', "
            f"company='{self.company}', industry='{self.industry}')>"
        )

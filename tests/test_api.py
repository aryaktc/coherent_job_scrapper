"""
Tests for the FastAPI API endpoints.
Uses TestClient with a mocked database session via FastAPI dependency override.
"""
import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from datetime import datetime, timezone

from src.api.main import app
from src.database.db import get_db


# ---------------------------------------------------------------------------
# Mock DB session setup
# ---------------------------------------------------------------------------

def _mock_job(id=1, title="Software Engineer", company="TestCo",
              industry="AI/ML", location="Bangalore"):
    """Create a mock Job object."""
    job = MagicMock()
    job.id = id
    job.title = title
    job.normalized_title = title
    job.company = company
    job.industry = industry
    job.location = location
    job.normalized_location = location
    job.salary_min = 100000
    job.salary_max = 150000
    job.skills = ["python", "aws"]
    job.source = "https://example.com"
    job.source_platform = "greenhouse"
    job.job_url = f"https://example.com/{id}"
    job.posted_at = datetime.now(timezone.utc)
    job.scraped_at = datetime.now(timezone.utc)
    job.created_at = datetime.now(timezone.utc)
    job.last_updated_at = datetime.now(timezone.utc)
    return job


def _get_mock_db():
    """Create a mock database session."""
    db = MagicMock()
    yield db


# Override the get_db dependency globally for all tests
app.dependency_overrides[get_db] = _get_mock_db

client = TestClient(app)


# ---------------------------------------------------------------------------
# Health endpoint
# ---------------------------------------------------------------------------

class TestHealthEndpoint:
    def test_root_health(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}

    def test_v1_health(self):
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}


# ---------------------------------------------------------------------------
# Jobs endpoints
# ---------------------------------------------------------------------------

class TestJobsEndpoints:
    def test_list_jobs(self):
        mock_job = _mock_job()
        with patch("src.api.routes.get_db") as _:
            # Override is already set, just need to configure the mock db behavior
            mock_db = MagicMock()
            mock_query = MagicMock()
            mock_query.count.return_value = 1
            mock_query.filter.return_value = mock_query
            mock_query.order_by.return_value.offset.return_value.limit.return_value.all.return_value = [mock_job]
            mock_db.query.return_value = mock_query

            app.dependency_overrides[get_db] = lambda: (yield mock_db).__next__() or mock_db

            def override_db():
                yield mock_db

            app.dependency_overrides[get_db] = override_db
            test_client = TestClient(app)

            response = test_client.get("/api/v1/jobs")
            assert response.status_code == 200
            data = response.json()
            assert "total" in data
            assert "data" in data
            assert data["total"] == 1

            # Reset override
            app.dependency_overrides[get_db] = _get_mock_db

    def test_get_single_job(self):
        mock_job = _mock_job()
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.first.return_value = mock_job

        def override_db():
            yield mock_db

        app.dependency_overrides[get_db] = override_db
        test_client = TestClient(app)

        response = test_client.get("/api/v1/jobs/1")
        assert response.status_code == 200
        assert response.json()["title"] == "Software Engineer"

        app.dependency_overrides[get_db] = _get_mock_db

    def test_get_nonexistent_job(self):
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.first.return_value = None

        def override_db():
            yield mock_db

        app.dependency_overrides[get_db] = override_db
        test_client = TestClient(app)

        response = test_client.get("/api/v1/jobs/9999")
        assert response.status_code == 404

        app.dependency_overrides[get_db] = _get_mock_db


# ---------------------------------------------------------------------------
# Stats endpoints
# ---------------------------------------------------------------------------

class TestStatsEndpoints:
    def _get_db_with_scalar(self, scalar_value):
        mock_db = MagicMock()
        mock_db.query.return_value.scalar.return_value = scalar_value
        mock_db.query.return_value.filter.return_value.group_by.return_value.all.return_value = []
        mock_db.query.return_value.filter.return_value.group_by.return_value.order_by.return_value.limit.return_value.all.return_value = []
        return mock_db

    def test_hiring_trends(self):
        mock_db = self._get_db_with_scalar(100)

        def override_db():
            yield mock_db

        app.dependency_overrides[get_db] = override_db
        test_client = TestClient(app)

        response = test_client.get("/api/v1/stats/hiring-trends")
        assert response.status_code == 200
        assert "total_jobs" in response.json()

        app.dependency_overrides[get_db] = _get_mock_db

    def test_top_skills(self):
        mock_db = self._get_db_with_scalar(50)

        def override_db():
            yield mock_db

        app.dependency_overrides[get_db] = override_db
        test_client = TestClient(app)

        response = test_client.get("/api/v1/stats/top-skills")
        assert response.status_code == 200
        assert "skills" in response.json()

        app.dependency_overrides[get_db] = _get_mock_db

    def test_top_locations(self):
        mock_db = self._get_db_with_scalar(50)

        def override_db():
            yield mock_db

        app.dependency_overrides[get_db] = override_db
        test_client = TestClient(app)

        response = test_client.get("/api/v1/stats/top-locations")
        assert response.status_code == 200
        assert "locations" in response.json()

        app.dependency_overrides[get_db] = _get_mock_db

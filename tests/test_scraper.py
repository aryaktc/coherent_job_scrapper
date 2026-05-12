"""
Tests for the scraper module.
Mocks HTTP requests to test parsing logic without hitting external services.
"""
import json
import pytest
from unittest.mock import patch, MagicMock
from src.scraper.parser import IndeedParser, GreenhouseParser, extract_skills


# ---------------------------------------------------------------------------
# Skills extraction
# ---------------------------------------------------------------------------

class TestExtractSkills:
    def test_extracts_known_skills(self):
        text = "We need a Python developer with AWS and Docker experience"
        skills = extract_skills(text)
        assert "python" in skills
        assert "aws" in skills
        assert "docker" in skills

    def test_returns_empty_for_no_match(self):
        assert extract_skills("No relevant skills here") == []

    def test_returns_empty_for_empty_string(self):
        assert extract_skills("") == []

    def test_returns_empty_for_none(self):
        assert extract_skills(None) == []

    def test_deduplicates(self):
        text = "Python python PYTHON developer"
        skills = extract_skills(text)
        assert skills.count("python") == 1

    def test_case_insensitive(self):
        text = "Experience with TensorFlow and KUBERNETES required"
        skills = extract_skills(text)
        assert "tensorflow" in skills
        assert "kubernetes" in skills

    def test_multiple_skills(self):
        text = "Full stack: React, Node.js, Docker, Kubernetes, AWS, GCP, SQL"
        skills = extract_skills(text)
        assert len(skills) >= 5


# ---------------------------------------------------------------------------
# Indeed parser
# ---------------------------------------------------------------------------

class TestIndeedParser:
    def _make_html(self, title="Software Engineer", company="TestCo", location="New York, NY"):
        return f"""
        <html><body>
        <div class="job_seen_beacon">
            <h2 class="jobTitle"><a href="/job/abc123" data-jk="abc123">{title}</a></h2>
            <span data-testid="company-name">{company}</span>
            <div data-testid="text-location">{location}</div>
            <div class="salary-snippet-container">$120K - $150K</div>
            <div class="job-snippet">Python AWS Docker experience required</div>
        </div>
        </body></html>
        """

    def test_parses_job_card(self):
        parser = IndeedParser()
        jobs = parser.parse(self._make_html(), "AI/ML")
        assert len(jobs) == 1
        assert jobs[0]["title"] == "Software Engineer"
        assert jobs[0]["company"] == "TestCo"
        assert jobs[0]["industry"] == "AI/ML"
        assert jobs[0]["source_platform"] == "indeed"

    def test_extracts_skills_from_description(self):
        parser = IndeedParser()
        jobs = parser.parse(self._make_html(), "AI/ML")
        assert "python" in jobs[0]["skills"]
        assert "aws" in jobs[0]["skills"]

    def test_handles_empty_html(self):
        parser = IndeedParser()
        jobs = parser.parse("<html><body></body></html>", "AI/ML")
        assert jobs == []

    def test_handles_missing_fields(self):
        html = """
        <html><body>
        <div class="job_seen_beacon">
            <h2 class="jobTitle"><a href="/job/xyz">Data Analyst</a></h2>
        </div>
        </body></html>
        """
        parser = IndeedParser()
        jobs = parser.parse(html, "Fintech")
        assert len(jobs) == 1
        assert jobs[0]["company"] is None
        assert jobs[0]["location"] is None


# ---------------------------------------------------------------------------
# Greenhouse parser
# ---------------------------------------------------------------------------

class TestGreenhouseParser:
    def _make_response(self):
        return {
            "jobs": [
                {
                    "id": 123,
                    "title": "ML Engineer",
                    "absolute_url": "https://boards.greenhouse.io/test/jobs/123",
                    "location": {"name": "San Francisco, CA"},
                    "updated_at": "2024-01-15T10:00:00Z",
                    "content": "<p>Python TensorFlow AWS experience</p>",
                },
                {
                    "id": 456,
                    "title": "Backend Developer",
                    "absolute_url": "https://boards.greenhouse.io/test/jobs/456",
                    "location": {"name": "Remote"},
                    "updated_at": "2024-02-01T12:00:00Z",
                    "content": "<p>Node.js Docker Kubernetes</p>",
                },
            ]
        }

    def test_parses_jobs(self):
        parser = GreenhouseParser()
        jobs = parser.parse(self._make_response(), "AI/ML", "testcompany")
        assert len(jobs) == 2
        assert jobs[0]["title"] == "ML Engineer"
        assert jobs[0]["source_platform"] == "greenhouse"

    def test_extracts_skills(self):
        parser = GreenhouseParser()
        jobs = parser.parse(self._make_response(), "AI/ML", "testcompany")
        assert "python" in jobs[0]["skills"]
        assert "tensorflow" in jobs[0]["skills"]

    def test_handles_empty_response(self):
        parser = GreenhouseParser()
        jobs = parser.parse({"jobs": []}, "AI/ML", "test")
        assert jobs == []

    def test_handles_missing_location(self):
        data = {"jobs": [{"id": 1, "title": "Test", "content": ""}]}
        parser = GreenhouseParser()
        jobs = parser.parse(data, "AI/ML", "test")
        assert len(jobs) == 1
        assert jobs[0]["location"] is None


# ---------------------------------------------------------------------------
# Fetcher (mocked HTTP)
# ---------------------------------------------------------------------------

class TestFetcherWithMocks:
    @patch("src.scraper.fetcher.requests.get")
    def test_greenhouse_adapter_fetches(self, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"jobs": [{"id": 1, "title": "Test Engineer", "content": "Python", "location": {"name": "NYC"}}]}
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        from src.scraper.fetcher import GreenhouseAdapter
        adapter = GreenhouseAdapter()
        jobs = adapter._fetch_board("testboard", "AI/ML")
        assert len(jobs) >= 1

    @patch("src.scraper.fetcher.requests.get")
    def test_greenhouse_handles_404(self, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_get.return_value = mock_response

        from src.scraper.fetcher import GreenhouseAdapter
        adapter = GreenhouseAdapter()
        jobs = adapter._fetch_board("nonexistent", "AI/ML")
        assert jobs == []

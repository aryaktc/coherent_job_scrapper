"""
Tests for the cleaning pipeline.
Tests title normalization, location normalization, salary parsing, and deduplication.
"""
import pytest
from src.cleaning.transform import CleaningPipeline


@pytest.fixture
def pipeline():
    return CleaningPipeline()


@pytest.fixture
def raw_jobs():
    return [
        {
            "title": "Sr Software Engineer",
            "company": "TestCo",
            "industry": "AI/ML",
            "location": "Bengaluru",
            "salary_text": "₹12L - ₹18L",
            "skills": ["python", "aws"],
            "source": "https://example.com/1",
            "source_platform": "indeed",
            "job_url": "https://example.com/1",
            "posted_at": None,
            "scraped_at": "2024-01-01T00:00:00+00:00",
        },
        {
            "title": "Senior SWE",
            "company": "AnotherCo",
            "industry": "Fintech",
            "location": "NYC",
            "salary_text": "$120K - $150K",
            "skills": ["react", "node.js"],
            "source": "https://example.com/2",
            "source_platform": "greenhouse",
            "job_url": "https://example.com/2",
            "posted_at": None,
            "scraped_at": "2024-01-01T00:00:00+00:00",
        },
    ]


# ---------------------------------------------------------------------------
# Title normalization
# ---------------------------------------------------------------------------

class TestTitleNormalization:
    def test_sr_software_engineer(self, pipeline):
        import pandas as pd
        df = pd.DataFrame([{"title": "Sr Software Engineer"}])
        result = pipeline._normalize_titles(df)
        assert "software engineer" in result["normalized_title"].iloc[0].lower()

    def test_senior_swe(self, pipeline):
        import pandas as pd
        df = pd.DataFrame([{"title": "Senior SWE"}])
        result = pipeline._normalize_titles(df)
        assert "software engineer" in result["normalized_title"].iloc[0].lower()

    def test_software_engineer_ii(self, pipeline):
        import pandas as pd
        df = pd.DataFrame([{"title": "Software Engineer II"}])
        result = pipeline._normalize_titles(df)
        assert "software engineer" in result["normalized_title"].iloc[0].lower()

    def test_none_title(self, pipeline):
        import pandas as pd
        df = pd.DataFrame([{"title": None}])
        result = pipeline._normalize_titles(df)
        assert result["normalized_title"].iloc[0] is None


# ---------------------------------------------------------------------------
# Location normalization
# ---------------------------------------------------------------------------

class TestLocationNormalization:
    def test_bengaluru_to_bangalore(self, pipeline):
        import pandas as pd
        df = pd.DataFrame([{"location": "Bengaluru"}])
        result = pipeline._normalize_locations(df)
        assert result["normalized_location"].iloc[0] == "Bangalore"

    def test_nyc_to_new_york(self, pipeline):
        import pandas as pd
        df = pd.DataFrame([{"location": "NYC"}])
        result = pipeline._normalize_locations(df)
        assert result["normalized_location"].iloc[0] == "New York"

    def test_blr_to_bangalore(self, pipeline):
        import pandas as pd
        df = pd.DataFrame([{"location": "BLR"}])
        result = pipeline._normalize_locations(df)
        assert result["normalized_location"].iloc[0] == "Bangalore"

    def test_sf_to_san_francisco(self, pipeline):
        import pandas as pd
        df = pd.DataFrame([{"location": "SF"}])
        result = pipeline._normalize_locations(df)
        assert result["normalized_location"].iloc[0] == "San Francisco"

    def test_none_location(self, pipeline):
        import pandas as pd
        df = pd.DataFrame([{"location": None}])
        result = pipeline._normalize_locations(df)
        assert result["normalized_location"].iloc[0] is None


# ---------------------------------------------------------------------------
# Salary parsing
# ---------------------------------------------------------------------------

class TestSalaryParsing:
    def test_indian_lakh_format(self, pipeline):
        result = pipeline._parse_salary_string("₹12L - ₹18L")
        assert result == (1200000, 1800000)

    def test_usd_k_format(self, pipeline):
        result = pipeline._parse_salary_string("$120K - $150K")
        assert result == (120000, 150000)

    def test_full_usd_format(self, pipeline):
        result = pipeline._parse_salary_string("$120,000 - $150,000")
        assert result == (120000, 150000)

    def test_none_salary(self, pipeline):
        result = pipeline._parse_salary_string(None)
        assert result is None

    def test_empty_salary(self, pipeline):
        result = pipeline._parse_salary_string("")
        assert result is None

    def test_single_lakh(self, pipeline):
        result = pipeline._parse_salary_string("₹15L")
        assert result == (1500000, 1500000)


# ---------------------------------------------------------------------------
# Deduplication
# ---------------------------------------------------------------------------

class TestDeduplication:
    def test_removes_duplicate_urls(self, pipeline):
        import pandas as pd
        df = pd.DataFrame([
            {"job_url": "https://example.com/1", "title": "Job A"},
            {"job_url": "https://example.com/1", "title": "Job A Duplicate"},
            {"job_url": "https://example.com/2", "title": "Job B"},
        ])
        result = pipeline._deduplicate(df)
        assert len(result) == 2

    def test_drops_null_urls(self, pipeline):
        import pandas as pd
        df = pd.DataFrame([
            {"job_url": "https://example.com/1", "title": "Job A"},
            {"job_url": None, "title": "No URL"},
        ])
        result = pipeline._deduplicate(df)
        assert len(result) == 1


# ---------------------------------------------------------------------------
# Full pipeline
# ---------------------------------------------------------------------------

class TestFullPipeline:
    def test_end_to_end(self, pipeline, raw_jobs):
        result = pipeline.run(raw_jobs)
        assert len(result) == 2
        assert "normalized_title" in result.columns
        assert "normalized_location" in result.columns
        assert "salary_min" in result.columns
        assert "salary_max" in result.columns

    def test_empty_input(self, pipeline):
        result = pipeline.run([])
        assert result.empty

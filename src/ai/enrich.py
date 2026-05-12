"""
AI-powered enrichment layer using OpenAI API.

Provides optional intelligence features:
- Industry trend summaries
- Skill demand analysis
- Labor-market signal generation
- Executive briefings

Gracefully degrades when OPENAI_API_KEY is not configured —
returns pre-built fallback insights instead.
"""

from __future__ import annotations

import os
from typing import Any, Optional

from dotenv import load_dotenv

from src.utils.logger import get_logger

load_dotenv()

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
MODEL = "gpt-4o-mini"
MAX_TOKENS = 1024


# ---------------------------------------------------------------------------
# AI Enricher
# ---------------------------------------------------------------------------

class AIEnricher:
    """
    Generates AI-powered labor-market insights.

    If ``OPENAI_API_KEY`` is not set, falls back to rule-based
    summaries derived from raw statistics.
    """

    def __init__(self) -> None:
        self._client = None

        if OPENAI_API_KEY and OPENAI_API_KEY != "sk-your-openai-api-key-here":
            try:
                from openai import OpenAI

                self._client = OpenAI(api_key=OPENAI_API_KEY)
                logger.info("OpenAI client initialized for AI enrichment.")
            except ImportError:
                logger.warning("openai package not installed. AI enrichment disabled.")
            except Exception as exc:
                logger.error(f"Failed to initialize OpenAI client: {exc}")
        else:
            logger.info(
                "OPENAI_API_KEY not configured. Using rule-based fallback insights."
            )

    @property
    def is_available(self) -> bool:
        """Whether the OpenAI client is configured and ready."""
        return self._client is not None

    # ------------------------------------------------------------------
    # Public methods
    # ------------------------------------------------------------------

    def generate_trend_summary(
        self,
        stats: dict[str, Any],
    ) -> str:
        """
        Generate a natural-language summary of current hiring trends.

        Parameters
        ----------
        stats : dict
            Hiring statistics (industry counts, top skills, etc.)

        Returns
        -------
        str
            Human-readable trend summary.
        """
        if self.is_available:
            return self._openai_trend_summary(stats)
        return self._fallback_trend_summary(stats)

    def generate_skill_analysis(
        self,
        top_skills: list[dict[str, Any]],
    ) -> str:
        """
        Generate analysis of skill demand patterns.

        Parameters
        ----------
        top_skills : list[dict]
            List of {"skill": str, "count": int} dicts.

        Returns
        -------
        str
        """
        if self.is_available:
            return self._openai_skill_analysis(top_skills)
        return self._fallback_skill_analysis(top_skills)

    def generate_market_signals(
        self,
        industry_data: list[dict[str, Any]],
    ) -> list[dict[str, str]]:
        """
        Generate actionable market signals for analysts.

        Returns
        -------
        list[dict]
            List of {"signal": str, "insight": str, "confidence": str} dicts.
        """
        if self.is_available:
            return self._openai_market_signals(industry_data)
        return self._fallback_market_signals(industry_data)

    def generate_executive_briefing(
        self,
        stats: dict[str, Any],
        top_skills: list[dict[str, Any]],
        top_locations: list[dict[str, Any]],
    ) -> str:
        """
        Generate a comprehensive executive briefing.

        Parameters
        ----------
        stats : dict
            Overall platform statistics.
        top_skills : list[dict]
            Top skills data.
        top_locations : list[dict]
            Top locations data.

        Returns
        -------
        str
            Formatted executive briefing.
        """
        if self.is_available:
            return self._openai_executive_briefing(stats, top_skills, top_locations)
        return self._fallback_executive_briefing(stats, top_skills, top_locations)

    # ------------------------------------------------------------------
    # OpenAI-powered methods
    # ------------------------------------------------------------------

    def _openai_trend_summary(self, stats: dict[str, Any]) -> str:
        """Call OpenAI to generate trend summary."""
        prompt = f"""You are a senior labor-market analyst at a top consulting firm.
Analyze the following hiring data and produce a concise, insightful executive summary
focusing on industry momentum, key patterns, and actionable takeaways.

Data:
{_format_stats(stats)}

Write 3-4 paragraphs. Use professional language suitable for investment analysts."""

        return self._call_openai(prompt)

    def _openai_skill_analysis(self, top_skills: list[dict[str, Any]]) -> str:
        """Call OpenAI to analyze skill demand."""
        skills_text = "\n".join(
            f"- {s['skill']}: {s['count']} mentions" for s in top_skills[:20]
        )
        prompt = f"""Analyze these top in-demand skills from job postings across AI/ML,
Fintech, Healthcare, and Cybersecurity industries:

{skills_text}

Identify:
1. Cross-industry skill patterns
2. Emerging technology trends
3. Skill clusters (e.g., cloud + containers)
4. Implications for workforce development

Write 3-4 concise paragraphs for an analyst audience."""

        return self._call_openai(prompt)

    def _openai_market_signals(
        self, industry_data: list[dict[str, Any]]
    ) -> list[dict[str, str]]:
        """Call OpenAI to generate market signals."""
        data_text = "\n".join(
            f"- {d.get('industry', 'Unknown')}: {d.get('total_jobs', 0)} total, "
            f"{d.get('recent_jobs', 0)} recent, growth: {d.get('growth_rate_pct', 'N/A')}%"
            for d in industry_data
        )

        prompt = f"""Based on this hiring activity data:

{data_text}

Generate exactly 4 actionable market signals for investment analysts.
For each signal provide:
- signal: A short title (e.g., "AI/ML Talent War Intensifying")
- insight: 1-2 sentence explanation
- confidence: "high", "medium", or "low"

Return as a bullet-point list with clear labels."""

        result = self._call_openai(prompt)

        # Parse into structured signals
        signals = []
        for line in result.split("\n"):
            line = line.strip()
            if line.startswith("- signal:") or line.startswith("Signal:"):
                signals.append({"signal": line, "insight": "", "confidence": "medium"})
            elif signals and ("insight:" in line.lower()):
                signals[-1]["insight"] = line
            elif signals and ("confidence:" in line.lower()):
                signals[-1]["confidence"] = line.split(":")[-1].strip().lower()

        return signals if signals else self._fallback_market_signals(industry_data)

    def _openai_executive_briefing(
        self,
        stats: dict[str, Any],
        top_skills: list[dict[str, Any]],
        top_locations: list[dict[str, Any]],
    ) -> str:
        """Call OpenAI for comprehensive executive briefing."""
        skills_text = ", ".join(s["skill"] for s in top_skills[:10])
        locations_text = ", ".join(l["location"] for l in top_locations[:10])

        prompt = f"""Write a comprehensive executive briefing on the labor market
based on this data:

Overview: {_format_stats(stats)}
Top Skills: {skills_text}
Top Locations: {locations_text}

Structure:
1. Market Overview (2-3 sentences)
2. Key Trends (bullet points)
3. Risk Factors (bullet points)
4. Recommendations (bullet points)

Target audience: C-suite at consulting/investment firms."""

        return self._call_openai(prompt)

    def _call_openai(self, prompt: str) -> str:
        """Make a single OpenAI API call with error handling."""
        try:
            response = self._client.chat.completions.create(
                model=MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert labor-market analyst. "
                        "Provide data-driven, actionable insights.",
                    },
                    {"role": "user", "content": prompt},
                ],
                max_tokens=MAX_TOKENS,
                temperature=0.7,
            )
            return response.choices[0].message.content.strip()
        except Exception as exc:
            logger.error(f"OpenAI API call failed: {exc}")
            return "⚠️ AI analysis temporarily unavailable. Please try again later."

    # ------------------------------------------------------------------
    # Rule-based fallbacks
    # ------------------------------------------------------------------

    def _fallback_trend_summary(self, stats: dict[str, Any]) -> str:
        """Generate trend summary from raw statistics."""
        total = stats.get("total_jobs", 0)
        industries = stats.get("industries", [])

        if not industries:
            return "Insufficient data for trend analysis. Run the scraper to collect more data."

        top_industry = max(industries, key=lambda x: x.get("total_jobs", 0))
        summary_lines = [
            f"**Market Overview**: The platform is tracking **{total:,}** job postings "
            f"across {len(industries)} target industries.",
            "",
            f"**Leading Sector**: {top_industry.get('industry', 'Unknown')} dominates with "
            f"{top_industry.get('total_jobs', 0):,} active listings, representing "
            f"strong employer demand in this space.",
        ]

        for ind in industries:
            growth = ind.get("growth_rate_pct")
            if growth and growth > 0:
                summary_lines.append(
                    f"\n📈 **{ind['industry']}** shows {growth}% growth in new postings "
                    f"over the past 30 days."
                )
            elif growth and growth < 0:
                summary_lines.append(
                    f"\n📉 **{ind['industry']}** saw a {abs(growth)}% decline in posting "
                    f"velocity — worth monitoring."
                )

        return "\n".join(summary_lines)

    def _fallback_skill_analysis(self, top_skills: list[dict[str, Any]]) -> str:
        """Generate skill analysis from counts."""
        if not top_skills:
            return "No skill data available. Run the pipeline to populate data."

        top_5 = top_skills[:5]
        skills_list = ", ".join(f"**{s['skill']}** ({s['count']})" for s in top_5)

        return (
            f"**Top In-Demand Skills**: {skills_list}\n\n"
            "These skills reflect current employer priorities across AI/ML, Fintech, "
            "Healthcare, and Cybersecurity. Cloud infrastructure (AWS, GCP, Azure) and "
            "containerization (Docker, Kubernetes) skills frequently appear together, "
            "indicating a strong trend toward cloud-native engineering."
        )

    def _fallback_market_signals(
        self, industry_data: list[dict[str, Any]]
    ) -> list[dict[str, str]]:
        """Generate basic market signals from industry data."""
        signals = [
            {
                "signal": "Cross-Industry Cloud Adoption",
                "insight": "Cloud skills (AWS, GCP, Azure) appear across all tracked "
                "industries, signaling universal digital transformation.",
                "confidence": "high",
            },
            {
                "signal": "AI/ML Talent Premium",
                "insight": "AI/ML roles consistently show higher salary ranges and "
                "broader skill requirements compared to other sectors.",
                "confidence": "medium",
            },
            {
                "signal": "Security-First Hiring",
                "insight": "Cybersecurity hiring often co-occurs with cloud and "
                "DevOps roles, indicating integrated security practices.",
                "confidence": "medium",
            },
            {
                "signal": "Healthcare Digitization Wave",
                "insight": "Healthcare tech postings increasingly require software "
                "engineering and data skills, not just clinical expertise.",
                "confidence": "medium",
            },
        ]
        return signals

    def _fallback_executive_briefing(
        self,
        stats: dict[str, Any],
        top_skills: list[dict[str, Any]],
        top_locations: list[dict[str, Any]],
    ) -> str:
        """Generate executive briefing from raw data."""
        total = stats.get("total_jobs", 0)
        skills_text = ", ".join(s["skill"] for s in top_skills[:5]) if top_skills else "N/A"
        locations_text = ", ".join(l["location"] for l in top_locations[:5]) if top_locations else "N/A"

        return f"""## Executive Briefing — Labor Market Intelligence

### Market Overview
The Hiring Intelligence Platform is currently tracking **{total:,}** active job postings
across AI/ML, Fintech, Healthcare, and Cybersecurity sectors.

### Key Trends
- **Most demanded skills**: {skills_text}
- **Top hiring locations**: {locations_text}
- Cloud and container technologies are universal requirements
- AI/ML roles command premium compensation

### Risk Factors
- Rapid AI adoption may create short-term talent bottlenecks
- Regulatory uncertainty in Healthcare and Fintech may slow hiring
- Geographic concentration in major tech hubs persists

### Recommendations
- Monitor AI/ML hiring velocity as a leading indicator of enterprise adoption
- Track cybersecurity headcount growth as a proxy for regulatory preparedness
- Evaluate fintech hiring patterns for early signals of market consolidation
"""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _format_stats(stats: dict[str, Any]) -> str:
    """Format stats dict into readable text for prompts."""
    lines = [f"Total Jobs: {stats.get('total_jobs', 0)}"]
    for ind in stats.get("industries", []):
        lines.append(
            f"- {ind.get('industry', '?')}: {ind.get('total_jobs', 0)} total, "
            f"{ind.get('recent_jobs', 0)} recent (30d), "
            f"growth: {ind.get('growth_rate_pct', 'N/A')}%"
        )
    return "\n".join(lines)

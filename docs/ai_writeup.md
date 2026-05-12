# AI Layer — Hiring Intelligence Platform

## Overview

The AI enrichment layer (`src/ai/enrich.py`) adds intelligence on top of the
structured hiring data by generating natural-language insights for analysts.

## Architecture

The `AIEnricher` class provides a **dual-mode architecture**:

1. **OpenAI Mode** — When `OPENAI_API_KEY` is configured, uses GPT-4o-mini for
   high-quality natural-language analysis.
2. **Rule-Based Fallback** — When the API key is absent, generates insights from
   raw statistics using templates and heuristics.

This ensures the platform is always functional, regardless of API availability.

## Capabilities

### 1. Trend Summaries
Analyzes hiring data across industries to identify:
- Which sectors are growing fastest
- Where hiring velocity is changing
- Key patterns in the data

### 2. Skill Demand Analysis
Examines the top skills to identify:
- Cross-industry skill patterns
- Emerging technology trends
- Skill clusters (e.g., cloud + containers)

### 3. Market Signals
Generates actionable signals for investment analysts:
- Each signal includes a title, insight, and confidence level
- Useful for identifying leading indicators

### 4. Executive Briefings
Comprehensive reports covering:
- Market overview
- Key trends
- Risk factors
- Recommendations

## Prompt Engineering

The OpenAI prompts are designed for a **professional analyst audience**:

- System prompt: "You are an expert labor-market analyst"
- Temperature: 0.7 (balanced creativity/accuracy)
- Max tokens: 1024 (concise outputs)
- Model: gpt-4o-mini (cost-effective, high quality)

## Fallback Strategy

The rule-based fallback generates structured insights from:
- Job count aggregations
- Growth rate calculations
- Pre-written analytical templates
- Industry-specific heuristics

## Configuration

```env
# Set to enable AI mode
OPENAI_API_KEY=sk-your-key-here

# Leave empty or unset for rule-based fallback
OPENAI_API_KEY=
```

## Cost Considerations

- GPT-4o-mini: ~$0.15 per 1M input tokens, ~$0.60 per 1M output tokens
- Typical pipeline run generates 4 API calls ≈ $0.01
- Monthly cost at 4 runs/day ≈ $1.20

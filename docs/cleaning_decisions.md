# Cleaning Decisions — Hiring Intelligence Platform

This document records all data normalization decisions made in the cleaning pipeline
(`src/cleaning/transform.py`).

## 1. Title Normalization

### Problem
Job titles vary wildly across companies and platforms:
- "Sr Software Engineer", "Senior SWE", "Software Engineer II" → all mean the same role
- Seniority prefixes and level suffixes add noise to analytics

### Decision
Strip seniority prefixes (Sr, Senior, Junior, Lead, Principal, Staff) and level
suffixes (I, II, III, IV, 1-4) to produce canonical role names.

### Mappings Applied
| Raw Title Patterns | Normalized To |
|---|---|
| Sr/Senior/Lead/Principal Software Engineer | Software Engineer |
| SWE, Software Dev | Software Engineer |
| Software Engineer I/II/III/IV | Software Engineer |
| Data Scientist I/II | Data Scientist |
| ML Engineer, Machine Learning Engineer | Machine Learning Engineer |
| DevOps Engineer, SRE | DevOps Engineer |
| Security Engineer, InfoSec Engineer | Security Engineer |
| UI/UX Designer, Product Designer | Product Designer |

### Trade-offs
- Loses seniority information (acceptable for trend analysis)
- May over-normalize niche titles
- Title-cased output for display consistency

## 2. Location Normalization

### Problem
Locations appear in many formats:
- "Bengaluru", "Bangalore Karnataka", "BLR" → same city
- "NYC", "New York, NY", "Manhattan, NY" → same city
- "Remote", "Work from Home", "Anywhere" → same concept

### Decision
Map known aliases to canonical city names. Unknown locations are title-cased.

### Key Mappings
| Raw | Normalized |
|---|---|
| Bengaluru, BLR, Bangalore Karnataka | Bangalore |
| NYC, New York NY, Manhattan NY | New York |
| SF, San Francisco CA | San Francisco |
| Gurgaon | Gurugram |
| Remote, Work from Home, Anywhere | Remote |

### Trade-offs
- Only covers pre-defined city aliases
- Unknown locations pass through title-cased
- US/India/UK focused (primary markets)

## 3. Salary Parsing

### Problem
Salary strings come in diverse formats:
- Indian: "₹12L - ₹18L", "₹15 LPA"
- US: "$120K - $150K", "$120,000 - $150,000"
- Often missing entirely

### Decision
Parse using regex patterns into (salary_min, salary_max) integers in local currency.

### Supported Formats
| Format | Example | Result |
|---|---|---|
| ₹ Lakh range | ₹12L - ₹18L | (1200000, 1800000) |
| ₹ Single lakh | ₹15L | (1500000, 1500000) |
| $ Thousand range | $120K - $150K | (120000, 150000) |
| $ Full numeric | $120,000 - $150,000 | (120000, 150000) |

### Trade-offs
- Does not convert between currencies
- Hourly/daily rates (< $10,000) are filtered out
- Missing salaries stored as NULL (not imputed)

## 4. Skills Extraction

### Problem
Skills must be extracted from unstructured text (titles + descriptions).

### Decision
Keyword matching against a curated list of 40+ technology skills.
Short keywords (≤2 chars like "R") use word-boundary regex to avoid false positives.

### Trade-offs
- Only detects pre-defined skills (no NLP/ML-based extraction)
- Case-insensitive matching
- Skills stored as lowercase JSON arrays for consistent querying

## 5. Deduplication

### Problem
Same job may appear across multiple scrape runs or search queries.

### Decision
Deduplicate on `job_url` (keep first occurrence).
Records without a `job_url` are dropped entirely.

### Trade-offs
- Relies on URL stability (Indeed URLs may change)
- Cross-platform duplicates (same job on Indeed and Greenhouse) are NOT merged

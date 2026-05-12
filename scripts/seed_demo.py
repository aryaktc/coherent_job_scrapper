"""
Load deterministic demo jobs into PostgreSQL (UPSERT).

Usage::
    python scripts/seed_demo.py
    python scripts/seed_demo.py --count 250
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from src.cleaning.transform import CleaningPipeline  # noqa: E402
from src.data.demo_jobs import generate_demo_jobs  # noqa: E402
from src.database.loader import upsert_jobs  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description="Seed demo job postings.")
    p.add_argument("--count", type=int, default=220, help="Number of synthetic jobs")
    args = p.parse_args()

    raw = generate_demo_jobs(args.count)
    pipeline = CleaningPipeline()
    df = pipeline.run(raw)
    if df.empty:
        print("Cleaning produced no rows.", file=sys.stderr)
        sys.exit(1)

    result = upsert_jobs(df)
    print(result)


if __name__ == "__main__":
    main()

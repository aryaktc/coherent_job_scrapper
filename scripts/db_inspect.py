"""
CLI: print database health / row counts (requires ``DATABASE_URL``).

Usage::
    python scripts/db_inspect.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from src.database.db import get_engine  # noqa: E402
from src.database.health import check_database  # noqa: E402


def main() -> None:
    try:
        eng = get_engine()
    except RuntimeError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
        sys.exit(2)

    report = check_database(eng)
    print(json.dumps(report, indent=2, default=str))
    sys.exit(0 if report.get("ok") else 1)


if __name__ == "__main__":
    main()

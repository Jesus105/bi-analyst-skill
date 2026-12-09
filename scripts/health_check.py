"""CLI silent-failure monitor for the BI warehouse.

Exits 0 if all CRITICAL checks pass; exits 1 if any critical anomaly is detected
(stale data, grain fan-out duplicates, impossible conversion rates, P&L sign flips,
or accounting reconciliation breaks).
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

import duckdb

from bi_analyst.monitor import run_warehouse_health_checks

DEFAULT_DB = Path(__file__).resolve().parent.parent / "data" / "demo_bi.duckdb"


def main() -> int:
    parser = argparse.ArgumentParser(description="Run silent-failure warehouse health checks.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="Path to DuckDB database")
    parser.add_argument(
        "--as-of",
        type=str,
        default="2026-09-30",
        help="Reference date YYYY-MM-DD for freshness SLA check",
    )
    args = parser.parse_args()

    if not args.db.exists():
        print(f"🔴 FAIL: Database not found at {args.db}. Run scripts/seed_demo_warehouse.py first.")
        return 1

    ref_date = date.fromisoformat(args.as_of)
    con = duckdb.connect(str(args.db), read_only=True)
    try:
        report = run_warehouse_health_checks(con, reference_date=ref_date)
    finally:
        con.close()

    print(report.to_markdown())
    if not report.all_passed:
        print(f"\n🔴 Health check FAILED with {len(report.failures)} failing check(s).")
        return 1

    print(f"\n✅ All {len(report.checks)} silent-failure monitors passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

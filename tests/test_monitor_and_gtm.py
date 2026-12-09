"""Tests for silent-failure monitors (freshness, fan-out, bounds) & GTM alert detectors."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import duckdb

from bi_analyst.approval_gate import ApprovalGate, ApprovalStatus
from bi_analyst.gtm_alerts import (
    detect_expansion_signals,
    detect_renewal_risks,
    detect_unfollowed_calls,
    stage_gtm_actions_behind_gate,
)
from bi_analyst.monitor import (
    check_freshness,
    check_grain_uniqueness,
    check_ratio_bounds,
    run_warehouse_health_checks,
)


def test_healthy_demo_warehouse_passes_all_monitors(demo_db_path: Path) -> None:
    con = duckdb.connect(str(demo_db_path), read_only=True)
    try:
        report = run_warehouse_health_checks(con, reference_date=date(2026, 9, 30))
    finally:
        con.close()

    assert report.all_passed is True
    assert report.failures == []


def test_monitors_catch_silent_failures_in_corrupted_warehouse(tmp_path: Path) -> None:
    db = tmp_path / "corrupt.duckdb"
    con = duckdb.connect(str(db))
    con.execute(
        """
        CREATE TABLE fct_revenue_daily AS
        SELECT DATE '2026-08-01' AS order_date, 'Enterprise' AS segment,
               12 AS won_deals, 10 AS closed_opps
        UNION ALL
        SELECT DATE '2026-08-01', 'Enterprise', 5, 10
        """
    )
    # 1. Stale data (>2d lag vs Sep 30)
    fresh = check_freshness(con, "fct_revenue_daily", "order_date", date(2026, 9, 30), max_lag_days=2)
    assert fresh.passed is False

    # 2. Grain fan-out duplicate key
    grain = check_grain_uniqueness(con, "fct_revenue_daily", ["order_date", "segment"])
    assert grain.passed is False

    # 3. Impossible ratio (won_deals 12 / closed_opps 10 > 1.0)
    bounds = check_ratio_bounds(con, "fct_revenue_daily", "won_deals", "closed_opps", "win_rate")
    assert bounds.passed is False
    con.close()


def test_gtm_alerts_and_hitl_staging(demo_db_path: Path) -> None:
    con = duckdb.connect(str(demo_db_path), read_only=True)
    try:
        accounts = con.execute("SELECT * FROM crm_accounts_health").fetchdf()
        calls = con.execute("SELECT * FROM crm_sales_calls").fetchdf()
    finally:
        con.close()

    risks = detect_renewal_risks(accounts)
    expansions = detect_expansion_signals(accounts)
    missed_calls = detect_unfollowed_calls(calls, sla_hours=48.0)

    assert len(risks) == 3
    assert risks[0].account_name == "Meridian Freight Systems"
    assert risks[0].severity == "CRITICAL"

    assert len(expansions) == 3
    assert expansions[0].account_name == "Northwind BioLabs"

    assert len(missed_calls) == 3
    assert all(c.hours_since_call >= 48.0 for c in missed_calls)

    gate = ApprovalGate()
    proposals = stage_gtm_actions_behind_gate(gate, risks, missed_calls)
    assert len(proposals) == len(risks) + len(missed_calls)
    assert all(p.status == ApprovalStatus.PENDING_APPROVAL for p in proposals)

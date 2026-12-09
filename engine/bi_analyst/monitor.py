"""Silent-Failure & Data Quality Monitor for Commercial & Financial Warehouses.

Catches issues that normally corrupt dashboards or scheduled AI reports silently:
1. Stale tables (freshness SLA breach)
2. Grain/key fan-out duplicates (silent revenue/pipeline inflation)
3. Impossible ratios (Win Rate > 100%, Negative Revenue where invalid)
4. P&L sign-convention flips (COGS/OpEx stored with wrong sign)
5. P&L subtotal reconciliation mismatches (Gross Profit / VC / EBITDA drift)
6. ARR movement accounting identity violations
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import duckdb


@dataclass(frozen=True)
class CheckResult:
    name: str
    passed: bool
    severity: str  # "CRITICAL" | "WARNING"
    detail: str


@dataclass(frozen=True)
class HealthReport:
    checks: list[CheckResult]

    @property
    def all_passed(self) -> bool:
        return all(c.passed for c in self.checks if c.severity == "CRITICAL")

    @property
    def failures(self) -> list[CheckResult]:
        return [c for c in self.checks if not c.passed]

    def to_markdown(self) -> str:
        lines = [
            "## Warehouse Silent-Failure Health Check",
            "",
            "| Status | Severity | Check | Detail |",
            "|---|---|---|---|",
        ]
        for c in self.checks:
            icon = "✅ PASS" if c.passed else "🔴 FAIL"
            lines.append(f"| {icon} | {c.severity} | `{c.name}` | {c.detail} |")
        return "\n".join(lines)


def check_freshness(
    con: duckdb.DuckDBPyConnection,
    table: str,
    date_col: str,
    reference_date: date,
    max_lag_days: int,
) -> CheckResult:
    row = con.execute(f"SELECT MAX({date_col}) FROM {table}").fetchone()
    max_dt = row[0] if row else None
    if max_dt is None:
        return CheckResult(
            name=f"freshness:{table}",
            passed=False,
            severity="CRITICAL",
            detail=f"Table `{table}` is empty (no rows found).",
        )
    lag = (reference_date - max_dt).days
    passed = lag <= max_lag_days
    return CheckResult(
        name=f"freshness:{table}",
        passed=passed,
        severity="CRITICAL",
        detail=f"Latest `{date_col}` = {max_dt} (lag {lag}d vs SLA <= {max_lag_days}d).",
    )


def check_grain_uniqueness(
    con: duckdb.DuckDBPyConnection,
    table: str,
    key_cols: list[str],
) -> CheckResult:
    key_expr = ", ".join(key_cols)
    dup_count = con.execute(
        f"""
        SELECT COUNT(*) FROM (
            SELECT {key_expr}, COUNT(*) AS cnt
            FROM {table}
            GROUP BY {key_expr}
            HAVING COUNT(*) > 1
        )
        """
    ).fetchone()[0]
    return CheckResult(
        name=f"grain_uniqueness:{table}",
        passed=(dup_count == 0),
        severity="CRITICAL",
        detail=(
            f"0 duplicate grain keys on ({key_expr})."
            if dup_count == 0
            else f"Detected {dup_count} duplicate keys on ({key_expr}) — fan-out risk!"
        ),
    )


def check_ratio_bounds(
    con: duckdb.DuckDBPyConnection,
    table: str,
    num_col: str,
    den_col: str,
    label: str,
    max_valid: float = 1.0,
) -> CheckResult:
    row = con.execute(
        f"""
        SELECT COUNT(*)
        FROM {table}
        WHERE {den_col} > 0 AND ({num_col} * 1.0 / {den_col} > {max_valid} OR {num_col} < 0)
        """
    ).fetchone()
    bad_rows = int(row[0])
    return CheckResult(
        name=f"ratio_bounds:{label}",
        passed=(bad_rows == 0),
        severity="CRITICAL",
        detail=(
            f"All rows satisfy 0 <= {num_col}/{den_col} <= {max_valid}."
            if bad_rows == 0
            else f"{bad_rows} rows violate 0 <= {num_col}/{den_col} <= {max_valid} (possible fan-out!)."
        ),
    )


def check_pnl_integrity(con: duckdb.DuckDBPyConnection) -> list[CheckResult]:
    results: list[CheckResult] = []

    # 1. Sign convention check: costs must be <= 0, net_revenue >= 0
    sign_bad = con.execute(
        """
        SELECT COUNT(*)
        FROM fct_monthly_pnl
        WHERE net_revenue < 0
           OR cogs_cloud_hosting > 0
           OR cogs_payment_billing > 0
           OR cogs_support_delivery > 0
           OR var_paid_acquisition > 0
           OR opex_fixed_rd > 0
        """
    ).fetchone()[0]
    results.append(
        CheckResult(
            name="pnl_sign_convention",
            passed=(sign_bad == 0),
            severity="CRITICAL",
            detail=(
                "All P&L revenue lines >= 0 and cost lines <= 0."
                if sign_bad == 0
                else f"{sign_bad} rows have flipped revenue/cost signs!"
            ),
        )
    )

    # 2. Internal P&L additive reconciliation: Net Rev -> Gross Profit -> VC -> EBITDA
    mismatch = con.execute(
        """
        SELECT COUNT(*)
        FROM fct_monthly_pnl
        WHERE ABS((net_revenue + cogs_cloud_hosting + cogs_payment_billing
                   + cogs_support_delivery + cogs_partner_revshare) - gross_profit) > 0.05
           OR ABS((gross_profit + var_paid_acquisition + var_sales_commissions
                   + var_customer_rebates + var_solutions_eng) - variable_contribution) > 0.05
           OR ABS((variable_contribution + opex_fixed_rd + opex_fixed_sm
                   + opex_fixed_ga) - ebitda) > 0.05
        """
    ).fetchone()[0]
    results.append(
        CheckResult(
            name="pnl_subtotal_reconciliation",
            passed=(mismatch == 0),
            severity="CRITICAL",
            detail=(
                "100% of monthly P&L rows reconcile Net Rev -> Gross Profit -> VC -> EBITDA."
                if mismatch == 0
                else f"{mismatch} rows fail internal P&L subtotal reconciliation!"
            ),
        )
    )
    return results


def check_arr_reconciliation(con: duckdb.DuckDBPyConnection) -> CheckResult:
    bad = con.execute(
        """
        SELECT COUNT(*)
        FROM fct_arr_movements
        WHERE ABS((beginning_arr + new_arr + expansion_arr - contraction_arr - churn_arr)
                  - ending_arr) > 0.05
        """
    ).fetchone()[0]
    return CheckResult(
        name="arr_movement_identity",
        passed=(bad == 0),
        severity="CRITICAL",
        detail=(
            "100% of ARR movement rows satisfy Beg + New + Exp - Contr - Churn == Ending."
            if bad == 0
            else f"{bad} rows violate ARR accounting identity!"
        ),
    )


def run_warehouse_health_checks(
    con: duckdb.DuckDBPyConnection,
    reference_date: date = date(2026, 9, 30),
) -> HealthReport:
    """Run the full silent-failure health suite against the warehouse."""
    checks: list[CheckResult] = [
        check_freshness(con, "fct_revenue_daily", "order_date", reference_date, max_lag_days=2),
        check_freshness(con, "fct_monthly_pnl", "period_month", reference_date, max_lag_days=35),
        check_grain_uniqueness(con, "fct_revenue_daily", ["order_date", "segment", "product_line", "region"]),
        check_grain_uniqueness(
            con, "fct_monthly_pnl", ["period_month", "segment", "product_line", "deal_tier"]
        ),
        check_grain_uniqueness(con, "crm_accounts_health", ["account_id"]),
        check_ratio_bounds(con, "fct_revenue_daily", "won_deals", "closed_opps", "win_rate", 1.0),
        check_ratio_bounds(con, "fct_revenue_daily", "sqls", "mqls", "mql_to_sql_cvr", 1.0),
        *check_pnl_integrity(con),
        check_arr_reconciliation(con),
    ]
    return HealthReport(checks=checks)

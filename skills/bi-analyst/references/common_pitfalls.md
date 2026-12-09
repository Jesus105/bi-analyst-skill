# Common Pitfalls & Self-Healing Regression Ledger

> **Engineering Philosophy:** *"When something breaks, fix the skill or workflow so it does not happen again — not only the single case."* Every item below represents a real failure mode that silently corrupts BI & FP&A reports if unchecked.

---

## 0. Blind SQL Without Schema Verification (Step 0 Violation)
- **Failure:** Guessing column aliases (`rev` instead of `net_revenue`, `tier` instead of `deal_tier`) wastes multiple retry loops or silently selects a wrong similarly named column.
- **Permanent Fix:** Always run `DESCRIBE <table>` / `bq show --schema` / check `schema_catalog_template.md` **before** writing aggregation SQL.

## 1. Join Fan-Out (Silent Revenue & Pipeline Inflation)
- **Failure:** Joining `crm_opportunities` (1 row/opp) directly to `crm_sales_calls` (N rows/opp) or `billing_invoices` (M rows/account) multiplies `arr_amount` by N — producing plausible-looking but wildly inflated pipeline or revenue totals.
- **Permanent Fix:** Always pre-aggregate child tables to the parent grain in a CTE (`GROUP BY opportunity_id`) before joining, AND run `monitor.check_fanout()` comparing pre-join vs post-join totals (`diff == 0.0`).

## 2. Averaging Pre-Computed Ratios (`AVG(margin_pct)`, `AVG(win_rate)`, `AVG(acv)`)
- **Failure:** Taking the unweighted mean of segment/deal ratios treats a `$5K` SMB deal equally with a `$250K` Enterprise deal.
- **Permanent Fix:** Always sum numerators and denominators first (`SUM(gross_profit) / SUM(net_revenue)`). Never average ratios.

## 3. Conflating Annual Plan vs Rolling Forecast
- **Failure:** Reporting variance against Rolling Forecast while labeling it "vs Plan" (or mixing both in a single table) hides structural misses after mid-year re-forecasts.
- **Permanent Fix:** Report **both baselines** whenever available in clearly separated bridge sections (`1. Bridge vs Annual Plan` and `2. Bridge vs Rolling Forecast`).

## 4. Ignoring Accounting Reclassifications in P&L Waterfalls
- **Failure:** When Finance moves a GL bucket across P&L lines between fiscal years (e.g., `Billing Flat Fees` moving from `Support Delivery` to `Payment & Billing`), a naive YoY waterfall prints a fake `-2.1 pp` collapse on one line and a fake `+2.0 pp` miracle on another.
- **Permanent Fix:** Always run `pnl.detect_reclassifications()` across YoY boundaries. When detected, bundle the affected lines together in the waterfall and annotate the cutover month.

## 5. P&L Sign Convention Bugs
- **Failure:** Subtracting a cost column that is already stored as negative (`net_revenue - cogs` when `cogs < 0`) accidentally **adds** costs to revenue and reports `>100%` Gross Margin!
- **Permanent Fix:** Run `SELECT SIGN(SUM(col))` before computing P&L subtotals and assert `Gross Profit <= Net Revenue` and `0 <= Gross Margin <= 1` (unless explicit contra-revenue anomaly).

## 6. Dropping New or Discontinued Segments (`INNER JOIN` / `LEFT JOIN` Bug)
- **Failure:** Using `INNER JOIN` between CY and LY drops newly launched products (`LY = 0`) and sunsetted products (`CY = 0`), breaking mathematical closure on both Absolute Bridges and Ratio Decompositions.
- **Permanent Fix:** Always `FULL OUTER JOIN` across `CY`, `LY`, and `Plan/Forecast`, `COALESCE(..., 0)`, and use the pure-mix entry/exit rule in `ratio_decomposition()`.

## 7. Mixing Calendar YoY and Equivalent-Week YoY
- **Failure:** Using `DATE_SUB(date, 1 YEAR)` for a 7-day weekly report compares different weekday counts (e.g., 5 weekdays vs 4 weekdays), creating fake `±8%` volatility.
- **Permanent Fix:** Equivalent-Week YoY for weeks & arbitrary ranges; Calendar YoY for closed months, quarters, MTD, and YTD. Always truncate LY to match the latest completed CY date.

## 8. Missing `is_valid_revenue = TRUE` or Test-Account Filters
- **Failure:** Forgetting to exclude sandbox/test accounts, voided invoices, or internal dogfood tenants inflates actuals vs Finance's closed GL.
- **Permanent Fix:** Enforce validity flags on every query and verify total Net Revenue against Finance GL control totals in `scripts/health_check.py`.

## 9. Incomplete Period Comparisons (Partial Month vs Full Prior Month)
- **Failure:** Comparing MTD (e.g., 12 days of October) against all 31 days of prior October makes revenue look down `-60%`.
- **Permanent Fix:** Always check `MAX(order_date)` first and enforce matching end-day cutoffs (`DAY <= DAY(max_cy_date)`).

## 10. Silent Automation Failures & Unapproved Customer Actions
- **Failure:** Scheduled reporting/CRM scripts return 0 rows (stale ETL) or auto-send wrong alerts to customers/reps without human review.
- **Permanent Fix:**
  - Run `scripts/health_check.py` (freshness, grain, bounds, reconciliation) — exits non-zero on any anomaly.
  - Route **every** CRM mutation or outbound communication through `engine/bi_analyst/approval_gate.py` (fail-closed by default).

---

## Pre-Delivery Self-Check (Every Single Analysis)

- [ ] Schema verified before SQL (Step 0)
- [ ] Partition date filter & valid-record flags applied
- [ ] Zero fan-out verified on multi-table joins
- [ ] Ratios calculated from aggregated sums, never `AVG(ratio)`
- [ ] Exact mathematical closure verified programmatically (`✅`)
- [ ] Plan AND Rolling Forecast both shown (when available)
- [ ] Reclassifications & sign conventions checked on P&L queries
- [ ] Top 3 draggers auto-drilled with parent-centered LY mix
- [ ] Correlation-only language (no unverified causal assertions)
- [ ] Any CRM write or external send staged behind HITL Approval Gate (`PENDING_APPROVAL`)

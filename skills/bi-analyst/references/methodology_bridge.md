# Absolute KPI Bridge Methodology (Actual vs Plan / Forecast / LY)

Calculates the exact contribution (in percentage points and currency dollars) of every business dimension to the variance between **Actual performance** and a **Baseline** (Annual Plan, Rolling Forecast, or Prior Year).

Answers: *"How far are we from Plan / Forecast, and which segment, product line, or region explains the gap — in exact percentage points and dollars?"*

---

## When to Apply

Use this methodology for **additive (summable) KPIs**:
- Net Revenue, Gross Revenue, Bookings, New ARR, Expansion ARR
- Units Sold, Closed-Won Deals, Active Subscriptions, Sessions, MQLs, SQLs

> If the KPI is a **division / weighted ratio** (ACV, ASP, Win Rate, CVR, Gross Margin %, %VC, EBITDA %, NRR), use `references/methodology_ratio_decomposition.md` instead.

---

## Step-by-Step Algebra

For every dimension slice $i$ (e.g., `segment`, `product_line`, `region`, `channel`):

### 1. Required Inputs per Slice
- `actual_i`: Current period actual value
- `base_i`: Baseline value (Plan or Rolling Forecast for the same period)
- `ly_i`: Prior-year comparable value (Equivalent-Week LY for weekly queries; Calendar LY for monthly/quarterly/YTD queries)

### 2. Company / Portfolio Totals
```
total_actual = SUM(actual_i)
total_base   = SUM(base_i)
total_ly     = SUM(ly_i)

yoy_actual_pct = (total_actual / total_ly - 1) * 100
yoy_base_pct   = (total_base   / total_ly - 1) * 100
delta_yoy_pp   = yoy_actual_pct - yoy_base_pct
total_gap_usd  = total_actual - total_base
```

### 3. Dimension-Level Variance & Contribution
```
yoy_actual_i = (actual_i / ly_i - 1) * 100      # NULL if ly_i == 0
yoy_base_i   = (base_i   / ly_i - 1) * 100      # NULL if ly_i == 0
delta_pp_i   = yoy_actual_i - yoy_base_i
gap_usd_i    = actual_i - base_i

# KEY FORMULA: additive contribution to total portfolio variance (in pp)
impact_pp_i  = (actual_i - base_i) / total_ly * 100
```

Why divide by `total_ly` instead of `ly_i`?
Because `total_ly` is the shared denominator of the portfolio YoY growth rate, making `impact_pp_i` **strictly additive** across every slice — including brand-new products or segments where `ly_i = 0`!

---

## Mandatory Mathematical Closure Check

```
SUM(impact_pp_i) == delta_yoy_pp          (tolerance: ±0.02 pp)
SUM(gap_usd_i)   == total_actual - total_base  (tolerance: ±$0.01)
```

Proof:
```
SUM_i [ (actual_i - base_i) / total_ly * 100 ]
  = (SUM(actual_i) - SUM(base_i)) / total_ly * 100
  = (total_actual / total_ly - total_base / total_ly) * 100
  = ((total_actual / total_ly - 1) - (total_base / total_ly - 1)) * 100
  = yoy_actual_pct - yoy_base_pct
  = delta_yoy_pp ✅
```

If closure fails, stop and audit the SQL join (most common cause: a fan-out join duplicating Plan/Forecast rows or filtering out a slice in CY that existed in LY/Plan).

---

## Smart Sorting & Auto Deep-Dive Rules

1. **Sorting:**
   - Portfolio **below** baseline (`delta_yoy_pp < 0`): sort **ASC** by `impact_pp` (worst draggers first).
   - Portfolio **above** baseline (`delta_yoy_pp >= 0`): sort **DESC** by `impact_pp` (strongest drivers first).
2. **Always Show Both Baselines:** When both Annual Plan and Rolling Forecast are available, render **two separate tables** (`1️⃣ Bridge vs Plan` and `2️⃣ Bridge vs Rolling Forecast`) — never mix Plan and Forecast columns into one blended variance.
3. **Auto Deep-Dive:** For the top 3 draggers (most negative `impact_pp`), automatically drill one granularity deeper (e.g., `segment → product_line × region`) using the same formula normalized to `total_ly` (for company-wide attribution) or `parent_ly` (for intra-segment attribution — state explicitly which denominator is used).
4. **Tail Grouping ("Other"):** When >10 slices exist, display top 8–10 and collapse remaining slices into `Other` (summing `actual`, `base`, `ly`, `gap_usd`, and `impact_pp`).

---

## Reference SQL Pattern (Warehouse-Agnostic)

```sql
WITH cy AS (
  SELECT segment,
         SUM(net_revenue) AS actual_rev
  FROM fct_revenue_daily
  WHERE order_date BETWEEN DATE '2026-07-01' AND DATE '2026-09-30'
    AND is_valid_revenue = TRUE
  GROUP BY segment
),
ly AS (
  SELECT segment,
         SUM(net_revenue) AS ly_rev
  FROM fct_revenue_daily
  WHERE order_date BETWEEN DATE '2025-07-01' AND DATE '2025-09-30'
    AND is_valid_revenue = TRUE
  GROUP BY segment
),
targets AS (
  SELECT segment,
         SUM(plan_revenue)     AS plan_rev,
         SUM(forecast_revenue) AS forecast_rev
  FROM fct_plan_forecast
  WHERE period_date BETWEEN DATE '2026-07-01' AND DATE '2026-09-30'
  GROUP BY segment
)
SELECT
  COALESCE(cy.segment, ly.segment, targets.segment) AS segment,
  COALESCE(cy.actual_rev, 0)                        AS actual_rev,
  COALESCE(ly.ly_rev, 0)                            AS ly_rev,
  COALESCE(targets.plan_rev, 0)                     AS plan_rev,
  COALESCE(targets.forecast_rev, 0)                 AS forecast_rev
FROM cy
FULL OUTER JOIN ly      ON cy.segment = ly.segment
FULL OUTER JOIN targets ON COALESCE(cy.segment, ly.segment) = targets.segment;
```

> Always use `FULL OUTER JOIN` across `cy`, `ly`, and `targets` so discontinued segments (in LY/Plan) and newly launched segments (in CY) are never dropped — dropping them breaks mathematical closure.

---

## Python Verification Entry Point

Use `engine/bi_analyst/bridges.py :: absolute_bridge(df, dim_col, actual_col, base_col, ly_col)`:
- Computes `yoy_actual_pct`, `yoy_base_pct`, `delta_pp`, `impact_pp`, `gap_usd`.
- Runs hard assertion `abs(impact_pp.sum() - delta_yoy_pp) <= 0.02`.
- Raises `ReconciliationError` immediately if totals fail to close.

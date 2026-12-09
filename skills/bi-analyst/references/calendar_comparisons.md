# Calendar & Equivalent-Week YoY Comparisons

Deterministic date-alignment patterns so weekly, monthly, quarterly, and arbitrary-range comparisons never suffer from weekday-shift distortions (e.g., comparing 5 business days this year against 4 business days + 1 weekend day last year).

---

## Golden Rule: Equivalent-Week vs Calendar YoY

| Requested Period | Comparison Mode | Why |
|---|---|---|
| **Closed week** (`W12`, last week) | **Equivalent-Week YoY (`eq_ly`)** | Aligns Monday-to-Monday (or Sunday-to-Sunday) day-of-week patterns |
| **Arbitrary date range** (`May 10 – May 20`) | **Equivalent-Week YoY (`eq_ly`)** | Preserves exact business-day / weekend mix |
| **Closed month** (`September 2026`) | **Calendar YoY (`calendar_ly`)** | Aligns with GAAP / monthly accounting close (`Sep 1–30` vs `Sep 1–30`) |
| **Quarter / MTD / YTD** | **Calendar YoY (`calendar_ly`)** | Aligns with Board / FP&A plan & forecast periods |

> **B2B Caution:** For monthly SaaS / B2B revenue with heavy end-of-month close clustering, always note if a closed month had fewer business days than prior year (`working_days_cy` vs `working_days_ly`) as context in the narrative.

---

## Dynamic Equivalent-Week CTE (Zero Static Lookup Maintenance)

Never hardcode static year-to-year date tables that expire on January 1. Compute `eq_ly_date` dynamically via day-offset from Week 1 anchor of each year:

```
eq_ly_date = week1_start(year - 1) + (cy_date - week1_start(year))
```

### DuckDB / PostgreSQL Dialect (ISO Week, Monday Start)

```sql
WITH params AS (
  SELECT DATE '2026-09-07' AS start_date, DATE '2026-09-13' AS end_date
),
week_anchors AS (
  SELECT
    yr AS year_num,
    DATE_TRUNC('week', MAKE_DATE(yr, 1, 4)) AS week1_start  -- ISO Week 1 anchor (always contains Jan 4)
  FROM UNNEST([2024, 2025, 2026, 2027]) AS t(yr)
),
date_mappings AS (
  SELECT
    cy_date::DATE AS cy_date,
    EXTRACT(WEEK FROM cy_date) AS iso_week,
    (ly.week1_start + (cy_date::DATE - cy.week1_start))::DATE  AS eq_ly_date,
    (lly.week1_start + (cy_date::DATE - cy.week1_start))::DATE AS eq_lly_date,
    (cy_date::DATE - INTERVAL '1 year')::DATE                  AS calendar_ly_date,
    (cy_date::DATE - INTERVAL '2 year')::DATE                  AS calendar_lly_date
  FROM params,
       GENERATE_SERIES(params.start_date, params.end_date, INTERVAL '1 day') AS gs(cy_date)
  JOIN week_anchors cy  ON cy.year_num  = EXTRACT(YEAR FROM cy_date)
  JOIN week_anchors ly  ON ly.year_num  = EXTRACT(YEAR FROM cy_date) - 1
  JOIN week_anchors lly ON lly.year_num = EXTRACT(YEAR FROM cy_date) - 2
)
SELECT * FROM date_mappings;
```

### BigQuery Dialect (Standard SQL — Configurable `WEEK(MONDAY)` or `WEEK(SUNDAY)`)

```sql
WITH week_anchors AS (
  SELECT
    year_num,
    DATE_TRUNC(DATE(year_num, 1, 4), WEEK(MONDAY)) AS week1_start
  FROM UNNEST([
    EXTRACT(YEAR FROM CURRENT_DATE()),
    EXTRACT(YEAR FROM CURRENT_DATE()) - 1,
    EXTRACT(YEAR FROM CURRENT_DATE()) - 2
  ]) AS year_num
),
date_mappings AS (
  SELECT
    cy_date,
    EXTRACT(ISOWEEK FROM cy_date) AS iso_week,
    DATE_ADD(ly.week1_start,  INTERVAL DATE_DIFF(cy_date, cy.week1_start, DAY) DAY) AS eq_ly_date,
    DATE_ADD(lly.week1_start, INTERVAL DATE_DIFF(cy_date, cy.week1_start, DAY) DAY) AS eq_lly_date,
    DATE_SUB(cy_date, INTERVAL 1 YEAR) AS calendar_ly_date,
    DATE_SUB(cy_date, INTERVAL 2 YEAR) AS calendar_lly_date
  FROM UNNEST(GENERATE_DATE_ARRAY(DATE '2026-09-07', DATE '2026-09-13')) AS cy_date
  JOIN week_anchors cy  ON cy.year_num  = EXTRACT(YEAR FROM cy_date)
  JOIN week_anchors ly  ON ly.year_num  = EXTRACT(YEAR FROM cy_date) - 1
  JOIN week_anchors lly ON lly.year_num = EXTRACT(YEAR FROM cy_date) - 2
)
SELECT * FROM date_mappings;
```

### Snowflake Dialect

```sql
WITH date_spine AS (
  SELECT DATEADD('day', SEQ4(), DATE '2026-09-07') AS cy_date
  FROM TABLE(GENERATOR(ROWCOUNT => 7))
)
SELECT
  cy_date,
  WEEKISO(cy_date) AS iso_week,
  DATEADD('day', -364, cy_date) AS eq_ly_date,       -- exact 52-week shift preserves day of week
  DATEADD('day', -728, cy_date) AS eq_lly_date,
  DATEADD('year', -1, cy_date)  AS calendar_ly_date
FROM date_spine;
```

---

## Guardrails

1. **Never compare an open partial week/month against a full prior week/month.** Truncate LY to match the exact completed date cutoff (`MAX(order_date)` in CY).
2. **Leap years (Feb 29):** `calendar_ly` maps Feb 29 → Feb 28; document when comparing leap-year February against a 28-day prior year (+3.6% mechanical day-count lift).
3. **Always state the comparison basis in the report header** (`Equivalent-Week YoY` vs `Calendar YoY`).

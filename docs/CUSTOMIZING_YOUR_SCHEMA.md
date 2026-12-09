# Customizing `bi-analyst-skill` to Your Company's Warehouse & CRM (15-Minute Guide)

Every mathematical bridge (`bridges.py`, `pnl.py`, `approval_gate.py`) is **100% schema-agnostic**. Adapting this skill to your own production warehouse takes 3 clean edits:

---

## Step 1 — Map Your Core Tables in `schema_catalog_template.md`

Replace the demo DuckDB table names in `skills/bi-analyst/references/schema_catalog_template.md` with your real production tables:

| Semantic Role | Demo Table | Typical Production Equivalent |
|---|---|---|
| Daily Commercial Revenue / Orders | `fct_revenue_daily` | `analytics.fct_invoices`, `marts.fct_orders`, Stripe/Chargebee daily mart |
| Annual Plan & Rolling Forecast | `fct_plan_forecast` | `finance.mart_plan_forecast`, Anaplan / Adaptive / Google Sheets sync |
| Monthly Management P&L | `fct_monthly_pnl` | `finance.fct_gl_pnl_monthly`, NetSuite / QuickBooks + cloud billing mart |
| SaaS ARR Movements | `fct_arr_movements` | `marts.fct_arr_waterfall` (Zuora / Stripe / Salesforce subscriptions) |
| CRM Accounts, Opps & Calls | `crm_accounts_health`, `crm_opportunities`, `crm_sales_calls` | HubSpot / Salesforce synced via Fivetran / Airbyte (or live HubSpot MCP) |

---

## Step 2 — Declare Your Mandatory Filters & P&L Sign Convention

Document these 4 non-negotiable facts at the top of your catalog so the agent never misses them:

1. **Valid-Revenue Filter:** e.g., `status = 'paid' AND is_internal_test = FALSE`
2. **Currency Column:** Local currency vs USD-normalized column (never mix currencies in a sum!)
3. **P&L Sign Convention:** Run `SELECT account_type, SIGN(SUM(amount)) FROM <your_pnl_table> GROUP BY 1`. If costs are stored positive in your GL, multiply cost lines by `-1` in a thin SQL view or CTE so `Gross Profit = Net Revenue + SUM(COGS)`.
4. **Known GL Reclassifications:** List any fiscal-year accounting cutovers so the agent automatically bundles them during YoY comparisons.

---

## Step 3 — Point `scripts/health_check.py` at Your Warehouse

Update the freshness SLA thresholds and primary-key grain checks in `engine/bi_analyst/monitor.py` to match your ETL schedule (e.g., Fivetran hourly sync = `max_lag_days=1`; NetSuite monthly close = `max_lag_days=35`), then schedule `health_check.py` via GitHub Actions / GitLab CI / cron to run 30 minutes before your weekly executive review.

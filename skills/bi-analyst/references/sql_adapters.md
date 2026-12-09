# Multi-Warehouse & Tool Execution Adapters

This skill is warehouse-agnostic. Pick the adapter matching your organization's stack; the analytical algebra (`bridges.py`, `pnl.py`, `gtm_alerts.py`) remains identical across all of them.

---

## Adapter A — DuckDB (Local Sandbox / Zero-Setup Demo)

Ideal for local testing, CI regression runs, or ad-hoc CSV/Parquet extracts from CRM & Billing systems.

```bash
python -c "
import duckdb
con = duckdb.connect('data/demo_bi.duckdb', read_only=True)
print(con.execute('SHOW TABLES').fetchdf())
print(con.execute('DESCRIBE fct_monthly_pnl').fetchdf())
"
```

---

## Adapter B — Google BigQuery (`bq` CLI or MCP)

Zero-friction authentication via `gcloud auth login` (no static JSON service-account keys needed locally).

```bash
# Step 0: Schema inspection (ALWAYS run first on unfamiliar tables)
bq show --schema --format=prettyjson "$GCP_PROJECT:$BQ_DATASET.fct_monthly_pnl"

# Read-only query with mandatory partition filter, row cap, and cost-attribution label
bq query \
  --use_legacy_sql=false \
  --format=json \
  --max_rows=5000 \
  --project_id="$GCP_PROJECT" \
  --label=origin:bi-analyst-skill \
  "SELECT segment, SUM(net_revenue) AS net_rev
   FROM \`$GCP_PROJECT.$BQ_DATASET.fct_revenue_daily\`
   WHERE order_date BETWEEN '2026-07-01' AND '2026-09-30'
   GROUP BY 1 ORDER BY 2 DESC"
```

> **Cost Guardrail:** Run `--dry_run` before querying unpartitioned or raw event tables (`>10 GB` scanned requires confirming a tighter date/column projection).

---

## Adapter C — Snowflake (`snow` / `snowsql` CLI or MCP)

```bash
# Step 0: Schema discovery
snow sql -q "DESCRIBE TABLE ANALYTICS.MARTS.FCT_MONTHLY_PNL;"

# Read-only execution
snow sql --format json -q "
  SELECT segment, SUM(net_revenue) AS net_rev
  FROM ANALYTICS.MARTS.FCT_REVENUE_DAILY
  WHERE order_date BETWEEN '2026-07-01' AND '2026-09-30'
  GROUP BY 1 ORDER BY 2 DESC;"
```

---

## Adapter D — PostgreSQL (`psql` or MCP)

```bash
# Step 0: Schema discovery
psql "$DATABASE_URL" -c "\d+ analytics.fct_monthly_pnl"

# Read-only execution with statement timeout guardrail
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -c "
  SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY;
  SET statement_timeout = '30s';
  SELECT segment, SUM(net_revenue) AS net_rev
  FROM analytics.fct_revenue_daily
  WHERE order_date BETWEEN '2026-07-01' AND '2026-09-30'
  GROUP BY 1 ORDER BY 2 DESC;"
```

---

## Adapter E — CRM, BI & Productivity Stack (HubSpot, Looker, Google Workspace, Slack)

When MCP servers or API connectors are configured in your coding agent:

| System | Read-Only Operations (Autonomous) | Mutating / External Operations (HITL-Gated!) |
|---|---|---|
| **HubSpot / Salesforce CRM** | Search deals, read pipeline stages, pull call/activity logs, check contact duplicates | Update deal stage, merge duplicate contacts, log risk flags, create expansion opps → **MUST pass `ApprovalGate`** |
| **Looker / Semantic Layer** | Fetch LookML metric definitions, run saved explores, cross-check numbers vs warehouse SQL | Edit LookML production branch → **PR + human review** |
| **Google Workspace (Sheets/Docs)** | Read Plan/Forecast tabs, read campaign calendars | Overwrite executive sheet tabs, send Gmail drafts → **MUST pass `ApprovalGate`** |
| **Slack / Email** | Read incident/release context channels | Post executive briefing or rep alert to shared channels → **MUST pass `ApprovalGate`** |

---

## Step 0 Universal Discovery Protocol

When the user asks about a metric whose table is not yet in `references/schema_catalog_template.md`:

1. Search table names (`SHOW TABLES` / `INFORMATION_SCHEMA.TABLES`).
2. Search column names (`INFORMATION_SCHEMA.COLUMNS WHERE LOWER(column_name) LIKE '%keyword%'`).
3. Inspect schema + 5 sample rows + `MIN(date_col), MAX(date_col)` freshness + `SIGN(amount)` for financial columns.
4. Once verified, document the table in your team's `schema_catalog.md` so the next analysis never pays the discovery cost twice!

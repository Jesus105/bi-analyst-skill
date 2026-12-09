# Setup Guide (5 Minutes to First Verified Briefing)

This guide gets both **technical engineers** and **business leaders** (CRO, CFO, VP Sales, VP Marketing, RevOps) running `bi-analyst-skill` with minimal friction.

---

## 1. Local Sandbox Setup (Test Without Cloud Credentials)

Requires Python 3.11+.

```bash
git clone https://github.com/Jesus105/bi-analyst-skill.git
cd bi-analyst-skill

python3 -m venv .venv
source .venv/bin/activate     # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"

# Seed the 24-month B2B SaaS + Commercial Revenue & P&L DuckDB sandbox
python scripts/seed_demo_warehouse.py

# Verify warehouse health & math closure
python scripts/health_check.py
pytest -v
```

---

## 2. Installing the Skill Into Your Coding Agent

### Option A — Claude Code (Project or Global)
```bash
# Project-level (recommended for shared Git repo)
mkdir -p .claude/skills
cp -R skills/bi-analyst .claude/skills/bi-analyst

# Or global (available in every terminal session)
mkdir -p ~/.claude/skills
cp -R skills/bi-analyst ~/.claude/skills/bi-analyst
```

### Option B — Antigravity (AGY)
```bash
mkdir -p .agents/skills
cp -R skills/bi-analyst .agents/skills/bi-analyst
```

### Option C — Cursor / Codex / Multi-Agent Repos
Copy `skills/bi-analyst/` to your project and add one line to your root `AGENTS.md`:
```markdown
For commercial, GTM, revenue, or P&L data analysis, read and follow `skills/bi-analyst/SKILL.md`.
```

---

## 3. Connecting Your Production Data Warehouse (Read-Only)

| Warehouse | Zero-Friction Auth Setup | Required Permissions |
|---|---|---|
| **BigQuery** | `gcloud auth login` (one-time browser SSO; no JSON key files!) | `roles/bigquery.jobUser` + `roles/bigquery.dataViewer` (read-only) |
| **Snowflake** | `snow connection add` with SSO / key-pair auth | `USAGE` + `SELECT` on analytics/marts schema (read-only role) |
| **PostgreSQL** | `export DATABASE_URL="postgresql://readonly_user:...@host/db"` | `CONNECT` + `SELECT` (read-only role) |
| **HubSpot / CRM MCP** | Configure HubSpot MCP token with read scopes first | Enable write scopes **only** behind `ApprovalGate` |

> **Security Best Practice:** Always connect the analytical agent using a **read-only warehouse role**. Separate any write-back or CRM mutation pathway behind explicit Human-in-the-Loop approval (`skills/bi-analyst/references/hitl_approval_gates.md`).

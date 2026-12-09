# `bi-analyst-skill` — Self-Serve Commercial, Revenue & P&L BI Analyst for Coding Agents

[![CI](https://github.com/Jesus105/bi-analyst-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/Jesus105/bi-analyst-skill/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](pyproject.toml)
[![Agent Skills Standard](https://img.shields.io/badge/Agent_Skills-Claude_Code_%7C_Antigravity_%7C_Cursor_%7C_Codex-black.svg)](skills/bi-analyst/SKILL.md)

**Automate ~90% of recurring Commercial, GTM, Revenue, and Financial P&L analysis directly inside your coding agent — with exact mathematical reconciliation, silent-failure monitoring, and fail-closed human approval gates.**

Built for **CROs, CFOs, Sales & Marketing Leaders, RevOps, FP&A, and Analytics Engineers** who want self-serve, boardroom-grade answers directly over live warehouse and CRM data (DuckDB, BigQuery, Snowflake, PostgreSQL, HubSpot/CRM) without waiting days in a BI ticket queue — and without letting an AI silently hallucinate numbers or mutate customer records.

---

## Why This Exists (The 4 Failure Modes of Naive AI Analytics)

Most "talk-to-your-data" AI setups fail in real commercial and finance teams for four predictable reasons:

| Naive AI Failure Mode | How `bi-analyst-skill` Eliminates It |
|---|---|
| **1. Hallucinated columns & averaged ratios** | Enforces **Step 0 Schema-First Discovery** and aggregates numerators/denominators before dividing. |
| **2. Bridges that don't sum to the headline** | Every absolute bridge, Paasche + LY-centered ratio decomposition, acceleration bridge, ARR waterfall, and P&L waterfall asserts **exact programmatic closure (`✅`)** — raising `ReconciliationError` instead of shipping bad math. |
| **3. Silent failures & fake P&L swings** | Includes `scripts/health_check.py` (freshness SLA, grain fan-out detection, ratio bounds, sign flips) and **auto-detects GL accounting reclassifications** so leadership never chases phantom variances. |
| **4. Unsafe CRM writes & unreviewed outreach** | Read-only analysis runs autonomously; **every CRM mutation, warehouse write, or rep/customer draft passes through a Fail-Closed HITL `ApprovalGate`** pinned to the exact SHA-256 payload digest. |

---

## Architecture

```mermaid
flowchart LR
    U["Executive / GTM / Finance Question<br/>(EN or ES)"] --> S["skills/bi-analyst/SKILL.md<br/>Progressive-Disclosure Router"]
    S --> R["12 Modular References<br/>Bridges · Ratio Decomp · Full P&amp;L<br/>GTM/ARR · Calendar · Pitfalls"]
    S --> Q["Step 0 Schema-First SQL<br/>DuckDB · BigQuery · Snowflake · Postgres"]
    Q --> M["monitor.py<br/>Silent-Failure Checks<br/>(Freshness · Fan-Out · Signs)"]
    M --> E["engine/bi_analyst/<br/>bridges.py · pnl.py · gtm_alerts.py<br/>Exact Closure Assertions"]
    E --> REP["Executive Output<br/>Markdown Tables &amp; Conditional HTML"]
    E --> HITL["approval_gate.py<br/>Fail-Closed HITL Gate<br/>(SHA-256 Hash · TTL · Audit Log)"]
    HITL -- "Explicit Human Sign-Off" --> EXT["CRM Update / Email Draft / Slack"]
```

---

## What It Automates Out of the Box

### 1. Commercial & GTM Revenue Intelligence
- **Dual-Baseline Variance Bridges:** Net Revenue / Bookings / Units **vs Annual Plan AND vs Rolling Forecast** (`impact_pp = (actual - base) / total_ly * 100`) with automatic top-3 dragger deep-dives.
- **Weighted Ratio Decompositions (Paasche Rate + LY-Centered Mix):** Decomposes **ACV, ASP, Win Rate, MQL→SQL CVR, Discount Rate, Gross Margin %, %VC, EBITDA %** into Rate vs Mix — including brand-new and discontinued products with exact zero-error closure.
- **YoY / MoM / WoW Acceleration Bridges:** Normalized contribution delta bridge showing what is speeding up vs slowing down.
- **SaaS ARR Movement Waterfall:** `Beginning + New + Expansion - Contraction - Churn == Ending ARR`, plus weighted **GRR, NRR, and Quick Ratio**.
- **Proactive GTM Revenue Protection:**
  - **Renewal-Risk Early Warning** (usage drop, health score drop, open P1 tickets, missing exec touch <90d to renewal)
  - **Expansion Signal Detection** (seat utilization ≥85%, usage surge, multi-product intent)
  - **Unfollowed Sales/Discovery Call Recovery** (>48h post-call with zero logged follow-up → drafts tailored email for rep approval)

### 2. Full Management P&L & Unit Economics (Gross Revenue → EBITDA)
- **Layer 1 — Additive P&L Line-Item Waterfall (% of Net Revenue):** Walks `Gross Revenue → Discounts/Refunds → Net Revenue → COGS (Cloud, Billing, Support, Partner RevShare) → Gross Profit → Variable GTM Costs (Paid Acq, Commissions, Rebates, SE) → Variable Contribution (%VC) → Fixed OpEx (R&D, S&M, G&A) → EBITDA`.
- **Layer 2 — Segment / Product Margin Decomposition:** Paasche Rate + LY-Centered Mix weighted by Net Revenue.
- **Cross-Layer Drill:** Automatically breaks down the top dragging P&L lines intra-line across segments.
- **Automatic Accounting Reclassification Detection:** Catches offsetting GL line reclassifications across fiscal years (demonstrated live in the bundled DuckDB sandbox!) and recommends bundling affected lines instead of reporting false swings.

### 3. Production Guardrails & Team Adoption
- **Fail-Closed HITL Approval Gate (`engine/bi_analyst/approval_gate.py`):** Blocks bot self-approval, tampered payloads, expired proposals, and duplicate execution; writes append-only JSONL audit trails.
- **Silent-Failure Monitor (`scripts/health_check.py`):** Catches stale ETL, fan-out join duplicates, impossible conversion rates (`>100%`), P&L sign flips, and subtotal drift — exits non-zero in CI/cron.
- **Non-Technical Adoption Kit (`docs/`):** 5-minute setup guide, CRO/Sales/Marketing team rollout playbook (office hours, prompt cookbook, feedback-to-PR loop), and 15-minute schema customization guide.

---

## 60-Second Runnable Playground (Zero Cloud Credentials Required)

Try the entire analytical engine, DuckDB warehouse (24 months of synthetic B2B SaaS + Commercial Revenue, Plan/Forecast, Full P&L with an intentional GL reclassification, ARR movements, and CRM alerts), silent-failure monitor, and test suite locally in under a minute:

```bash
git clone https://github.com/Jesus105/bi-analyst-skill.git
cd bi-analyst-skill

python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# 1. Seed the deterministic 24-month DuckDB Revenue & P&L warehouse
python scripts/seed_demo_warehouse.py

# 2. Run the silent-failure health monitor
python scripts/health_check.py

# 3. Execute all 5 end-to-end commercial, GTM & P&L analyses (exports sample reports)
python scripts/run_demo_analysis.py --export-examples

# 4. Run the full verification & fail-closed security test suite
pytest -v
```

Inspect real generated outputs immediately in [`examples/`](examples/):
- [`examples/sample_executive_report.md`](examples/sample_executive_report.md) — Dual Plan/Forecast bridges, ACV & Win-Rate ratio decompositions, Acceleration bridge, ARR waterfall & HITL-staged GTM alerts.
- [`examples/sample_pnl_bridge.md`](examples/sample_pnl_bridge.md) — Full 2-layer `%VC` & `EBITDA` P&L waterfalls with auto-detected GL reclassification alert and intra-line drills.
- [`examples/sample_executive_report.html`](examples/sample_executive_report.html) — Google-Docs/email-ready executive briefing with conditional color coding.

---

## Installing the Skill in Your Coding Agent

`skills/bi-analyst/` follows the open **Agent Skills** layout (`SKILL.md` + modular `references/`):

### Claude Code
```bash
mkdir -p .claude/skills
cp -R skills/bi-analyst .claude/skills/bi-analyst
```
*(Or copy to `~/.claude/skills/bi-analyst` for global availability across projects.)*

### Antigravity (AGY)
```bash
mkdir -p .agents/skills
cp -R skills/bi-analyst .agents/skills/bi-analyst
```

### Cursor / Codex / Other Agent Harnesses
Copy `skills/bi-analyst/` into your agent's skills directory (or reference `skills/bi-analyst/SKILL.md` directly in `AGENTS.md`).

Once installed, ask natural-language questions in **English or Spanish**:
- *"How is Q3 Net Revenue tracking vs Plan and Rolling Forecast by segment? Deep-dive the top dragger."*
- *"Run a 2-layer P&L bridge on Q3 %VC and EBITDA YoY, flag any reclassifications, and drill into our worst cost line."*
- *"Why did blended ACV and Win Rate move YoY? Split Rate vs Mix."*
- *"Find renewal-risk accounts and discovery calls with no follow-up in 48h, and stage outreach drafts for my approval."*
- *"Dame el bridge de Revenue y P&L de Q3 vs Plan y Forecast con drivers y draggers."*

---

## Repository Structure

```text
bi-analyst-skill/
├── skills/bi-analyst/                 # Plug-and-play Agent Skill
│   ├── SKILL.md                       # Progressive-disclosure orchestrator & checklists
│   └── references/                    # 12 domain & methodology modules
│       ├── methodology_bridge.md
│       ├── methodology_ratio_decomposition.md
│       ├── methodology_pnl.md
│       ├── methodology_gtm_revenue.md
│       ├── methodology_acceleration.md
│       ├── methodology_insights.md
│       ├── hitl_approval_gates.md
│       ├── report_format.md
│       ├── calendar_comparisons.md
│       ├── sql_adapters.md
│       ├── schema_catalog_template.md
│       └── common_pitfalls.md
├── engine/bi_analyst/                 # Verified Python analytical & safety engine
│   ├── bridges.py                     # Closed Absolute, Ratio, Acceleration & ARR bridges
│   ├── pnl.py                         # 2-Layer P&L waterfall + Reclassification detector
│   ├── gtm_alerts.py                  # Renewal risk, Expansion & Unfollowed call detectors
│   ├── approval_gate.py               # Fail-closed HITL Gate (SHA-256, TTL, JSONL audit)
│   ├── monitor.py                     # Silent-failure warehouse checks
│   └── reporting.py                   # Markdown & conditional-colored HTML renderers
├── scripts/                           # Runnable CLI tools
│   ├── seed_demo_warehouse.py
│   ├── run_demo_analysis.py
│   └── health_check.py
├── tests/                             # Automated math, HITL & silent-failure regression suite
├── examples/                          # Reproducible Markdown & HTML report outputs
├── docs/                              # Setup, Schema Customization & Team Adoption guides
└── .github/workflows/ci.yml           # Continuous verification on every PR
```

---

## Documentation & Team Rollout Guides

- **[Setup Guide](docs/SETUP_GUIDE.md)** — 5-minute install for Claude Code, Antigravity, BigQuery, Snowflake, Postgres, and DuckDB.
- **[Customizing to Your Warehouse & CRM](docs/CUSTOMIZING_YOUR_SCHEMA.md)** — Swap the demo tables for HubSpot/Salesforce + Stripe/NetSuite/Snowflake/BigQuery in 15 minutes.
- **[Team Adoption Playbook](docs/TEAM_ADOPTION_PLAYBOOK.md)** — How to roll this skill out to Sales, Marketing, RevOps, and Finance leaders (office hours, champion model, prompt cookbook, and *"fix the skill, not just the instance"* PR loop).

---

## License & Attribution

Licensed under **[Apache-2.0](LICENSE)**. Created and maintained by **Jesús Méndez** ([`@Jesus105`](https://github.com/Jesus105)). See [NOTICE](NOTICE) for attribution requirements on forks and derivatives.

# Changelog & Self-Healing Regression Ledger

All notable improvements, bug fixes, and new regression guards added to `bi-analyst-skill` are tracked here following the principle: *"Fix the skill so it never breaks again, not only the single query."*

## [1.0.0] — 2026-12-09

### Added
- **Core Agent Skill (`skills/bi-analyst/SKILL.md`):** Progressive-disclosure routing table with bilingual EN/ES triggers, Step 0 Schema-First discovery, 10-step analytical workflow, and post-query self-check.
- **12 Domain & Methodology References (`skills/bi-analyst/references/`):**
  - Absolute KPI bridges vs Plan & Rolling Forecast
  - Unified Paasche Rate + LY-Centered Mix ratio decomposition (including pure-mix new/discontinued slice rules)
  - Full 2-layer P&L & Unit Economics (Gross Revenue → COGS → Gross Margin → Variable Contribution → EBITDA) with GL reclassification guardrails
  - GTM & SaaS Revenue analytics (ARR waterfall, NRR/GRR, Win Rate, ACV, Renewal Risk, Expansion, Unfollowed Sales Calls)
  - Normalized Acceleration Bridge, 5-Phase Root-Cause Deep Dive, Dynamic Equivalent-Week YoY Calendar, Multi-Warehouse Adapters, Executive Markdown/HTML Format, and Fail-Closed HITL Approval Gates
- **Verified Python Engine (`engine/bi_analyst/`):** Programmatically enforced closure assertions (`ReconciliationError`), automatic P&L reclassification detection, silent-failure warehouse monitor, and SHA-256-pinned fail-closed `ApprovalGate`.
- **Zero-Setup DuckDB Sandbox & CI:** Deterministic 24-month B2B SaaS + Commercial Revenue & P&L database seeder, end-to-end demo runner, CLI health monitor, pytest suite, and GitHub Actions workflow.

# 5-Phase Root-Cause Deep-Dive & Insights Methodology

Structured diagnostic pipeline to convert an anomaly, variance gap, or executive question into a verified, boardroom-ready insight.

---

## The 5-Phase Pipeline

### Phase 1 — Headline Quantification
- Pull core KPIs (`Net Revenue`, `Bookings / ARR`, `Gross Margin %`, `%VC`, `Win Rate`, `ACV`) with **YoY**, **vs Plan**, and **vs Rolling Forecast**.
- Quantify the exact dollar and percentage-point magnitude of the anomaly.

### Phase 2 — Algebraic Decomposition (First Split)
Break the headline KPI into its governing drivers before drilling into segments:
- **Commercial Revenue:** `Net Revenue = Units × ASP` (or `Closed-Won Deals × ACV`)
- **GTM Pipeline:** `Bookings = MQLs × (SQL/MQL) × (Opp/SQL) × Win Rate × ACV`
- **SaaS ARR:** `ΔARR = New + Expansion - Contraction - Churn`
- **Profitability (P&L):** `Δ%VC = SUM(ΔP&L Line Rate)` AND `Δ%VC = Rate Effect + Mix Effect`

Identify which top-level component explains `>50%` of the variance.

### Phase 3 — Ranked Driver & Dragger Attribution
- Run `absolute_bridge()` or `ratio_decomposition()` at top granularity (`segment`, `product_line`, `region`).
- Auto deep-dive the **top 3 draggers** one grain deeper (`segment → product_line × region` or `deal_tier`), re-centering ratio mix on the parent slice's LY KPI.
- Always show **both Top Draggers and Top Boosters** so stakeholders see offsets clearly.

### Phase 4 — Temporal Event & Operational Correlation
Cross-check the timing and concentration of the top draggers against operational context:
- Pricing / discount policy changes or promotional campaigns
- Product launches, packaging changes, or tier migrations
- Infrastructure incidents, SLA outages, or support ticket spikes
- Accounting reclassifications (verified via `detect_reclassifications()`)
- Sales capacity / territory changes or CRM funnel hygiene breaks (e.g., speed-to-lead spike, unfollowed calls)

> **Strict Guardrail:** Observational correlation only — **never** assert causality without an experiment (RCT / A/B test). Use *"coincided with"*, *"concentrated in"*, *"correlates with"*.

### Phase 5 — Executive Synthesis & Concrete Next Step
- Synthesize in **at most 4–6 crisp bullets** (every claim backed by an exact number).
- End with 1–2 concrete, actionable follow-ups (and if any follow-up touches customer/CRM systems, route it through `references/hitl_approval_gates.md`).

---

## Auto-Trigger Thresholds for Proactive Deep Dives

Automatically initiate a deep dive (without waiting for the user to ask twice) when any threshold triggers:

| Condition | Automatic Action |
|---|---|
| Net Revenue or Bookings swings `>= 5%` WoW or MoM | Run Acceleration Bridge + Volume vs Price split |
| Gap vs Plan `> 5 pp` (or `> $100K` quarterly) | Run Dual Bridge (vs Plan AND vs Forecast) + Top 3 dragger drill |
| ACV / ASP / Win Rate moves `>= 5%` (or `>= 2 pp`) | Run Paasche + LY-Centered Ratio Decomposition |
| Gross Margin % or %VC moves `>= 1.0 pp` YoY or vs Plan | Run 2-Layer P&L Waterfall + Reclassification Check + Segment Mix |
| Single segment or product explains `> 50%` of variance | Auto drill one grain lower into that slice |
| NRR drops `< 105%` or GRR drops `< 90%` | Run Renewal-Risk & Contraction cohort analysis |

---

## Executive Writing Guardrails

1. **Numbers first:** Every bullet leads with the metric and impact (`Enterprise drove -3.4 pp / -$420K vs Plan...`).
2. **Maximum 4–6 bullets** in executive summaries; put raw slices in tables.
3. **No causal overreach:** Avoid *"caused by"* unless backed by a controlled test or deterministic formula (e.g., *"mathematically driven by"*).
4. **No filler or alarmist wording:** Prefer *"driven by"*, *"impacted by"*, *"offset by"*, *"concentrated in"*.
5. **Reconcile before speaking:** Never publish a table whose component rows fail to sum to the total.

# Full P&L & Unit Economics Methodology (Revenue → Gross Margin → %VC → EBITDA)

A rigorous **2-layer FP&A & Commercial Finance framework** to diagnose profitability from top-line Gross Revenue all the way down to **Gross Margin**, **Variable Contribution (VC / %VC)**, and **Operating Income / EBITDA**.

Every margin percentage (`Gross Margin %`, `%VC`, `EBITDA Margin %`) is a weighted ratio with **Net Revenue** as denominator — meaning it plugs directly into `references/methodology_ratio_decomposition.md`.

---

## 1. Canonical Management P&L Structure

Sign convention used throughout the semantic layer and Python engine:
- **Revenue lines** are stored as **positive (`+`)**.
- **Contra-revenue (discounts/refunds) and cost lines** are stored as **negative (`-`)**.
- Therefore, every subtotal is an exact algebraic **sum** (`Gross Profit = Net Revenue + SUM(COGS lines)`), eliminating sign-confusion bugs in waterfalls.

> **Step 0 Mandatory Check:** Before running any P&L query on a new warehouse table, run `SELECT line_item, SIGN(SUM(amount)) FROM ... GROUP BY 1` to verify whether costs are stored positive or negative!

### Top-to-Bottom Walk

| P&L Tier | Line Items | Standard % Denominator | Ownership |
|---|---|---|---|
| **Gross Revenue** | Subscription License, Usage/Consumption, Services/Onboarding | — | CRO / Sales |
| *(Less) Contra-Revenue* | Commercial Discounts, Promo Credits, Refunds & Chargebacks | % Gross Revenue | Sales / RevOps / Finance |
| **= Net Revenue** | `Gross Revenue + Contra-Revenue` | **100.0% Base** | CRO & CFO |
| *(Less) Cost of Goods Sold (COGS)* | Cloud Infrastructure & Hosting, Payment & Billing Fees, Customer Support & Delivery, Partner / Channel Revenue Share | % Net Revenue | CTO / CS / Channels |
| **= Gross Profit (GM%)** | `Net Revenue + SUM(COGS)` | `Gross Profit / Net Revenue` | CFO / Product |
| *(Less) Variable GTM & Delivery Costs* | Performance Marketing (Paid Acquisition), Variable Sales Commissions, Customer SLA Credits / Rebates, Variable Implementation & Solutions Engineering | % Net Revenue | CMO / CRO |
| **= Variable Contribution (%VC)** | `Gross Profit + SUM(Variable Costs)` | `VC / Net Revenue` | CRO / GM / FP&A |
| *(Less) Fixed Operating Expenses (OpEx)* | Fixed R&D / Engineering, Fixed Sales & Marketing Salaries, General & Administrative (G&A) | % Net Revenue | Executive Team |
| **= Operating Income / EBITDA (EBITDA%)** | `VC + SUM(Fixed OpEx)` | `EBITDA / Net Revenue` | CFO / CEO |

> **Default Analytical Stop-Point:** For commercial/GTM profitability reviews (segment, product line, deal tier), stop at **Variable Contribution (%VC)** because fixed OpEx allocations across segments are judgmental. Report **EBITDA** at company or business-unit level, or when explicitly requested.

---

## 2. The Two-Layer P&L Diagnostic Framework

To truly explain why Gross Margin % or %VC changed YoY or vs Plan, a single table is never enough. Combine two orthogonal layers:

### Layer 1 — Additive P&L Line-Item Waterfall (% of Net Revenue)

Express every P&L line $L$ as a rate of Net Revenue (`rate_L = SUM(line_L) / SUM(net_revenue)`):

```
rate_L_cy = SUM(line_L_cy) / SUM(net_rev_cy)
rate_L_ly = SUM(line_L_ly) / SUM(net_rev_ly)
delta_L   = (rate_L_cy - rate_L_ly) * 100   # in percentage points (pp); * 10000 for bps

# Exact additive closure:
SUM_L(delta_L) == (Margin_cy - Margin_ly) * 100 ✅
```

Answers: **"Which P&L lines moved as a share of Net Revenue, and how many pp/bps did each contribute to the margin change?"**

### Layer 2 — Segment / Product Margin Decomposition (Paasche + LY-Centered Mix)

Decompose the same total margin delta across business dimensions (`segment`, `product_line`, `deal_tier`, `region`), weighted by **Net Revenue**:

```
w_cy_i = net_rev_cy_i / total_net_rev_cy
w_ly_i = net_rev_ly_i / total_net_rev_ly

rate_impact_i  = w_cy_i * (margin_cy_i - margin_ly_i)                # Paasche Rate
mix_impact_i   = (w_cy_i - w_ly_i) * (margin_ly_i - margin_total_ly) # LY-Centered Mix
final_impact_i = rate_impact_i + mix_impact_i

# Exact additive closure:
SUM_i(final_impact_i) == Margin_cy - Margin_ly ✅
```

Answers: **"Did margin move because unit economics degraded inside segments (Rate), or because lower-margin segments/products grew faster (Mix)?"**

### Layer 1 × Layer 2 Cross-Drill (Board-Grade Insight)

Take the **top 2–3 dragging P&L lines** from Layer 1 (e.g., `Cloud Hosting COGS -1.8 pp`, `Paid Acquisition -1.1 pp`), and run Layer 2 **intra-line** on each line's own rate (`line_L / net_revenue`):
- Example finding: *"Cloud Hosting COGS degraded -1.8 pp total: -1.3 pp came from Rate deterioration inside `Self-Serve / Usage` (unoptimized compute tier), while -0.5 pp came from Mix shift toward `Enterprise Managed`."*

---

## 3. Critical P&L Analytical Traps & Reclassification Detection

### Trap A — Accounting Reclassifications (Fake Line Swings!)
One of the most dangerous silent failures in FP&A analytics: finance reclassifies a cost or fee bucket from one GL line to another between periods (e.g., moving `Onboarding / Flat Platform Fees` from `Other Services` to `Billing & Platform Fees`, or moving `Solutions Engineers` from `Fixed R&D` to `COGS Support`).
- **Symptom:** Line A swings sharply negative (`-2.0 pp`) while a sibling Line B swings sharply positive (`+1.8 pp`) with a step-change occurring cleanly on a single month boundary (e.g., Jan 1), while their sum stays smooth.
- **Automated Defense:** Always run `engine/bi_analyst/pnl.py :: detect_reclassifications()` when comparing across fiscal years.
- **Reporting Rule:** When a reclassification is detected, **bundle the two lines together** in the YoY waterfall (`Line A + Line B (Reclassified Bundle)`) and annotate the accounting cutover date so leadership never chases a phantom variance!

### Trap B — Comparing Incompatible Business Models Line-by-Line
Do not compare line-by-line rates across segments with fundamentally different revenue/cost structures without calling it out:
- **Direct SaaS vs Partner/Channel:** Partner revenue carries `Channel Commissions` COGS but near-zero `Paid Acquisition` S&M.
- **1P / Managed Services vs Pure Software:** Managed tiers carry labor/delivery COGS whereas pure software is ~85%+ gross margin.
- **Rule:** Always evaluate `Net Variable Contribution (%VC)` across models alongside line-level differences.

### Trap C — Acquisition Investment vs Structural Margin Erosion
- A spike in `Performance Marketing / Paid Acquisition` or `Promotional Credits` lowers short-term `%VC`, even if LTV/CAC is healthy and revenue is accelerating.
- Always present **Contribution Margin ex-Acquisition (`Gross Margin - Delivery/Retention Costs`)** separately from **Paid Acquisition (`S&M Variable`)** so CFO and CMO can separate *growth investment* from *unit-economics leakage*.

### Trap D — Granularity Mismatch
- Many management P&L tables are closed **monthly** (after accounting close + accruals).
- Never promise weekly P&L waterfalls from a monthly GL table; use daily commercial proxies (`Net Revenue - Discounts - Direct Payment/Cloud Est.`) and label them explicitly as *flash / unaudited estimates*.

---

## 4. Reference SQL Pattern (Monthly Management P&L)

```sql
SELECT
  EXTRACT(YEAR FROM period_month) AS fiscal_year,
  segment,
  product_line,
  deal_tier,
  SUM(gross_revenue)              AS gross_revenue,
  SUM(discounts_and_refunds)      AS discounts_and_refunds,
  SUM(net_revenue)                AS net_revenue,
  -- COGS (negative)
  SUM(cogs_cloud_hosting)         AS cogs_cloud_hosting,
  SUM(cogs_payment_billing)       AS cogs_payment_billing,
  SUM(cogs_support_delivery)      AS cogs_support_delivery,
  SUM(cogs_partner_revshare)      AS cogs_partner_revshare,
  SUM(gross_profit)               AS gross_profit,
  -- Variable GTM Costs (negative)
  SUM(var_paid_acquisition)       AS var_paid_acquisition,
  SUM(var_sales_commissions)      AS var_sales_commissions,
  SUM(var_customer_rebates)       AS var_customer_rebates,
  SUM(var_solutions_eng)          AS var_solutions_eng,
  SUM(variable_contribution)      AS variable_contribution,
  -- Fixed OpEx (negative)
  SUM(opex_fixed_rd)              AS opex_fixed_rd,
  SUM(opex_fixed_sm)              AS opex_fixed_sm,
  SUM(opex_fixed_ga)              AS opex_fixed_ga,
  SUM(ebitda)                     AS ebitda
FROM fct_monthly_pnl
WHERE period_month BETWEEN DATE '2025-07-01' AND DATE '2026-09-01'
GROUP BY 1, 2, 3, 4;
```

# GTM, Sales & Marketing Revenue Analytics Methodology

Domain reference for B2B SaaS, Subscription, and Commercial Revenue teams (CRO, VP Sales, VP Marketing, RevOps). Covers recurring revenue mechanics, pipeline health, marketing funnel efficiency, renewal-risk detection, and expansion signals.

---

## 1. ARR / MRR Movement Waterfall (SaaS Core)

Every ARR bridge must reconcile to the penny:

```
Ending ARR = Beginning ARR
           + New Logo ARR
           + Expansion ARR (upsell, seat expansion, tier upgrade)
           + Reactivation ARR
           - Contraction ARR (downgrade, seat reduction)
           - Churned ARR (logo cancellations)
```

### Retention & Efficiency Ratios (Always Weighted by Beginning ARR)
- **Gross Revenue Retention (GRR):**
  `GRR = (Beginning ARR - Contraction ARR - Churned ARR) / Beginning ARR` (strictly capped at `<= 100%`)
- **Net Revenue Retention (NRR):**
  `NRR = (Beginning ARR + Expansion ARR - Contraction ARR - Churned ARR) / Beginning ARR`
- **Quick Ratio:**
  `Quick Ratio = (New ARR + Expansion ARR) / (Contraction ARR + Churned ARR)`
- **Magic Number (Quarterly S&M Efficiency):**
  `Magic Number = (Net New ARR in Q_t) / (Total S&M Expense in Q_{t-1})`

> **Pitfall:** Never compute company NRR as `AVG(account_nrr)` — always aggregate dollars first (`SUM(ending_cohort_arr) / SUM(beginning_cohort_arr)`), and decompose NRR changes across segments using `methodology_ratio_decomposition.md`!

---

## 2. Pipeline, Funnel & Sales Velocity

### Sales Velocity Identity
```
Sales Velocity ($/day) = (Open Qualified Opps × Win Rate × ACV) / Avg Sales Cycle (days)
```

### Core Funnel Ratios
| Stage Metric | Numerator | Denominator | Decomposition Weight |
|---|---|---|---|
| **MQL → SQL Rate** | Qualified SQLs | Total MQLs | MQLs by channel/campaign |
| **SQL → Opp Rate** | Created Opportunities | Qualified SQLs | SQLs by segment/source |
| **Win Rate** | Closed-Won Opps | Closed-Won + Closed-Lost Opps | Closed Opps by segment/rep |
| **ACV (Avg Contract Value)** | Closed-Won ARR | Closed-Won Opps | Won Opps by segment/product |
| **Pipeline Coverage** | Open Pipeline closing in Period | Remaining Quota / Target | — (Target typically `>= 3.0×`) |
| **Speed-to-Lead** | Median minutes from Lead Created → First Rep Touch | — | Report **median & p90**, never mean alone! |

> **Anti-Fan-Out Rule:** When joining `crm_opportunities` to `crm_activities` (calls/emails) or `billing_invoices`, **pre-aggregate child tables to `opportunity_id` / `account_id` in CTEs** before joining! Joining raw activities directly multiplies `arr_amount` by the number of calls and silently inflates pipeline and revenue.

---

## 3. Proactive GTM Operational Alerts (HITL-Gated Actions)

Three high-impact workflows that answer CRO/Sales/Marketing leaders proactively — **every outbound alert or CRM change is staged behind the Fail-Closed HITL Approval Gate (`references/hitl_approval_gates.md`)**:

### A. Renewal-Risk Early Warning
Flag active accounts renewing within **90 days** that trigger **2+ risk signals** (or 1 critical signal):
- Product usage / active seats dropped `>= 20%` vs 90-day baseline
- Account health score `< 60` (or dropped `>= 15` pts QoQ)
- Open P1/critical support tickets `>= 2` or unresolved `> 7 days`
- Zero executive sponsor / QBR touch in the last `60 days`
- High ARR at stake (`>= $25K ARR` → escalate to VP Sales + CSM; `< $25K` → CSM playbook)

**Staged Output:** Risk summary table + tailored check-in email draft per account owner → **requires human approval before sending or updating CRM risk status**.

### B. Expansion Signal Detection
Flag healthy accounts (`health_score >= 75`, `renewal_days > 60`) showing:
- Seat / license utilization `>= 85%` of contracted capacity
- Multi-product adoption interest (inbound docs/pricing visits or secondary product trial)
- Strong usage growth (`>= +25%` QoQ) with high Gross Margin

**Staged Output:** Prioritized expansion pipeline table + AE outreach brief → **requires human approval before creating CRM expansion opportunity**.

### C. Unfollowed Discovery / Sales Calls Recovery
Find completed external sales/discovery calls (`call_status = 'completed'`, `call_type IN ('discovery', 'demo', 'renewal_check')`) with **zero logged follow-up email or next-step task within 48 business hours**.

**Staged Output:** List of missed follow-ups grouped by AE + drafted follow-up email referencing call notes → **requires rep/manager approval before sending**.

---

## 4. Marketing & Channel Attribution Guardrails

- Distinguish **CAC Payback** (`S&M Cost / (New MRR × Gross Margin %)`) from raw **CPL / Cost per MQL**.
- Always check whether a dip in MQL→SQL conversion is caused by **rate drop inside channels** or **mix shift toward lower-intent paid social/syndication channels** using `methodology_ratio_decomposition.md`.
- Never claim causal ROI from last-touch attribution alone; label clearly as *first-touch*, *last-touch*, or *linear multi-touch* correlation.

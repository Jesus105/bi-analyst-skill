# Executive Commercial, Revenue & GTM Briefing — Q3 2026

## Warehouse Silent-Failure Health Check

| Status | Severity | Check | Detail |
|---|---|---|---|
| ✅ PASS | CRITICAL | `freshness:fct_revenue_daily` | Latest `order_date` = 2026-09-30 (lag 0d vs SLA <= 2d). |
| ✅ PASS | CRITICAL | `freshness:fct_monthly_pnl` | Latest `period_month` = 2026-09-01 (lag 29d vs SLA <= 35d). |
| ✅ PASS | CRITICAL | `grain_uniqueness:fct_revenue_daily` | 0 duplicate grain keys on (order_date, segment, product_line, region). |
| ✅ PASS | CRITICAL | `grain_uniqueness:fct_monthly_pnl` | 0 duplicate grain keys on (period_month, segment, product_line, deal_tier). |
| ✅ PASS | CRITICAL | `grain_uniqueness:crm_accounts_health` | 0 duplicate grain keys on (account_id). |
| ✅ PASS | CRITICAL | `ratio_bounds:win_rate` | All rows satisfy 0 <= won_deals/closed_opps <= 1.0. |
| ✅ PASS | CRITICAL | `ratio_bounds:mql_to_sql_cvr` | All rows satisfy 0 <= sqls/mqls <= 1.0. |
| ✅ PASS | CRITICAL | `pnl_sign_convention` | All P&L revenue lines >= 0 and cost lines <= 0. |
| ✅ PASS | CRITICAL | `pnl_subtotal_reconciliation` | 100% of monthly P&L rows reconcile Net Rev -> Gross Profit -> VC -> EBITDA. |
| ✅ PASS | CRITICAL | `arr_movement_identity` | 100% of ARR movement rows satisfy Beg + New + Exp - Contr - Churn == Ending. |

---

### 1. Net Revenue Bridge vs Annual Plan (Q3 2026)
**Source:** `fct_revenue_daily + fct_plan_forecast` | **Baseline:** Plan

| Plan YoY | → | Actual YoY | **Δ vs Plan** | **Gap ($)** |
|:-:|:-:|:-:|:-:|:-:|
| **+23.7%** | → | **+29.0%** | **+5.37 pp** | **+$201.4K** |

| Segment | Actual | Plan | YoY Actual | YoY Plan | **Impact (pp)** | Gap ($) |
|---|--:|--:|--:|--:|--:|--:|
| Enterprise | $2.24M | $2.00M | +38.3% | +24.0% | **+6.16** 🟢 | +$231.2K |
| Channel Partners | $720.3K | $638.7K | +42.2% | +26.1% | **+2.18** 🟢 | +$81.6K |
| Mid-Market | $1.24M | $1.20M | +26.5% | +23.0% | **+0.92** 🟢 | +$34.3K |
| SMB Self-Serve | $643.3K | $789.0K | -0.6% | +21.9% | **-3.89** 🔴 | -$145.7K |
| **TOTAL** | **$4.84M** | **$4.64M** | **+29.0%** | **+23.7%** | **+5.37 pp** ✅ | **+$201.4K** |

### 2. Net Revenue Bridge vs Rolling Forecast (Q3 2026)
**Source:** `fct_revenue_daily + fct_plan_forecast` | **Baseline:** Forecast

| Forecast YoY | → | Actual YoY | **Δ vs Forecast** | **Gap ($)** |
|:-:|:-:|:-:|:-:|:-:|
| **+24.1%** | → | **+29.0%** | **+4.95 pp** | **+$185.8K** |

| Segment | Actual | Forecast | YoY Actual | YoY Forecast | **Impact (pp)** | Gap ($) |
|---|--:|--:|--:|--:|--:|--:|
| Enterprise | $2.24M | $2.05M | +38.3% | +27.0% | **+4.87** 🟢 | +$182.6K |
| Channel Partners | $720.3K | $664.0K | +42.2% | +31.1% | **+1.50** 🟢 | +$56.3K |
| Mid-Market | $1.24M | $1.20M | +26.5% | +23.0% | **+0.92** 🟢 | +$34.3K |
| SMB Self-Serve | $643.3K | $730.8K | -0.6% | +12.9% | **-2.33** 🔴 | -$87.5K |
| **TOTAL** | **$4.84M** | **$4.65M** | **+29.0%** | **+24.1%** | **+4.95 pp** ✅ | **+$185.8K** |

### Auto Deep-Dive — `SMB Self-Serve` vs Plan by Product Line
**Source:** `fct_revenue_daily + fct_plan_forecast` | **Baseline:** Plan

| Plan YoY | → | Actual YoY | **Δ vs Plan** | **Gap ($)** |
|:-:|:-:|:-:|:-:|:-:|
| **+21.9%** | → | **-0.6%** | **-22.52 pp** | **-$145.7K** |

| Product Line | Actual | Plan | YoY Actual | YoY Plan | **Impact (pp)** | Gap ($) |
|---|--:|--:|--:|--:|--:|--:|
| Core Platform | $265.0K | $331.4K | -2.5% | +21.9% | **-10.26** 🔴 | -$66.4K |
| Security & Patching | $169.8K | $213.0K | -2.8% | +22.0% | **-6.68** 🔴 | -$43.3K |
| Enterprise Support | $113.3K | $142.0K | -2.7% | +22.0% | **-4.44** 🔴 | -$28.7K |
| Cloud Add-ons | $95.2K | $102.6K | +13.1% | +21.9% | **-1.14** 🔴 | -$7.4K |
| **TOTAL** | **$643.3K** | **$789.0K** | **-0.6%** | **+21.9%** | **-22.52 pp** ✅ | **-$145.7K** |

### 3. Blended Revenue per Won Deal Decomposition (Paasche + LY-Centered Mix)

| KPI LY | → | KPI CY | **Δ KPI** |
|:-:|:-:|:-:|:-:|
| **$572.97** | → | **$701.14** | **+$128.17** |
| | | Rate (Paasche): **+$139.09** | Mix (LY-Centered): **-$10.92** |

| Segment | Ratio LY | Ratio CY | dev LY vs Total LY | Δw (pp) | Rate | Mix | **Final** |
|---|--:|--:|--:|--:|--:|--:|--:|
| SMB Self-Serve | $305.49 | $266.05 | -$267.47 | +2.68 | -$13.82 | -$7.16 | **-$20.99** 🔴 |
| Mid-Market | $660.28 | $805.12 | +$87.31 | -0.36 | +$32.28 | -$0.31 | **+$31.97** 🟢 |
| Channel Partners | $344.17 | $489.35 | -$228.80 | -1.16 | +$30.97 | +$2.66 | **+$33.63** 🟢 |
| Enterprise | $1.1K | $1.5K | +$525.75 | -1.16 | +$89.66 | -$6.10 | **+$83.56** 🟢 |
| **TOTAL** | **$572.97** | **$701.14** | — | 0.00 | **+$139.09** | **-$10.92** | **+$128.17** ✅ |

### 4. Win Rate Decomposition by Segment (Paasche + LY-Centered Mix)

| KPI LY | → | KPI CY | **Δ KPI** |
|:-:|:-:|:-:|:-:|
| **26.29%** | → | **25.07%** | **-1.22 pp** |
| | | Rate (Paasche): **-0.78 pp** | Mix (LY-Centered): **-0.44 pp** |

| Segment | Ratio LY | Ratio CY | dev LY vs Total LY | Δw (pp) | Rate | Mix | **Final** |
|---|--:|--:|--:|--:|--:|--:|--:|
| SMB Self-Serve | 20.88% | 19.18% | -5.41 pp | +5.04 | -0.78 pp | -0.27 pp | **-1.05 pp** 🔴 |
| Channel Partners | 33.33% | 33.33% | +7.05 pp | -1.69 | +0.00 pp | -0.12 pp | **-0.12 pp** 🔴 |
| Mid-Market | 33.33% | 33.33% | +7.05 pp | -1.09 | +0.00 pp | -0.08 pp | **-0.08 pp** 🔴 |
| Enterprise | 25.00% | 25.00% | -1.29 pp | -2.26 | +0.00 pp | +0.03 pp | **+0.03 pp** 🟢 |
| **TOTAL** | **26.29%** | **25.07%** | — | 0.00 | **-0.78 pp** | **-0.44 pp** | **-1.22 pp** ✅ |

### 5. QoQ Growth Acceleration Bridge (Q3 2026 YoY vs Q2 2026 YoY)

| Prior YoY | → | Current YoY | **Acceleration** |
|:-:|:-:|:-:|:-:|
| **+27.1%** | → | **+29.0%** | **+1.95 pp** |

| Segment | YoY Prior | YoY Current | **Δ Contribution (pp)** |
|---|--:|--:|--:|
| Enterprise | +31.5% | +38.3% | **+2.90** 🟢 |
| Channel Partners | +36.7% | +42.2% | **+0.74** 🟢 |
| Mid-Market | +26.5% | +26.5% | **+0.02** |
| SMB Self-Serve | +9.4% | -0.6% | **-1.71** 🔴 |
| **TOTAL ACCELERATION** | **+27.1%** | **+29.0%** | **+1.95 pp** ✅ |

### SaaS ARR Movement Waterfall — September 2026

| Component | Amount ($) |
|---|--:|
| Beginning ARR | $6.70M |
| + New Logo ARR | +$131.9K |
| + Expansion ARR | +$97.9K |
| - Contraction ARR | -$38.6K |
| - Churned ARR | -$0.00 |
| **Ending ARR** | **$6.90M** ✅ |

**Net New ARR:** +$191.2K | **GRR:** 99.4% | **NRR:** 100.9% | **Quick Ratio:** 5.95×

### 6. Proactive GTM Alerts (Staged Behind Fail-Closed HITL Approval Gate)

- **Renewal-Risk Accounts Detected:** 3 (Total ARR at risk: **$304.0K**)
- **Expansion-Ready Accounts Detected:** 3 (Est. expansion pipeline: **$92.0K**)
- **Unfollowed Sales Calls (>48h SLA):** 3 (Pipeline touched: **$351.0K**)
- **HITL Gate Status:** **6 action proposal(s)** staged as `PENDING_APPROVAL` — **0 executed automatically**.

```
[HITL APPROVAL GATE — PENDING_APPROVAL]
  Proposal ID : prop_6284a46acf
  Action Type : crm_flag_and_renewal_alert
  Target      : hubspot_crm+email_draft
  Risk Tier   : tier_2_crm_or_customer
  Records     : ACC-101
  Summary     : Flag Meridian Freight Systems ($148,000 ARR) as CRITICAL renewal risk & notify sarah.chen@acmecloud.io
  Payload SHA : c51245e778ea9258...
  Expires At  : 2026-12-09T07:57:55.907868+00:00

[HITL APPROVAL GATE — PENDING_APPROVAL]
  Proposal ID : prop_d9d4b82c4f
  Action Type : crm_flag_and_renewal_alert
  Target      : hubspot_crm+email_draft
  Risk Tier   : tier_2_crm_or_customer
  Records     : ACC-103
  Summary     : Flag Vanguard Retail Cloud ($92,000 ARR) as CRITICAL renewal risk & notify elena.rossi@acmecloud.io
  Payload SHA : 2d9d4bdc2274fd08...
  Expires At  : 2026-12-09T07:57:55.908226+00:00
```

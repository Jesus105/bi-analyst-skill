# Acceleration Bridge Methodology (WoW / MoM / YoY Dynamics)

Measures **momentum** — not just how fast the business is growing, but whether growth is **accelerating** or **decelerating** compared to a prior benchmark period, and which exact segments/products drive the inflection.

---

## Core Formula

```
Acceleration (pp) = YoY_current_period - YoY_prior_period
```

- **Positive acceleration (`+pp`):** Growth rate is speeding up.
- **Negative acceleration (`-pp`):** Growth rate is slowing down (deceleration).

### Three Supported Cadences
- **YoY Acceleration (Year-on-Year):** `YoY(CY vs LY) - YoY(LY vs LLY)`
- **MoM Acceleration (Month-on-Month):** `YoY(Current Month) - YoY(Previous Month)`
- **WoW Acceleration (Week-on-Week):** `YoY(Current Week) - YoY(Previous Week)`

---

## Normalized Contribution Bridge (Exact Formula)

To decompose the total portfolio acceleration across groups $i$ (`segment`, `product_line`, `region`):

```
total_base_curr = SUM_i(base_curr_i)   # e.g., Total LY for current period
total_base_prev = SUM_i(base_prev_i)   # e.g., Total LY for previous period (or LLY)

contrib_curr_i  = (curr_i - base_curr_i) / total_base_curr * 100
contrib_prev_i  = (prev_i - base_prev_i) / total_base_prev * 100

delta_contrib_pp_i = contrib_curr_i - contrib_prev_i
```

### Mandatory Closure Check

```
YoY_prior_total + SUM_i(delta_contrib_pp_i) == YoY_current_total   (tolerance: ±0.02 pp)
```

Proof:
```
SUM_i(contrib_curr_i) = (SUM(curr_i) - SUM(base_curr_i)) / total_base_curr * 100 = YoY_current_total
SUM_i(contrib_prev_i) = (SUM(prev_i) - SUM(base_prev_i)) / total_base_prev * 100 = YoY_prior_total
Therefore SUM_i(delta_contrib_pp_i) = YoY_current_total - YoY_prior_total ✅
```

**Critical Rule:** The denominator is **always the portfolio total** of each base period (`total_base_curr`, `total_base_prev`), never the individual slice's base. That is what guarantees strict additivity.

---

## Presentation Layout

| Dimension | YoY Prior % | YoY Current % | Δ YoY (pp) | Contribution to Accel (pp) |
|---|--:|--:|--:|--:|
| **Starting Balance (Prior YoY)** | **+24.10%** | — | — | — |
| Enterprise | +18.2% | +29.4% | +11.2 pp | **+4.15** 🟢 |
| Mid-Market | +31.0% | +35.8% | +4.8 pp | **+1.42** 🟢 |
| Self-Serve / SMB | +26.5% | +19.1% | -7.4 pp | **-1.85** 🔴 |
| **Sum of Contributions** | — | — | — | **+3.72 pp** ✅ |
| **Ending Balance (Current YoY)** | — | **+27.82%** | — | **+3.72 pp** |

- Sort by `delta_contrib_pp` descending (or ascending when portfolio is sharply decelerating).
- Show top 6–8 groups; group remaining slices into `Other`.
- Always check **base effects** (e.g., *"Segment X accelerated +8 pp primarily because LY had a one-time outage / low comp, not sequential volume gain"*).

---

## Python Verification Entry Point

Use `engine/bi_analyst/bridges.py :: acceleration_bridge(df, dim_col, curr_col, base_curr_col, prev_col, base_prev_col)` — enforces strict `±0.02 pp` closure automatically.

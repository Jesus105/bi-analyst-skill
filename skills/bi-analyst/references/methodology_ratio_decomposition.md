# Ratio Decomposition Methodology (Paasche Rate + LY-Centered Mix)

A unified algebraic framework to decompose **any weighted ratio KPI** into two clean, additive components:
1. **Rate / Price Effect (Paasche):** Change caused by internal ratio movement inside each segment, evaluated at current-period weights.
2. **Mix Effect (LY-Centered):** Change caused by volume/share shifting toward higher-than-average or lower-than-average slices relative to the prior-year portfolio baseline.

---

## When to Apply

Use this methodology whenever a KPI has the form:

```
KPI_total = SUM_i(numerator_i) / SUM_i(denominator_i)
```

| KPI | Numerator | Denominator | Rate / Price Effect | Mix Effect | Higher = Better? |
|---|---|---|---|---|---|
| **ACV (Avg Contract Value)** | Won ARR | Won Deals | Deal-size shift inside segment | Shift in deal count mix across segments | Yes |
| **ASP (Avg Selling Price)** | Net Revenue | Units Sold | Unit price shift inside category | Shift in unit mix across categories | Yes |
| **Win Rate** | Closed-Won Opps | Total Closed Opps | Close-rate change inside segment | Shift in pipeline mix across segments | Yes |
| **Conversion Rate (CVR)** | Orders / SQLs | Visits / MQLs | Funnel conversion inside channel | Shift in traffic/lead channel mix | Yes |
| **Gross Margin %** | Gross Profit | Net Revenue | Margin shift inside product/segment | Shift in revenue mix across products | Yes |
| **Variable Contribution (%VC)** | Variable Contribution | Net Revenue | Unit economics shift inside segment | Shift in revenue mix across segments | Yes |
| **EBITDA Margin %** | EBITDA | Net Revenue | Profitability shift inside BU | Shift in revenue mix across BUs | Yes |
| **Discount Rate %** | Total Discounts | Gross Revenue | Discounting discipline inside tier | Shift in gross revenue mix across tiers | **No** (invert draggers) |
| **Churn Rate %** | Churned ARR | Beginning ARR | Retention change inside cohort | Shift in ARR weight across cohorts | **No** (invert draggers) |

---

## Canonical Formula (Paasche Rate + LY-Centered Mix)

For each slice $i$ in the decomposition dimension:

```
ratio_ly_i = num_ly_i / den_ly_i
ratio_cy_i = num_cy_i / den_cy_i

w_ly_i = den_ly_i / total_den_ly
w_cy_i = den_cy_i / total_den_cy

kpi_total_ly = total_num_ly / total_den_ly     # Portfolio LY benchmark (Mix pivot)
dev_ly_i     = ratio_ly_i - kpi_total_ly       # Slice deviation vs portfolio LY

rate_impact_i  = w_cy_i * (ratio_cy_i - ratio_ly_i)           # Paasche Rate/Price
mix_impact_i   = (w_cy_i - w_ly_i) * (ratio_ly_i - kpi_total_ly)  # LY-Centered Mix
final_impact_i = rate_impact_i + mix_impact_i
```

### Intuitive Reading (Executive-Ready)

- **Rate / Price Effect (`w_cy_i * Δratio_i`):** *"Holding today's mix constant, how much did the portfolio KPI move purely because slice `i` improved or degraded its own internal rate?"*
- **Mix Effect (`Δw_i * (ratio_ly_i - kpi_total_ly)`):** *"How much did slice `i` pull the portfolio average up or down by gaining/losing share, given whether it started above or below the portfolio average?"*
  - Above-average slice (`dev_ly_i > 0`) **gains** share (`Δw > 0`) → **Positive Mix** (booster)
  - Above-average slice (`dev_ly_i > 0`) **loses** share (`Δw < 0`) → **Negative Mix** (dragger)
  - Below-average slice (`dev_ly_i < 0`) **gains** share (`Δw > 0`) → **Negative Mix** (dragger — dilutive growth)
  - Below-average slice (`dev_ly_i < 0`) **loses** share (`Δw < 0`) → **Positive Mix** (booster — shedding dilutive volume)

---

## Proof of Exact Mathematical Closure

```
SUM_i(rate_impact_i) + SUM_i(mix_impact_i)
  = SUM(w_cy_i * ratio_cy_i) - SUM(w_cy_i * ratio_ly_i)
    + SUM(w_cy_i * ratio_ly_i) - SUM(w_ly_i * ratio_ly_i)
    - kpi_total_ly * (SUM(w_cy_i) - SUM(w_ly_i))
  = kpi_total_cy - kpi_total_ly - kpi_total_ly * (1 - 1)
  = kpi_total_cy - kpi_total_ly ✅
```

**Mandatory Tolerance:** `abs(SUM(final_impact_i) - (kpi_total_cy - kpi_total_ly)) < 1e-6`.

---

## Handling Edge Cases (New & Churned / Zero-Denominator Slices)

Silent failures happen when a new product launches (`den_ly_i = 0, den_cy_i > 0`) or a legacy product sunsets (`den_ly_i > 0, den_cy_i = 0`):

| Case | Condition | Exact Treatment (Preserves Closure!) |
|---|---|---|
| **Standard slice** | `den_ly > 0` and `den_cy > 0` | Standard Paasche Rate + LY-Centered Mix |
| **Newly launched slice** | `den_ly == 0` and `den_cy > 0` | `rate_impact = 0`, `mix_impact = w_cy * (ratio_cy - kpi_total_ly)` (pure mix entry) |
| **Discontinued slice** | `den_ly > 0` and `den_cy == 0` | `rate_impact = 0`, `mix_impact = (0 - w_ly) * (ratio_ly - kpi_total_ly)` (pure mix exit) |
| **Inactive both periods** | `den_ly == 0` and `den_cy == 0` | Drop or set all impacts = `0.0` |

Verify algebraically that this edge-case rule **still closes to zero error**:
- New slice contributes `w_cy * (ratio_cy - kpi_total_ly) = w_cy * ratio_cy - w_cy * kpi_total_ly`.
- Discontinued slice contributes `-w_ly * ratio_ly + w_ly * kpi_total_ly`.
- Across all slices, `SUM(w_cy) = 1` and `SUM(w_ly) = 1`, so all `kpi_total_ly` terms cancel identically!

---

## Comparison of Decomposition Variants

Why Paasche + LY-Centered Mix is our default:

| Variant | Rate Formula | Mix Formula | Interaction Term (`Σ Δw Δr`) | Notes |
|---|---|---|---|---|
| **Paasche + LY-Centered (Default)** | `w_cy * Δr` | `Δw * (r_ly - R_ly)` | Absorbed into Rate | Aligns directly with standard FP&A / commercial price-volume-mix tables; intuitive `dev vs LY` column |
| Laspeyres + CY-Centered | `w_ly * Δr` | `Δw * (r_cy - R_cy)` | Absorbed into Mix | Closes identically at total, shifts interaction into Mix |
| Bennet (Symmetric) | `0.5*(w_cy+w_ly)*Δr` | `Δw*(0.5*(r_cy+r_ly) - R_mid)` | Split 50/50 | Purely symmetric; slightly less intuitive for executives |

> **Never mix formulas mid-analysis.** Once a company adopts a standard, keep it consistent across weekly, monthly, and board reporting.

---

## Recursive Deep-Dive Rule

When drilling into a top dragger (e.g., `Enterprise` segment dragging blended ACV or Gross Margin %):
1. Filter rows to `segment = 'Enterprise'`.
2. Re-run `ratio_decomposition()` grouped by `product_line × region`.
3. **Critical:** Mix MUST be centered on **`kpi_Enterprise_ly`** (the parent segment's LY ratio), NOT `kpi_company_ly` — otherwise intra-segment contributions will not close to `Δkpi_Enterprise`.
4. Report **Top Draggers** and **Top Boosters** so leaders immediately see what dragged and what partially offset it.

---

## Operational Guardrails

1. **NEVER average pre-computed row ratios** (`AVG(margin_pct)` or `AVG(win_rate)` is mathematically wrong). Always aggregate `SUM(numerator)` and `SUM(denominator)` first.
2. **Sign inversion for "lower is better" KPIs** (Discount %, Churn %, Claims %, Cost Rate %): positive `final_impact` values are **draggers (`🔴`)**, negative values are **boosters (`🟢`)**. Set `higher_is_better=False` in `engine/bi_analyst/bridges.py`.
3. **Always show `dev LY vs Total LY`** in the output table so stakeholders can visually verify why a share gain helped or hurt.

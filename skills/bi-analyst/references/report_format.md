# Executive Report & Bridge Formatting Standard

Canonical Markdown and Google-Docs/email-ready HTML formatting rules so every analysis looks consistent, scannable, and immediately ready to share with the CRO, CFO, or VP of Sales/Marketing.

---

## 1. Default Output: Structured Markdown

Use Markdown by default unless the user explicitly asks for HTML, Slack blocks, or an email draft.

### Bridge Header Block
Always open with a compact 4-column summary showing baseline → actual → delta:

```markdown
## Net Revenue Bridge vs Plan — Q3 2026 by Segment

**Source:** `fct_revenue_daily` + `fct_plan_forecast` | **Comparison:** Calendar YoY + vs Plan & Rolling Forecast

| Plan YoY (Base) | → | Actual YoY | **Δ vs Plan** |
|:-:|:-:|:-:|:-:|
| **+24.0%** | → | **+21.4%** | **-2.6 pp (-$410K)** |
```

For **Ratio Decompositions** (ACV, ASP, Win Rate, Gross Margin %, %VC), include the **Rate vs Mix split** directly in the second row:

```markdown
| Gross Margin LY | → | Gross Margin CY | **Δ Margin** |
|:-:|:-:|:-:|:-:|
| **78.40%** | → | **76.15%** | **-2.25 pp** |
| | | Rate (Paasche): **-1.45 pp** | Mix (LY-Centered): **-0.80 pp** |
```

### Status Markers (Consistent Across All Tables)
| Marker | Meaning |
|---|---|
| `✅` | Mathematical closure verified programmatically (`SUM(parts) == Total` within tolerance) |
| `🔴` | Top 3 Draggers (unfavourable contribution) |
| `🟢` | Top 3 Boosters (favourable contribution) |
| `🟡` | Near-zero / borderline variance (within `±0.2 pp` of baseline) or reclassification watch |

### Dual-Baseline Rule (Plan AND Forecast)
When both Plan and Rolling Forecast exist, present **two cleanly separated sections**:
- `### 1. Bridge vs Annual Plan`
- `### 2. Bridge vs Rolling Forecast`

Never mash Plan and Forecast variance columns into a single ambiguous bridge table.

### Deep-Dive Layout (Top Draggers)
For each top dragger drilled down one level:
1. Sub-header with parent slice's internal LY → CY delta and dominant driver (`Rate` vs `Mix`).
2. **Top Draggers** table (child slices contributing negatively).
3. **Top Boosters** table (child slices offsetting the drag).

### Executive Observations (Max 4–6 Bullets)
Close every report with:
1. Headline magnitude + primary algebraic driver (`Volume vs Price`, `Rate vs Mix`, or `top P&L line`).
2. Top 1–2 draggers with exact impact and mechanism.
3. Notable positive offsets / boosters or base-effect context.
4. Any detected data-quality caveats (e.g., bundled P&L reclassification).
5. Concrete follow-up action / next drill offered to the stakeholder.

---

## 2. Executive HTML Mode (Google Docs / Email Safe)

Generate inline-styled HTML **only when explicitly requested** (e.g., *"weekly executive HTML report"*, *"ready to paste into Google Docs / email"*).

### Color Palette
- Positive / favourable metric: `#2E7D32` (deep executive green)
- Negative / unfavourable metric: `#C62828` (crisp crimson red)
- Neutral / metadata footer: `#6B7280` (muted slate gray)

### Conditional Color Coding Rule (High-Signal Executive Convention)
Avoid "Christmas tree" clutter by coloring metrics conditionally based on each dimension's classification:

| Classification | Colored | Left Uncolored (Plain Black) |
|---|---|---|
| **Headline Summary Row** | **ALL** metrics colored by sign (`+` green, `-` red) | None |
| **Driver Dimension** | Positive metrics → green (`#2E7D32`) | Minor negative sub-metrics stay plain text |
| **Dragger Dimension** | Negative metrics → red (`#C62828`) | Minor positive sub-metrics stay plain text |

Example:
- **Driver:** `<b>Enterprise</b> <span style="color:#2E7D32;">+31% YoY</span> (<span style="color:#2E7D32;">+4.2 pp vs Plan</span>, -0.4 pp vs Forecast)`
- **Dragger:** `<b>Self-Serve SMB</b> +12% YoY (<span style="color:#C62828;">-6.8 pp vs Plan</span>, <span style="color:#C62828;">-3.1 pp vs Forecast</span>)`

### Rounding & Units
- **Executive headline bullets:** Percentages to integers or 1 decimal (`+21.4%`), currency to 3 significant digits (`$14.8M`, `$410K`), pp gaps to 1–2 decimals.
- **Bridge / P&L tables:** Always keep **2 decimals** (`+1.45 pp`, `-$0.42M`) so reviewers can visually verify row sums!

---

## 3. Vocabulary Guardrails

- **Use:** `driven by`, `impacted by`, `offset by`, `accelerated by`, `concentrated in`, `coincided with` (ES: `impulsado por`, `impactado por`, `compensado por`, `concentrado en`).
- **Avoid:** vague or sensational words (`crushed`, `tanked`, `skyrocketed`, `dragged down brutally`; ES: `lastrado`, `presionado`, `desplomado`).
- **Never ignore missing segments silently:** If a dimension has `"Unassigned"` or `NULL` revenue, surface it explicitly as a CRM/data hygiene finding rather than dropping it (dropping breaks reconciliation!).

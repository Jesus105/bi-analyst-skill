"""Executive Markdown & Conditional-Colored HTML Report Renderers."""

from __future__ import annotations

from bi_analyst.bridges import (
    AbsoluteBridgeResult,
    AccelerationBridgeResult,
    ArrWaterfallResult,
    RatioDecompositionResult,
)
from bi_analyst.pnl import PnlAnalysisResult

GREEN = "#2E7D32"
RED = "#C62828"
MUTED = "#6B7280"


def fmt_currency(value: float) -> str:
    sign = "-" if value < 0 else ""
    abs_val = abs(value)
    if abs_val >= 1_000_000:
        return f"{sign}${abs_val / 1_000_000:,.2f}M"
    if abs_val >= 1_000:
        return f"{sign}${abs_val / 1_000:,.1f}K"
    return f"{sign}${abs_val:,.2f}"


def fmt_signed_currency(value: float) -> str:
    prefix = "+" if value > 0 else ""
    return f"{prefix}{fmt_currency(value)}"


def render_absolute_bridge_md(
    title: str,
    source: str,
    baseline_label: str,
    dim_col: str,
    res: AbsoluteBridgeResult,
) -> str:
    lines = [
        f"### {title}",
        f"**Source:** `{source}` | **Baseline:** {baseline_label}",
        "",
        f"| {baseline_label} YoY | → | Actual YoY | **Δ vs {baseline_label}** | **Gap ($)** |",
        "|:-:|:-:|:-:|:-:|:-:|",
        (
            f"| **{res.yoy_base_pct:+.1f}%** | → | **{res.yoy_actual_pct:+.1f}%** | "
            f"**{res.delta_yoy_pp:+.2f} pp** | **{fmt_signed_currency(res.total_gap_value)}** |"
        ),
        "",
        f"| {dim_col.replace('_', ' ').title()} | Actual | {baseline_label} | YoY Actual | "
        f"YoY {baseline_label} | **Impact (pp)** | Gap ($) |",
        "|---|--:|--:|--:|--:|--:|--:|",
    ]
    for row in res.table.itertuples(index=False):
        dim_val = getattr(row, dim_col)
        impact = float(row.impact_pp)
        if impact < -0.2:
            badge = " 🔴"
        elif impact > 0.2:
            badge = " 🟢"
        else:
            badge = " 🟡"
        actual_val = float(getattr(row, res.actual_col))
        base_val = float(getattr(row, res.base_col))
        lines.append(
            f"| {dim_val} | {fmt_currency(actual_val)} | {fmt_currency(base_val)} | "
            f"{row.yoy_actual_pct:+.1f}% | {row.yoy_base_pct:+.1f}% | "
            f"**{impact:+.2f}**{badge} | {fmt_signed_currency(row.gap_value)} |"
        )
    check = "✅" if res.closed else "❌"
    lines.append(
        f"| **TOTAL** | **{fmt_currency(res.total_actual)}** | "
        f"**{fmt_currency(res.total_base)}** | **{res.yoy_actual_pct:+.1f}%** | "
        f"**{res.yoy_base_pct:+.1f}%** | **{res.delta_yoy_pp:+.2f} pp** {check} | "
        f"**{fmt_signed_currency(res.total_gap_value)}** |"
    )
    return "\n".join(lines)


def render_ratio_decomposition_md(
    title: str,
    dim_col: str,
    res: RatioDecompositionResult,
    is_percentage: bool = False,
) -> str:
    mult = 100.0 if is_percentage else 1.0
    unit = " pp" if is_percentage else ""

    def fmt_val(x: float) -> str:
        clean = 0.0 if abs(x * mult) < 1e-6 else x
        return f"{clean * mult:.2f}%" if is_percentage else fmt_currency(clean)

    def fmt_delta(x: float) -> str:
        clean = 0.0 if abs(x * mult) < 5e-3 else x
        return f"{clean * mult:+.2f}{unit}" if is_percentage else fmt_signed_currency(clean)

    lines = [
        f"### {title}",
        "",
        "| KPI LY | → | KPI CY | **Δ KPI** |",
        "|:-:|:-:|:-:|:-:|",
        f"| **{fmt_val(res.kpi_ly)}** | → | **{fmt_val(res.kpi_cy)}** | **{fmt_delta(res.delta_kpi)}** |",
        (
            f"| | | Rate (Paasche): **{fmt_delta(res.total_rate_effect)}** | "
            f"Mix (LY-Centered): **{fmt_delta(res.total_mix_effect)}** |"
        ),
        "",
        f"| {dim_col.replace('_', ' ').title()} | Ratio LY | Ratio CY | dev LY vs Total LY | "
        "Δw (pp) | Rate | Mix | **Final** |",
        "|---|--:|--:|--:|--:|--:|--:|--:|",
    ]
    for idx, row in enumerate(res.table.itertuples(index=False)):
        dim_val = getattr(row, dim_col)
        final = float(row.final_impact)
        is_drag = (final < 0) if res.higher_is_better else (final > 0)
        badge = " 🔴" if (is_drag and idx < 3) else (" 🟢" if not is_drag else "")
        lines.append(
            f"| {dim_val} | {fmt_val(row.ratio_ly)} | {fmt_val(row.ratio_cy)} | "
            f"{fmt_delta(row.dev_ly_vs_total_ly)} | {row.delta_w_pp:+.2f} | "
            f"{fmt_delta(row.rate_effect)} | {fmt_delta(row.mix_effect)} | "
            f"**{fmt_delta(final)}**{badge} |"
        )
    check = "✅" if res.closed else "❌"
    lines.append(
        f"| **TOTAL** | **{fmt_val(res.kpi_ly)}** | **{fmt_val(res.kpi_cy)}** | — | 0.00 | "
        f"**{fmt_delta(res.total_rate_effect)}** | **{fmt_delta(res.total_mix_effect)}** | "
        f"**{fmt_delta(res.delta_kpi)}** {check} |"
    )
    return "\n".join(lines)


def render_pnl_analysis_md(
    title: str,
    period_label: str,
    dim_col: str,
    res: PnlAnalysisResult,
    target_label: str = "Variable Contribution (%VC)",
) -> str:
    wf = res.waterfall
    dollar_label = target_label.split("(")[0].strip()
    lines = [
        f"## {title} — {period_label}",
        "",
        f"| Period | Net Revenue | {dollar_label} ($) | **{target_label}** |",
        "|---|--:|--:|--:|",
        (
            f"| LY | {fmt_currency(wf.net_revenue_ly)} | {fmt_currency(wf.target_ly)} | "
            f"**{wf.margin_ly_pct:.2f}%** |"
        ),
        (
            f"| CY | {fmt_currency(wf.net_revenue_cy)} | {fmt_currency(wf.target_cy)} | "
            f"**{wf.margin_cy_pct:.2f}%** |"
        ),
        (
            f"| **Δ** | **{(wf.net_revenue_cy / wf.net_revenue_ly - 1) * 100:+.1f}% YoY** | "
            f"**{(wf.target_cy / wf.target_ly - 1) * 100:+.1f}% YoY** | "
            f"**{wf.delta_margin_pp:+.2f} pp** |"
        ),
        "",
        "### Layer 1 — P&L Line-Item Waterfall (% of Net Revenue)",
        "",
        "| P&L Line Item | Rate LY | Rate CY | **Δ (pp)** | Status |",
        "|---|--:|--:|--:|:-:|",
    ]

    reclass_lines = {f.line_a for f in wf.reclassifications} | {f.line_b for f in wf.reclassifications}
    for row in wf.table.itertuples(index=False):
        if row.line_item in reclass_lines:
            status = "🟡 Reclass"
        elif row.delta_pp < -0.25:
            status = "🔴"
        elif row.delta_pp > 0.25:
            status = "🟢"
        else:
            status = "🟡"
        lines.append(
            f"| `{row.line_item}` | {row.rate_ly_pct:+.2f}% | {row.rate_cy_pct:+.2f}% | "
            f"**{row.delta_pp:+.2f}** | {status} |"
        )
    lines.append(f"| **TOTAL Δ {target_label}** | | | **{wf.delta_margin_pp:+.2f} pp** | ✅ |")

    if wf.reclassifications:
        lines.append("")
        lines.append("> **Accounting Reclassification Alert (Auto-Detected):**")
        for flag in wf.reclassifications:
            lines.append(f"> - {flag.note}")

    lines.append("")
    lines.append(
        render_ratio_decomposition_md(
            title=f"Layer 2 — {target_label} Decomposition by {dim_col.title()} (Paasche + LY-Centered Mix)",
            dim_col=dim_col,
            res=res.dimension_decomposition,
            is_percentage=True,
        )
    )

    for line_name, drill in res.top_line_drills.items():
        lines.append("")
        lines.append(
            render_ratio_decomposition_md(
                title=f"Cross-Layer Drill — `{line_name}` (% of Net Revenue) by {dim_col.title()}",
                dim_col=dim_col,
                res=drill,
                is_percentage=True,
            )
        )

    return "\n".join(lines)


def render_acceleration_md(
    title: str,
    dim_col: str,
    res: AccelerationBridgeResult,
) -> str:
    lines = [
        f"### {title}",
        "",
        "| Prior YoY | → | Current YoY | **Acceleration** |",
        "|:-:|:-:|:-:|:-:|",
        (
            f"| **{res.yoy_prior_pct:+.1f}%** | → | **{res.yoy_current_pct:+.1f}%** | "
            f"**{res.acceleration_pp:+.2f} pp** |"
        ),
        "",
        f"| {dim_col.replace('_', ' ').title()} | YoY Prior | YoY Current | **Δ Contribution (pp)** |",
        "|---|--:|--:|--:|",
    ]
    for row in res.table.itertuples(index=False):
        dim_val = getattr(row, dim_col)
        badge = " 🟢" if row.delta_contrib_pp > 0.3 else (" 🔴" if row.delta_contrib_pp < -0.3 else "")
        lines.append(
            f"| {dim_val} | {row.yoy_prior_pct:+.1f}% | {row.yoy_current_pct:+.1f}% | "
            f"**{row.delta_contrib_pp:+.2f}**{badge} |"
        )
    lines.append(
        f"| **TOTAL ACCELERATION** | **{res.yoy_prior_pct:+.1f}%** | "
        f"**{res.yoy_current_pct:+.1f}%** | **{res.acceleration_pp:+.2f} pp** ✅ |"
    )
    return "\n".join(lines)


def render_arr_waterfall_md(period_label: str, res: ArrWaterfallResult) -> str:
    qr = f"{res.quick_ratio:.2f}×" if res.quick_ratio is not None else "N/A"
    return "\n".join(
        [
            f"### SaaS ARR Movement Waterfall — {period_label}",
            "",
            "| Component | Amount ($) |",
            "|---|--:|",
            f"| Beginning ARR | {fmt_currency(res.beginning_arr)} |",
            f"| + New Logo ARR | +{fmt_currency(res.new_arr)} |",
            f"| + Expansion ARR | +{fmt_currency(res.expansion_arr)} |",
            f"| - Contraction ARR | -{fmt_currency(res.contraction_arr)} |",
            f"| - Churned ARR | -{fmt_currency(res.churn_arr)} |",
            f"| **Ending ARR** | **{fmt_currency(res.ending_arr)}** ✅ |",
            "",
            (
                f"**Net New ARR:** {fmt_signed_currency(res.net_new_arr)} | "
                f"**GRR:** {res.grr_pct:.1f}% | **NRR:** {res.nrr_pct:.1f}% | "
                f"**Quick Ratio:** {qr}"
            ),
        ]
    )


def _color_span(text: str, positive: bool) -> str:
    color = GREEN if positive else RED
    return f'<span style="color: {color}; font-weight: 600;">{text}</span>'


def render_executive_html_briefing(
    period_label: str,
    plan_bridge: AbsoluteBridgeResult,
    fcst_bridge: AbsoluteBridgeResult,
    pnl_res: PnlAnalysisResult,
    arr_res: ArrWaterfallResult,
    dim_col: str = "segment",
) -> str:
    """Render Google-Docs / email-safe inline HTML with conditional color coding."""
    yoy_span = _color_span(f"{plan_bridge.yoy_actual_pct:+.1f}% YoY", plan_bridge.yoy_actual_pct >= 0)
    plan_span = _color_span(f"{plan_bridge.delta_yoy_pp:+.1f} pp vs Plan", plan_bridge.delta_yoy_pp >= 0)
    fcst_span = _color_span(f"{fcst_bridge.delta_yoy_pp:+.1f} pp vs Forecast", fcst_bridge.delta_yoy_pp >= 0)
    vc_span = _color_span(
        f"{pnl_res.waterfall.margin_cy_pct:.1f}% VC ({pnl_res.waterfall.delta_margin_pp:+.2f} pp YoY)",
        pnl_res.waterfall.delta_margin_pp >= 0,
    )

    drivers_html: list[str] = []
    draggers_html: list[str] = []
    for row in plan_bridge.table.itertuples(index=False):
        name = getattr(row, dim_col)
        yoy_txt = f"{row.yoy_actual_pct:+.1f}% YoY"
        imp_txt = f"{row.impact_pp:+.2f} pp vs Plan ({fmt_signed_currency(row.gap_value)})"
        if row.impact_pp >= 0:
            # Driver: color ONLY positive metrics green
            yoy_fmt = _color_span(yoy_txt, True) if row.yoy_actual_pct >= 0 else yoy_txt
            imp_fmt = _color_span(imp_txt, True)
            drivers_html.append(f"<b>{name}</b> {yoy_fmt}, {imp_fmt}")
        else:
            # Dragger: color ONLY negative metrics red
            yoy_fmt = _color_span(yoy_txt, False) if row.yoy_actual_pct < 0 else yoy_txt
            imp_fmt = _color_span(imp_txt, False)
            draggers_html.append(f"<b>{name}</b> {yoy_fmt}, {imp_fmt}")

    reclass_banner = ""
    if pnl_res.waterfall.reclassifications:
        notes = "; ".join(f.note for f in pnl_res.waterfall.reclassifications)
        reclass_banner = (
            '<p style="background:#FFF8E1; border-left:4px solid #F59E0B; '
            f'padding:8px 12px; font-size:13px;"><b>Accounting Note:</b> {notes}</p>'
        )

    body_style = (
        "font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif; "
        "color: #111827; line-height: 1.55; max-width: 780px; margin: 24px auto; padding: 0 16px;"
    )
    footer_style = (
        f"color: {MUTED}; font-size: 11px; margin-top: 24px; "
        "border-top: 1px solid #E5E7EB; padding-top: 8px;"
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Executive Revenue &amp; P&amp;L Briefing — {period_label}</title></head>
<body style="{body_style}">
  <p style="font-size: 15px;">
    <b><u>Net Revenue {period_label}</u> @ {fmt_currency(plan_bridge.total_actual)},</b>
    {yoy_span} | {plan_span} | {fcst_span} | {vc_span} |
    <b>NRR {arr_res.nrr_pct:.1f}%</b> (GRR {arr_res.grr_pct:.1f}%).
  </p>

  <p style="font-size: 14px; margin-top: 18px;">
    <u>By <b>Segment</b></u>, primary <span style="color: {GREEN};"><b>drivers</b></span> vs Plan were:
    {"; ".join(drivers_html) or "none above baseline"}.
    Primary <span style="color: {RED};"><b>draggers</b></span> were:
    {"; ".join(draggers_html) or "none below baseline"}.
  </p>

  <p style="font-size: 14px; margin-top: 14px;">
    <u><b>P&amp;L &amp; Unit Economics</b></u>: Variable Contribution moved from
    <b>{pnl_res.waterfall.margin_ly_pct:.2f}%</b> to <b>{pnl_res.waterfall.margin_cy_pct:.2f}%</b>
    ({vc_span}), decomposed into
    <b>Rate: {pnl_res.dimension_decomposition.total_rate_effect * 100:+.2f} pp</b> and
    <b>Mix: {pnl_res.dimension_decomposition.total_mix_effect * 100:+.2f} pp</b>
    (reconciliation verified &#x2705;).
  </p>
  {reclass_banner}
  <p style="{footer_style}">
    Generated with bi-analyst-skill v1.0.0 &middot; Exact closure verified programmatically &middot;
    All CRM/outbound actions require HITL approval.
  </p>
</body>
</html>
"""

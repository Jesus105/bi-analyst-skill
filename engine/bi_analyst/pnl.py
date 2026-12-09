"""Two-layer P&L & Unit Economics engine (Revenue -> Gross Margin -> %VC -> EBITDA).

Layer 1: Additive P&L line-item waterfall expressed as % of Net Revenue.
Layer 2: Paasche Rate + LY-Centered Mix decomposition across segments/products.
Bonus  : Automatic accounting reclassification detection across YoY periods.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import pandas as pd

from bi_analyst.bridges import RatioDecompositionResult, ReconciliationError, ratio_decomposition

DEFAULT_COGS_LINES: tuple[str, ...] = (
    "cogs_cloud_hosting",
    "cogs_payment_billing",
    "cogs_support_delivery",
    "cogs_partner_revshare",
)

DEFAULT_VARIABLE_COST_LINES: tuple[str, ...] = (
    "var_paid_acquisition",
    "var_sales_commissions",
    "var_customer_rebates",
    "var_solutions_eng",
)

DEFAULT_FIXED_OPEX_LINES: tuple[str, ...] = (
    "opex_fixed_rd",
    "opex_fixed_sm",
    "opex_fixed_ga",
)

DEFAULT_VC_WATERFALL_LINES: tuple[str, ...] = DEFAULT_COGS_LINES + DEFAULT_VARIABLE_COST_LINES
DEFAULT_EBITDA_WATERFALL_LINES: tuple[str, ...] = (
    DEFAULT_COGS_LINES + DEFAULT_VARIABLE_COST_LINES + DEFAULT_FIXED_OPEX_LINES
)


@dataclass(frozen=True)
class ReclassificationFlag:
    line_a: str
    line_b: str
    delta_a_pp: float
    delta_b_pp: float
    bundled_delta_pp: float
    note: str


@dataclass(frozen=True)
class PnlWaterfallResult:
    table: pd.DataFrame
    net_revenue_ly: float
    net_revenue_cy: float
    target_ly: float
    target_cy: float
    margin_ly_pct: float
    margin_cy_pct: float
    delta_margin_pp: float
    closure_error_pp: float
    reclassifications: list[ReclassificationFlag]
    closed: bool


@dataclass(frozen=True)
class PnlAnalysisResult:
    waterfall: PnlWaterfallResult
    dimension_decomposition: RatioDecompositionResult
    top_line_drills: dict[str, RatioDecompositionResult]


def detect_reclassifications(
    waterfall_df: pd.DataFrame,
    min_single_swing_pp: float = 1.0,
    max_offset_ratio: float = 0.35,
) -> list[ReclassificationFlag]:
    """Detect likely GL accounting reclassifications between two P&L periods.

    Heuristic: Two lines swing in opposite directions by >= `min_single_swing_pp`
    each, while their combined net delta is small relative to the individual swings
    (`|delta_a + delta_b| / max(|delta_a|, |delta_b|) <= max_offset_ratio`).
    """
    flags: list[ReclassificationFlag] = []
    rows = waterfall_df[["line_item", "delta_pp"]].to_dict("records")
    used: set[str] = set()

    for i, a in enumerate(rows):
        if a["line_item"] in used or abs(a["delta_pp"]) < min_single_swing_pp:
            continue
        best_match: dict | None = None
        best_ratio = float("inf")
        for b in rows[i + 1 :]:
            if b["line_item"] in used or abs(b["delta_pp"]) < min_single_swing_pp:
                continue
            # Must move in opposite directions
            if a["delta_pp"] * b["delta_pp"] >= 0:
                continue
            combined = a["delta_pp"] + b["delta_pp"]
            scale = max(abs(a["delta_pp"]), abs(b["delta_pp"]))
            ratio = abs(combined) / scale
            if ratio <= max_offset_ratio and ratio < best_ratio:
                best_ratio = ratio
                best_match = b

        if best_match is not None:
            used.add(a["line_item"])
            used.add(best_match["line_item"])
            bundled = a["delta_pp"] + best_match["delta_pp"]
            flags.append(
                ReclassificationFlag(
                    line_a=a["line_item"],
                    line_b=best_match["line_item"],
                    delta_a_pp=float(a["delta_pp"]),
                    delta_b_pp=float(best_match["delta_pp"]),
                    bundled_delta_pp=float(bundled),
                    note=(
                        f"Likely accounting reclassification: '{a['line_item']}' "
                        f"({a['delta_pp']:+.2f} pp) and '{best_match['line_item']}' "
                        f"({best_match['delta_pp']:+.2f} pp) largely offset "
                        f"(net bundled delta: {bundled:+.2f} pp). Verify GL cutover and bundle."
                    ),
                )
            )
    return flags


def pnl_waterfall(
    df_cy: pd.DataFrame,
    df_ly: pd.DataFrame,
    line_cols: Sequence[str] = DEFAULT_VC_WATERFALL_LINES,
    revenue_col: str = "net_revenue",
    target_col: str = "variable_contribution",
    tolerance_pp: float = 0.01,
) -> PnlWaterfallResult:
    """Layer 1 P&L waterfall: every cost/revenue line as % of Net Revenue.

    Assumes standard signed P&L convention where revenues are positive (+) and
    costs are negative (-), so `target = net_revenue + SUM(line_cols)`.
    """
    rev_cy = float(df_cy[revenue_col].sum())
    rev_ly = float(df_ly[revenue_col].sum())
    if rev_cy <= 0 or rev_ly <= 0:
        raise ReconciliationError("Net revenue must be positive in both CY and LY.")

    target_cy = float(df_cy[target_col].sum())
    target_ly = float(df_ly[target_col].sum())

    # Validate sign convention & internal subtotal integrity
    sum_lines_cy = sum(float(df_cy[c].sum()) for c in line_cols)
    sum_lines_ly = sum(float(df_ly[c].sum()) for c in line_cols)
    if abs((rev_cy + sum_lines_cy) - target_cy) > 1.0:
        raise ReconciliationError(
            f"CY P&L lines do not reconcile to '{target_col}': "
            f"net_rev + sum(lines) = {rev_cy + sum_lines_cy:,.2f} vs {target_cy:,.2f}. "
            "Check sign conventions (costs must be negative) or missing P&L lines."
        )
    if abs((rev_ly + sum_lines_ly) - target_ly) > 1.0:
        raise ReconciliationError(
            f"LY P&L lines do not reconcile to '{target_col}': "
            f"net_rev + sum(lines) = {rev_ly + sum_lines_ly:,.2f} vs {target_ly:,.2f}."
        )

    margin_cy_pct = (target_cy / rev_cy) * 100.0
    margin_ly_pct = (target_ly / rev_ly) * 100.0
    delta_margin_pp = margin_cy_pct - margin_ly_pct

    records: list[dict] = []
    for col in line_cols:
        amt_ly = float(df_ly[col].sum())
        amt_cy = float(df_cy[col].sum())
        rate_ly_pct = (amt_ly / rev_ly) * 100.0
        rate_cy_pct = (amt_cy / rev_cy) * 100.0
        delta_pp = rate_cy_pct - rate_ly_pct
        records.append(
            {
                "line_item": col,
                "amount_ly": amt_ly,
                "amount_cy": amt_cy,
                "rate_ly_pct": rate_ly_pct,
                "rate_cy_pct": rate_cy_pct,
                "delta_pp": delta_pp,
                "delta_bps": delta_pp * 100.0,
            }
        )

    wf_df = pd.DataFrame(records).sort_values("delta_pp", ascending=True).reset_index(drop=True)
    closure_error_pp = abs(float(wf_df["delta_pp"].sum()) - delta_margin_pp)

    if closure_error_pp > tolerance_pp:
        raise ReconciliationError(
            f"P&L waterfall failed closure: sum(delta_pp)={wf_df['delta_pp'].sum():.6f} "
            f"vs delta_margin_pp={delta_margin_pp:.6f}"
        )

    reclassifications = detect_reclassifications(wf_df)

    return PnlWaterfallResult(
        table=wf_df,
        net_revenue_ly=rev_ly,
        net_revenue_cy=rev_cy,
        target_ly=target_ly,
        target_cy=target_cy,
        margin_ly_pct=margin_ly_pct,
        margin_cy_pct=margin_cy_pct,
        delta_margin_pp=delta_margin_pp,
        closure_error_pp=closure_error_pp,
        reclassifications=reclassifications,
        closed=True,
    )


def pnl_two_layer_analysis(
    df_cy: pd.DataFrame,
    df_ly: pd.DataFrame,
    dim_cols: str | Sequence[str],
    line_cols: Sequence[str] = DEFAULT_VC_WATERFALL_LINES,
    revenue_col: str = "net_revenue",
    target_col: str = "variable_contribution",
    top_n_line_drills: int = 2,
) -> PnlAnalysisResult:
    """Run complete 2-layer P&L analysis + cross-layer drill into top dragging lines."""
    dims = [dim_cols] if isinstance(dim_cols, str) else list(dim_cols)

    # Layer 1: Additive line-item waterfall
    wf = pnl_waterfall(
        df_cy=df_cy,
        df_ly=df_ly,
        line_cols=line_cols,
        revenue_col=revenue_col,
        target_col=target_col,
    )

    # Layer 2: Merge CY & LY by dimension for Paasche + LY-Centered Mix decomposition
    agg_cols = [revenue_col, target_col, *line_cols]
    g_cy = df_cy.groupby(dims, dropna=False, as_index=False)[agg_cols].sum()
    g_ly = df_ly.groupby(dims, dropna=False, as_index=False)[agg_cols].sum()
    merged = pd.merge(g_cy, g_ly, on=dims, how="outer", suffixes=("_cy", "_ly")).fillna(0.0)

    dim_decomp = ratio_decomposition(
        df=merged,
        dim_cols=dims,
        num_cy_col=f"{target_col}_cy",
        den_cy_col=f"{revenue_col}_cy",
        num_ly_col=f"{target_col}_ly",
        den_ly_col=f"{revenue_col}_ly",
        higher_is_better=True,
    )

    # Cross-layer drill: decompose top N negative P&L lines (excluding reclass pairs)
    reclass_lines = {f.line_a for f in wf.reclassifications} | {f.line_b for f in wf.reclassifications}
    candidate_draggers = wf.table[
        (wf.table["delta_pp"] < 0) & (~wf.table["line_item"].isin(reclass_lines))
    ].head(top_n_line_drills)

    top_line_drills: dict[str, RatioDecompositionResult] = {}
    for line in candidate_draggers["line_item"].tolist():
        top_line_drills[line] = ratio_decomposition(
            df=merged,
            dim_cols=dims,
            num_cy_col=f"{line}_cy",
            den_cy_col=f"{revenue_col}_cy",
            num_ly_col=f"{line}_ly",
            den_ly_col=f"{revenue_col}_ly",
            higher_is_better=True,  # cost is negative, so higher (less negative) is better
        )

    return PnlAnalysisResult(
        waterfall=wf,
        dimension_decomposition=dim_decomp,
        top_line_drills=top_line_drills,
    )

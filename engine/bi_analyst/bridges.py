"""Mathematically closed commercial, GTM, and financial variance bridges.

Every public function enforces programmatic reconciliation and raises
`ReconciliationError` if component rows fail to close to the portfolio delta.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import pandas as pd


class ReconciliationError(ValueError):
    """Raised when a bridge or decomposition fails mathematical closure."""


@dataclass(frozen=True)
class AbsoluteBridgeResult:
    table: pd.DataFrame
    actual_col: str
    base_col: str
    total_actual: float
    total_base: float
    total_ly: float
    yoy_actual_pct: float
    yoy_base_pct: float
    delta_yoy_pp: float
    total_gap_value: float
    closure_error_pp: float
    closed: bool


@dataclass(frozen=True)
class RatioDecompositionResult:
    table: pd.DataFrame
    kpi_ly: float
    kpi_cy: float
    delta_kpi: float
    total_rate_effect: float
    total_mix_effect: float
    closure_error: float
    closed: bool
    higher_is_better: bool


@dataclass(frozen=True)
class AccelerationBridgeResult:
    table: pd.DataFrame
    yoy_prior_pct: float
    yoy_current_pct: float
    acceleration_pp: float
    closure_error_pp: float
    closed: bool


@dataclass(frozen=True)
class ArrWaterfallResult:
    beginning_arr: float
    new_arr: float
    expansion_arr: float
    contraction_arr: float
    churn_arr: float
    net_new_arr: float
    ending_arr: float
    grr_pct: float
    nrr_pct: float
    quick_ratio: float | None
    closure_error: float
    closed: bool


def absolute_bridge(
    df: pd.DataFrame,
    dim_cols: str | Sequence[str],
    actual_col: str,
    base_col: str,
    ly_col: str,
    tolerance_pp: float = 0.02,
) -> AbsoluteBridgeResult:
    """Compute an additive KPI bridge vs Plan, Forecast, or prior benchmark.

    Formula:
        impact_pp_i = (actual_i - base_i) / total_ly * 100
    Closure guarantee:
        SUM(impact_pp_i) == (total_actual / total_ly - total_base / total_ly) * 100
    """
    dims = [dim_cols] if isinstance(dim_cols, str) else list(dim_cols)
    grouped = df.groupby(dims, dropna=False, as_index=False)[[actual_col, base_col, ly_col]].sum().copy()

    total_actual = float(grouped[actual_col].sum())
    total_base = float(grouped[base_col].sum())
    total_ly = float(grouped[ly_col].sum())

    if total_ly == 0:
        raise ReconciliationError("Total LY denominator is zero; cannot compute YoY bridge.")

    yoy_actual_pct = (total_actual / total_ly - 1.0) * 100.0
    yoy_base_pct = (total_base / total_ly - 1.0) * 100.0
    delta_yoy_pp = yoy_actual_pct - yoy_base_pct
    total_gap_value = total_actual - total_base

    grouped["yoy_actual_pct"] = grouped.apply(
        lambda r: ((r[actual_col] / r[ly_col] - 1.0) * 100.0) if r[ly_col] != 0 else float("nan"),
        axis=1,
    )
    grouped["yoy_base_pct"] = grouped.apply(
        lambda r: ((r[base_col] / r[ly_col] - 1.0) * 100.0) if r[ly_col] != 0 else float("nan"),
        axis=1,
    )
    grouped["delta_yoy_pp"] = grouped["yoy_actual_pct"] - grouped["yoy_base_pct"]
    grouped["gap_value"] = grouped[actual_col] - grouped[base_col]
    grouped["impact_pp"] = (grouped[actual_col] - grouped[base_col]) / total_ly * 100.0
    grouped["share_actual_pct"] = grouped[actual_col] / total_actual * 100.0 if total_actual != 0 else 0.0

    closure_error_pp = abs(float(grouped["impact_pp"].sum()) - delta_yoy_pp)
    if closure_error_pp > tolerance_pp:
        raise ReconciliationError(
            f"Absolute bridge failed closure: sum(impact_pp)={grouped['impact_pp'].sum():.6f} "
            f"vs delta_yoy_pp={delta_yoy_pp:.6f} (err={closure_error_pp:.6f} > {tolerance_pp})"
        )

    # Smart sort: draggers first when below baseline, drivers first when above
    ascending = delta_yoy_pp < 0
    grouped = grouped.sort_values("impact_pp", ascending=ascending).reset_index(drop=True)

    return AbsoluteBridgeResult(
        table=grouped,
        actual_col=actual_col,
        base_col=base_col,
        total_actual=total_actual,
        total_base=total_base,
        total_ly=total_ly,
        yoy_actual_pct=yoy_actual_pct,
        yoy_base_pct=yoy_base_pct,
        delta_yoy_pp=delta_yoy_pp,
        total_gap_value=total_gap_value,
        closure_error_pp=closure_error_pp,
        closed=True,
    )


def ratio_decomposition(
    df: pd.DataFrame,
    dim_cols: str | Sequence[str],
    num_cy_col: str,
    den_cy_col: str,
    num_ly_col: str,
    den_ly_col: str,
    higher_is_better: bool = True,
    tolerance: float = 1e-6,
) -> RatioDecompositionResult:
    """Decompose ANY weighted ratio using Paasche Rate + LY-Centered Mix.

    Handles standard slices, newly launched slices (den_ly == 0), and
    discontinued slices (den_cy == 0) with exact mathematical closure:
        SUM(rate_effect) + SUM(mix_effect) == kpi_cy - kpi_ly
    """
    dims = [dim_cols] if isinstance(dim_cols, str) else list(dim_cols)
    grouped = (
        df.groupby(dims, dropna=False, as_index=False)[[num_cy_col, den_cy_col, num_ly_col, den_ly_col]]
        .sum()
        .copy()
    )

    total_num_cy = float(grouped[num_cy_col].sum())
    total_den_cy = float(grouped[den_cy_col].sum())
    total_num_ly = float(grouped[num_ly_col].sum())
    total_den_ly = float(grouped[den_ly_col].sum())

    if total_den_cy == 0 or total_den_ly == 0:
        raise ReconciliationError("Total denominator is zero in CY or LY; cannot decompose ratio.")

    kpi_cy = total_num_cy / total_den_cy
    kpi_ly = total_num_ly / total_den_ly
    delta_kpi = kpi_cy - kpi_ly

    grouped["w_cy"] = grouped[den_cy_col] / total_den_cy
    grouped["w_ly"] = grouped[den_ly_col] / total_den_ly
    grouped["delta_w_pp"] = (grouped["w_cy"] - grouped["w_ly"]) * 100.0

    ratio_cy_list: list[float] = []
    ratio_ly_list: list[float] = []
    dev_ly_list: list[float] = []
    rate_list: list[float] = []
    mix_list: list[float] = []

    for row in grouped.itertuples(index=False):
        num_cy = float(getattr(row, num_cy_col))
        den_cy = float(getattr(row, den_cy_col))
        num_ly = float(getattr(row, num_ly_col))
        den_ly = float(getattr(row, den_ly_col))
        w_cy = float(row.w_cy)
        w_ly = float(row.w_ly)

        r_cy = num_cy / den_cy if den_cy != 0 else float("nan")
        r_ly = num_ly / den_ly if den_ly != 0 else float("nan")

        if den_ly != 0 and den_cy != 0:
            # Standard Paasche Rate + LY-Centered Mix
            dev_ly = r_ly - kpi_ly
            rate_eff = w_cy * (r_cy - r_ly)
            mix_eff = (w_cy - w_ly) * dev_ly
        elif den_ly == 0 and den_cy != 0:
            # Newly launched slice -> pure mix entry
            dev_ly = r_cy - kpi_ly
            rate_eff = 0.0
            mix_eff = w_cy * (r_cy - kpi_ly)
        elif den_ly != 0 and den_cy == 0:
            # Discontinued slice -> pure mix exit
            dev_ly = r_ly - kpi_ly
            rate_eff = 0.0
            mix_eff = (0.0 - w_ly) * (r_ly - kpi_ly)
        else:
            dev_ly = 0.0
            rate_eff = 0.0
            mix_eff = 0.0

        ratio_cy_list.append(r_cy)
        ratio_ly_list.append(r_ly)
        dev_ly_list.append(dev_ly)
        rate_list.append(rate_eff)
        mix_list.append(mix_eff)

    grouped["ratio_ly"] = ratio_ly_list
    grouped["ratio_cy"] = ratio_cy_list
    grouped["dev_ly_vs_total_ly"] = dev_ly_list
    grouped["rate_effect"] = rate_list
    grouped["mix_effect"] = mix_list
    grouped["final_impact"] = grouped["rate_effect"] + grouped["mix_effect"]

    total_rate = float(grouped["rate_effect"].sum())
    total_mix = float(grouped["mix_effect"].sum())
    closure_error = abs(float(grouped["final_impact"].sum()) - delta_kpi)

    if closure_error > tolerance:
        raise ReconciliationError(
            f"Ratio decomposition failed closure: sum(final)={grouped['final_impact'].sum():.8f} "
            f"vs delta_kpi={delta_kpi:.8f} (err={closure_error:.8e} > {tolerance})"
        )

    # Sort worst draggers first
    sort_ascending = higher_is_better
    grouped = grouped.sort_values("final_impact", ascending=sort_ascending).reset_index(drop=True)

    return RatioDecompositionResult(
        table=grouped,
        kpi_ly=kpi_ly,
        kpi_cy=kpi_cy,
        delta_kpi=delta_kpi,
        total_rate_effect=total_rate,
        total_mix_effect=total_mix,
        closure_error=closure_error,
        closed=True,
        higher_is_better=higher_is_better,
    )


def acceleration_bridge(
    df: pd.DataFrame,
    dim_cols: str | Sequence[str],
    curr_col: str,
    base_curr_col: str,
    prev_col: str,
    base_prev_col: str,
    tolerance_pp: float = 0.02,
) -> AccelerationBridgeResult:
    """Compute a normalized contribution bridge explaining growth acceleration.

    Formula:
        contrib_curr_i = (curr_i - base_curr_i) / SUM(base_curr) * 100
        contrib_prev_i = (prev_i - base_prev_i) / SUM(base_prev) * 100
        delta_contrib_pp_i = contrib_curr_i - contrib_prev_i
    Closure guarantee:
        yoy_prior_pct + SUM(delta_contrib_pp_i) == yoy_current_pct
    """
    dims = [dim_cols] if isinstance(dim_cols, str) else list(dim_cols)
    grouped = (
        df.groupby(dims, dropna=False, as_index=False)[[curr_col, base_curr_col, prev_col, base_prev_col]]
        .sum()
        .copy()
    )

    total_curr = float(grouped[curr_col].sum())
    total_base_curr = float(grouped[base_curr_col].sum())
    total_prev = float(grouped[prev_col].sum())
    total_base_prev = float(grouped[base_prev_col].sum())

    if total_base_curr == 0 or total_base_prev == 0:
        raise ReconciliationError("Base period total is zero; cannot compute acceleration bridge.")

    yoy_current_pct = (total_curr / total_base_curr - 1.0) * 100.0
    yoy_prior_pct = (total_prev / total_base_prev - 1.0) * 100.0
    accel_pp = yoy_current_pct - yoy_prior_pct

    grouped["yoy_current_pct"] = grouped.apply(
        lambda r: ((r[curr_col] / r[base_curr_col] - 1.0) * 100.0) if r[base_curr_col] != 0 else float("nan"),
        axis=1,
    )
    grouped["yoy_prior_pct"] = grouped.apply(
        lambda r: ((r[prev_col] / r[base_prev_col] - 1.0) * 100.0) if r[base_prev_col] != 0 else float("nan"),
        axis=1,
    )
    grouped["contrib_curr_pp"] = (grouped[curr_col] - grouped[base_curr_col]) / total_base_curr * 100.0
    grouped["contrib_prev_pp"] = (grouped[prev_col] - grouped[base_prev_col]) / total_base_prev * 100.0
    grouped["delta_contrib_pp"] = grouped["contrib_curr_pp"] - grouped["contrib_prev_pp"]

    closure_error_pp = abs(float(grouped["delta_contrib_pp"].sum()) - accel_pp)
    if closure_error_pp > tolerance_pp:
        raise ReconciliationError(
            f"Acceleration bridge failed closure: sum={grouped['delta_contrib_pp'].sum():.6f} "
            f"vs accel_pp={accel_pp:.6f}"
        )

    grouped = grouped.sort_values("delta_contrib_pp", ascending=False).reset_index(drop=True)

    return AccelerationBridgeResult(
        table=grouped,
        yoy_prior_pct=yoy_prior_pct,
        yoy_current_pct=yoy_current_pct,
        acceleration_pp=accel_pp,
        closure_error_pp=closure_error_pp,
        closed=True,
    )


def arr_waterfall(
    df: pd.DataFrame,
    beginning_col: str = "beginning_arr",
    new_col: str = "new_arr",
    expansion_col: str = "expansion_arr",
    contraction_col: str = "contraction_arr",
    churn_col: str = "churn_arr",
    ending_col: str = "ending_arr",
    tolerance: float = 0.01,
) -> ArrWaterfallResult:
    """Compute SaaS ARR movement waterfall, GRR, NRR, and Quick Ratio with closure check."""
    beg = float(df[beginning_col].sum())
    new = float(df[new_col].sum())
    exp = float(df[expansion_col].sum())
    con = float(df[contraction_col].sum())
    chu = float(df[churn_col].sum())
    end = float(df[ending_col].sum())

    if beg <= 0:
        raise ReconciliationError("Beginning ARR must be positive to compute GRR/NRR.")

    computed_end = beg + new + exp - con - chu
    closure_error = abs(computed_end - end)
    if closure_error > tolerance:
        raise ReconciliationError(
            f"ARR waterfall failed closure: computed ending={computed_end:,.2f} "
            f"vs reported ending={end:,.2f} (err={closure_error:,.4f})"
        )

    net_new = end - beg
    grr_pct = (beg - con - chu) / beg * 100.0
    nrr_pct = (beg + exp - con - chu) / beg * 100.0
    gross_loss = con + chu
    quick_ratio = ((new + exp) / gross_loss) if gross_loss > 0 else None

    return ArrWaterfallResult(
        beginning_arr=beg,
        new_arr=new,
        expansion_arr=exp,
        contraction_arr=con,
        churn_arr=chu,
        net_new_arr=net_new,
        ending_arr=end,
        grr_pct=grr_pct,
        nrr_pct=nrr_pct,
        quick_ratio=quick_ratio,
        closure_error=closure_error,
        closed=True,
    )

"""Tests for mathematically closed bridges & Paasche + LY-centered ratio decompositions."""

from __future__ import annotations

import pandas as pd
import pytest

from bi_analyst.bridges import (
    ReconciliationError,
    absolute_bridge,
    acceleration_bridge,
    arr_waterfall,
    ratio_decomposition,
)


def test_absolute_bridge_closes_exact() -> None:
    df = pd.DataFrame(
        [
            {"segment": "Enterprise", "actual": 135.0, "plan": 125.0, "ly": 100.0},
            {"segment": "Mid-Market", "actual": 82.0, "plan": 85.0, "ly": 70.0},
            {"segment": "SMB", "actual": 45.0, "plan": 60.0, "ly": 50.0},
            {"segment": "New Channel", "actual": 12.0, "plan": 10.0, "ly": 0.0},
        ]
    )
    res = absolute_bridge(df, "segment", "actual", "plan", "ly")
    assert res.closed is True
    assert res.closure_error_pp < 1e-9
    # Portfolio is below plan (274 vs 280), so worst dragger (SMB) sorts first
    assert res.table.iloc[0]["segment"] == "SMB"
    assert res.total_gap_value == pytest.approx(-6.0)


def test_ratio_decomposition_paasche_ly_centered_with_new_and_dead_slices() -> None:
    df = pd.DataFrame(
        [
            # Standard slice
            {"seg": "Enterprise", "num_cy": 600.0, "den_cy": 10.0, "num_ly": 500.0, "den_ly": 10.0},
            # Standard slice gaining share at lower ratio (dilutive mix)
            {"seg": "SMB", "num_cy": 240.0, "den_cy": 60.0, "num_ly": 160.0, "den_ly": 40.0},
            # Brand-new product (den_ly == 0) -> pure mix entry
            {"seg": "AI Add-on", "num_cy": 250.0, "den_cy": 10.0, "num_ly": 0.0, "den_ly": 0.0},
            # Discontinued product (den_cy == 0) -> pure mix exit
            {"seg": "Legacy", "num_cy": 0.0, "den_cy": 0.0, "num_ly": 90.0, "den_ly": 10.0},
        ]
    )
    res = ratio_decomposition(df, "seg", "num_cy", "den_cy", "num_ly", "den_ly")
    assert res.closed is True
    assert res.closure_error < 1e-12
    assert res.total_rate_effect + res.total_mix_effect == pytest.approx(res.delta_kpi, abs=1e-12)
    # New and discontinued slices must have zero rate effect (pure mix)
    ai_row = res.table[res.table["seg"] == "AI Add-on"].iloc[0]
    leg_row = res.table[res.table["seg"] == "Legacy"].iloc[0]
    assert ai_row["rate_effect"] == 0.0
    assert leg_row["rate_effect"] == 0.0


def test_ratio_decomposition_lower_is_better_inverts_dragger_sort() -> None:
    df = pd.DataFrame(
        [
            {"seg": "A", "disc_cy": 15.0, "rev_cy": 100.0, "disc_ly": 10.0, "rev_ly": 100.0},
            {"seg": "B", "disc_cy": 8.0, "rev_cy": 100.0, "disc_ly": 10.0, "rev_ly": 100.0},
        ]
    )
    # Higher discount rate is BAD -> A (+2.5pp) must sort first as worst dragger
    res = ratio_decomposition(df, "seg", "disc_cy", "rev_cy", "disc_ly", "rev_ly", higher_is_better=False)
    assert res.table.iloc[0]["seg"] == "A"
    assert res.table.iloc[0]["final_impact"] > 0


def test_acceleration_bridge_closes() -> None:
    df = pd.DataFrame(
        [
            {"seg": "Enterprise", "curr": 140.0, "base_curr": 100.0, "prev": 120.0, "base_prev": 100.0},
            {"seg": "SMB", "curr": 105.0, "base_curr": 100.0, "prev": 115.0, "base_prev": 100.0},
        ]
    )
    res = acceleration_bridge(df, "seg", "curr", "base_curr", "prev", "base_prev")
    assert res.closed is True
    assert res.closure_error_pp < 1e-9
    assert res.yoy_prior_pct + res.table["delta_contrib_pp"].sum() == pytest.approx(
        res.yoy_current_pct, abs=1e-9
    )


def test_arr_waterfall_closes_and_rejects_broken_identity() -> None:
    good = pd.DataFrame(
        [
            {
                "beginning_arr": 1000.0,
                "new_arr": 150.0,
                "expansion_arr": 120.0,
                "contraction_arr": 30.0,
                "churn_arr": 40.0,
                "ending_arr": 1200.0,
            }
        ]
    )
    res = arr_waterfall(good)
    assert res.closed is True
    assert res.grr_pct == pytest.approx(93.0)
    assert res.nrr_pct == pytest.approx(105.0)
    assert res.quick_ratio == pytest.approx(270.0 / 70.0)

    bad = good.copy()
    bad["ending_arr"] = 1250.0  # broken accounting balance!
    with pytest.raises(ReconciliationError):
        arr_waterfall(bad)

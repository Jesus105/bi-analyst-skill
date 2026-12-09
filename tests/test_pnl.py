"""Tests for 2-layer P&L waterfalls, sign-flip rejection, and reclassification detection."""

from __future__ import annotations

import pandas as pd
import pytest

from bi_analyst.bridges import ReconciliationError
from bi_analyst.pnl import (
    DEFAULT_VC_WATERFALL_LINES,
    detect_reclassifications,
    pnl_two_layer_analysis,
    pnl_waterfall,
)


def _sample_pnl_pair() -> tuple[pd.DataFrame, pd.DataFrame]:
    # LY: Net Rev 1000, Cloud -80, Pay -20, Support -90, Partner -10 -> GP 800
    #     Paid -100, Comm -60, Rebates -10, SE -30 -> VC 600 (60.0%)
    ly = pd.DataFrame(
        [
            {
                "segment": "Enterprise",
                "net_revenue": 600.0,
                "cogs_cloud_hosting": -42.0,
                "cogs_payment_billing": -12.0,
                "cogs_support_delivery": -54.0,
                "cogs_partner_revshare": -6.0,
                "var_paid_acquisition": -30.0,
                "var_sales_commissions": -42.0,
                "var_customer_rebates": -6.0,
                "var_solutions_eng": -24.0,
                "variable_contribution": 384.0,
            },
            {
                "segment": "SMB",
                "net_revenue": 400.0,
                "cogs_cloud_hosting": -38.0,
                "cogs_payment_billing": -8.0,
                "cogs_support_delivery": -36.0,
                "cogs_partner_revshare": -4.0,
                "var_paid_acquisition": -70.0,
                "var_sales_commissions": -18.0,
                "var_customer_rebates": -4.0,
                "var_solutions_eng": -6.0,
                "variable_contribution": 216.0,
            },
        ]
    )
    # CY: Intentional 2.0pp reclassification Support -> Payment, plus real Cloud erosion (-1.5pp)
    cy = pd.DataFrame(
        [
            {
                "segment": "Enterprise",
                "net_revenue": 700.0,
                "cogs_cloud_hosting": -56.0,
                "cogs_payment_billing": -28.0,  # +2.0pp cost moved here
                "cogs_support_delivery": -49.0,  # -2.0pp cost removed here
                "cogs_partner_revshare": -7.0,
                "var_paid_acquisition": -35.0,
                "var_sales_commissions": -49.0,
                "var_customer_rebates": -7.0,
                "var_solutions_eng": -28.0,
                "variable_contribution": 441.0,
            },
            {
                "segment": "SMB",
                "net_revenue": 500.0,
                "cogs_cloud_hosting": -58.0,  # heavier cloud drag
                "cogs_payment_billing": -20.0,
                "cogs_support_delivery": -35.0,
                "cogs_partner_revshare": -5.0,
                "var_paid_acquisition": -95.0,
                "var_sales_commissions": -22.5,
                "var_customer_rebates": -5.0,
                "var_solutions_eng": -7.5,
                "variable_contribution": 252.0,
            },
        ]
    )
    return cy, ly


def test_pnl_two_layer_closes_and_detects_reclassification() -> None:
    cy, ly = _sample_pnl_pair()
    res = pnl_two_layer_analysis(cy, ly, dim_cols="segment", line_cols=DEFAULT_VC_WATERFALL_LINES)

    assert res.waterfall.closed is True
    assert res.waterfall.closure_error_pp < 1e-6
    assert res.dimension_decomposition.closed is True
    assert res.dimension_decomposition.delta_kpi * 100.0 == pytest.approx(
        res.waterfall.delta_margin_pp, abs=1e-6
    )

    # Must auto-detect the Support <-> Payment reclassification!
    assert len(res.waterfall.reclassifications) == 1
    flag = res.waterfall.reclassifications[0]
    assert {flag.line_a, flag.line_b} == {"cogs_payment_billing", "cogs_support_delivery"}
    assert abs(flag.bundled_delta_pp) < 0.2

    # Cross-layer drills should skip reclassified lines and drill real draggers (cloud / paid acq)
    assert "cogs_payment_billing" not in res.top_line_drills
    assert "cogs_cloud_hosting" in res.top_line_drills


def test_pnl_waterfall_rejects_flipped_cost_sign() -> None:
    cy, ly = _sample_pnl_pair()
    broken_cy = cy.copy()
    broken_cy["cogs_cloud_hosting"] = broken_cy["cogs_cloud_hosting"].abs()  # positive cost bug!
    with pytest.raises(ReconciliationError, match="sign conventions"):
        pnl_waterfall(broken_cy, ly, line_cols=DEFAULT_VC_WATERFALL_LINES)


def test_detect_reclassifications_ignores_unmatched_swings() -> None:
    wf = pd.DataFrame(
        [
            {"line_item": "cogs_cloud_hosting", "delta_pp": -1.8},
            {"line_item": "var_paid_acquisition", "delta_pp": -1.2},
            {"line_item": "var_sales_commissions", "delta_pp": +0.1},
        ]
    )
    assert detect_reclassifications(wf) == []

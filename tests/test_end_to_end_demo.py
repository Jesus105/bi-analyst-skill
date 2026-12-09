"""End-to-end integration test executing all 5 analytical playbooks against DuckDB."""

from __future__ import annotations

from pathlib import Path

from scripts.run_demo_analysis import run_all_analyses


def test_full_demo_pipeline_closes_and_generates_reports(demo_db_path: Path) -> None:
    result = run_all_analyses(db_path=demo_db_path, export_examples=False)

    assert result["health"].all_passed is True
    assert result["plan_bridge"].closed is True
    assert result["fcst_bridge"].closed is True
    assert result["acv_decomp"].closed is True
    assert result["win_rate_decomp"].closed is True
    assert result["accel"].closed is True
    assert result["pnl_vc"].waterfall.closed is True
    assert result["pnl_ebitda"].waterfall.closed is True
    assert result["arr_res"].closed is True

    # Verify the demo warehouse triggers automatic GL reclassification detection
    reclass = result["pnl_vc"].waterfall.reclassifications
    assert len(reclass) == 1
    assert {reclass[0].line_a, reclass[0].line_b} == {
        "cogs_payment_billing",
        "cogs_support_delivery",
    }

    # Verify rendered outputs contain closure checks and conditional HTML styling
    assert "✅" in result["exec_md"]
    assert "Accounting Reclassification Alert" in result["pnl_md"]
    assert "<!DOCTYPE html>" in result["exec_html"]
    assert "PENDING_APPROVAL" in result["exec_md"]

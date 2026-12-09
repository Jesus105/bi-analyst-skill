"""End-to-end Commercial, GTM, Revenue & P&L analysis runner over DuckDB demo warehouse.

Executes 5 verified playbooks:
  1. Dual Net Revenue Bridge (vs Annual Plan AND vs Rolling Forecast) + Dragger Deep-Dive
  2. Two-Layer Full P&L Bridge (Gross Margin -> %VC -> EBITDA) + Auto Reclassification Detection
  3. Blended ACV & Win-Rate Ratio Decomposition (Paasche Rate + LY-Centered Mix)
  4. QoQ Revenue YoY Acceleration Bridge + SaaS ARR Movement Waterfall (NRR / GRR)
  5. Proactive GTM Alerts (Renewal Risk, Expansion, Unfollowed Calls) staged behind HITL Gate
"""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

from bi_analyst.approval_gate import ApprovalGate
from bi_analyst.bridges import (
    absolute_bridge,
    acceleration_bridge,
    arr_waterfall,
    ratio_decomposition,
)
from bi_analyst.gtm_alerts import (
    detect_expansion_signals,
    detect_renewal_risks,
    detect_unfollowed_calls,
    stage_gtm_actions_behind_gate,
)
from bi_analyst.monitor import run_warehouse_health_checks
from bi_analyst.pnl import (
    DEFAULT_EBITDA_WATERFALL_LINES,
    DEFAULT_VC_WATERFALL_LINES,
    pnl_two_layer_analysis,
)
from bi_analyst.reporting import (
    fmt_currency,
    render_absolute_bridge_md,
    render_acceleration_md,
    render_arr_waterfall_md,
    render_executive_html_briefing,
    render_pnl_analysis_md,
    render_ratio_decomposition_md,
)

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "data" / "demo_bi.duckdb"
EXAMPLES_DIR = ROOT / "examples"


def run_all_analyses(
    db_path: Path = DEFAULT_DB,
    export_examples: bool = False,
) -> dict[str, object]:
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        # 0. Pre-flight silent-failure monitor
        health = run_warehouse_health_checks(con)
        if not health.all_passed:
            raise RuntimeError(f"Warehouse health check failed: {health.failures}")

        # 1. Q3 2026 Net Revenue Dual Bridge (vs Plan AND vs Rolling Forecast)
        df_rev_bridge = con.execute(
            """
            WITH cy AS (
                SELECT segment, product_line,
                       SUM(net_revenue) AS actual_rev,
                       SUM(won_deals)   AS won_cy,
                       SUM(closed_opps) AS opps_cy
                FROM fct_revenue_daily
                WHERE order_date BETWEEN DATE '2026-07-01' AND DATE '2026-09-30'
                  AND is_valid_revenue = TRUE
                GROUP BY 1, 2
            ),
            ly AS (
                SELECT segment, product_line,
                       SUM(net_revenue) AS ly_rev,
                       SUM(won_deals)   AS won_ly,
                       SUM(closed_opps) AS opps_ly
                FROM fct_revenue_daily
                WHERE order_date BETWEEN DATE '2025-07-01' AND DATE '2025-09-30'
                  AND is_valid_revenue = TRUE
                GROUP BY 1, 2
            ),
            pf AS (
                SELECT segment, product_line,
                       SUM(plan_revenue)     AS plan_rev,
                       SUM(forecast_revenue) AS fcst_rev
                FROM fct_plan_forecast
                WHERE period_date BETWEEN DATE '2026-07-01' AND DATE '2026-09-30'
                GROUP BY 1, 2
            )
            SELECT
                COALESCE(cy.segment, ly.segment, pf.segment) AS segment,
                COALESCE(cy.product_line, ly.product_line, pf.product_line) AS product_line,
                COALESCE(cy.actual_rev, 0) AS actual_rev,
                COALESCE(ly.ly_rev, 0)     AS ly_rev,
                COALESCE(pf.plan_rev, 0)   AS plan_rev,
                COALESCE(pf.fcst_rev, 0)   AS fcst_rev,
                COALESCE(cy.won_cy, 0)     AS won_cy,
                COALESCE(cy.opps_cy, 0)    AS opps_cy,
                COALESCE(ly.won_ly, 0)     AS won_ly,
                COALESCE(ly.opps_ly, 0)    AS opps_ly
            FROM cy
            FULL OUTER JOIN ly ON cy.segment = ly.segment AND cy.product_line = ly.product_line
            FULL OUTER JOIN pf ON COALESCE(cy.segment, ly.segment) = pf.segment
                              AND COALESCE(cy.product_line, ly.product_line) = pf.product_line
            """
        ).fetchdf()

        plan_bridge = absolute_bridge(df_rev_bridge, "segment", "actual_rev", "plan_rev", "ly_rev")
        fcst_bridge = absolute_bridge(df_rev_bridge, "segment", "actual_rev", "fcst_rev", "ly_rev")

        # Auto deep-dive on top dragger (most negative impact_pp) vs Plan
        top_dragger_seg = str(plan_bridge.table.loc[plan_bridge.table["impact_pp"].idxmin(), "segment"])
        dragger_drill = absolute_bridge(
            df_rev_bridge[df_rev_bridge["segment"] == top_dragger_seg],
            "product_line",
            "actual_rev",
            "plan_rev",
            "ly_rev",
        )

        # 2. Ratio Decompositions: Blended Revenue/Deal (ACV Proxy) & Win Rate
        acv_decomp = ratio_decomposition(
            df_rev_bridge,
            dim_cols="segment",
            num_cy_col="actual_rev",
            den_cy_col="won_cy",
            num_ly_col="ly_rev",
            den_ly_col="won_ly",
            higher_is_better=True,
        )
        win_rate_decomp = ratio_decomposition(
            df_rev_bridge,
            dim_cols="segment",
            num_cy_col="won_cy",
            den_cy_col="opps_cy",
            num_ly_col="won_ly",
            den_ly_col="opps_ly",
            higher_is_better=True,
        )

        # 3. Q3 2026 vs Q2 2026 YoY Acceleration Bridge
        df_accel = con.execute(
            """
            WITH q3_26 AS (
                SELECT segment, SUM(net_revenue) AS curr
                FROM fct_revenue_daily
                WHERE order_date BETWEEN DATE '2026-07-01' AND DATE '2026-09-30' AND is_valid_revenue
                GROUP BY 1
            ),
            q3_25 AS (
                SELECT segment, SUM(net_revenue) AS base_curr
                FROM fct_revenue_daily
                WHERE order_date BETWEEN DATE '2025-07-01' AND DATE '2025-09-30' AND is_valid_revenue
                GROUP BY 1
            ),
            q2_26 AS (
                SELECT segment, SUM(net_revenue) AS prev
                FROM fct_revenue_daily
                WHERE order_date BETWEEN DATE '2026-04-01' AND DATE '2026-06-30' AND is_valid_revenue
                GROUP BY 1
            ),
            q2_25 AS (
                SELECT segment, SUM(net_revenue) AS base_prev
                FROM fct_revenue_daily
                WHERE order_date BETWEEN DATE '2025-04-01' AND DATE '2025-06-30' AND is_valid_revenue
                GROUP BY 1
            )
            SELECT q3_26.segment, q3_26.curr, q3_25.base_curr, q2_26.prev, q2_25.base_prev
            FROM q3_26
            JOIN q3_25 USING (segment)
            JOIN q2_26 USING (segment)
            JOIN q2_25 USING (segment)
            """
        ).fetchdf()
        accel = acceleration_bridge(df_accel, "segment", "curr", "base_curr", "prev", "base_prev")

        # 4. Two-Layer P&L Analysis (Q3 2026 vs Q3 2025): %VC and EBITDA%
        df_pnl_cy = con.execute(
            """
            SELECT * FROM fct_monthly_pnl
            WHERE period_month BETWEEN DATE '2026-07-01' AND DATE '2026-09-01'
            """
        ).fetchdf()
        df_pnl_ly = con.execute(
            """
            SELECT * FROM fct_monthly_pnl
            WHERE period_month BETWEEN DATE '2025-07-01' AND DATE '2025-09-01'
            """
        ).fetchdf()

        pnl_vc = pnl_two_layer_analysis(
            df_cy=df_pnl_cy,
            df_ly=df_pnl_ly,
            dim_cols="segment",
            line_cols=DEFAULT_VC_WATERFALL_LINES,
            target_col="variable_contribution",
            top_n_line_drills=2,
        )
        pnl_ebitda = pnl_two_layer_analysis(
            df_cy=df_pnl_cy,
            df_ly=df_pnl_ly,
            dim_cols="segment",
            line_cols=DEFAULT_EBITDA_WATERFALL_LINES,
            target_col="ebitda",
            top_n_line_drills=1,
        )

        # 5. SaaS ARR Waterfall (Sep 2026) + Proactive GTM Alerts staged behind HITL Gate
        df_arr = con.execute(
            "SELECT * FROM fct_arr_movements WHERE period_month = DATE '2026-09-01'"
        ).fetchdf()
        arr_res = arr_waterfall(df_arr)

        df_accounts = con.execute("SELECT * FROM crm_accounts_health").fetchdf()
        df_calls = con.execute("SELECT * FROM crm_sales_calls").fetchdf()
        renewal_alerts = detect_renewal_risks(df_accounts)
        expansion_signals = detect_expansion_signals(df_accounts)
        unfollowed_calls = detect_unfollowed_calls(df_calls)

        gate = ApprovalGate()
        staged_proposals = stage_gtm_actions_behind_gate(gate, renewal_alerts, unfollowed_calls)

    finally:
        con.close()

    # Render Executive Markdown Report
    exec_md = "\n\n".join(
        [
            "# Executive Commercial, Revenue & GTM Briefing — Q3 2026",
            health.to_markdown(),
            "---",
            render_absolute_bridge_md(
                "1. Net Revenue Bridge vs Annual Plan (Q3 2026)",
                "fct_revenue_daily + fct_plan_forecast",
                "Plan",
                "segment",
                plan_bridge,
            ),
            render_absolute_bridge_md(
                "2. Net Revenue Bridge vs Rolling Forecast (Q3 2026)",
                "fct_revenue_daily + fct_plan_forecast",
                "Forecast",
                "segment",
                fcst_bridge,
            ),
            render_absolute_bridge_md(
                f"Auto Deep-Dive — `{top_dragger_seg}` vs Plan by Product Line",
                "fct_revenue_daily + fct_plan_forecast",
                "Plan",
                "product_line",
                dragger_drill,
            ),
            render_ratio_decomposition_md(
                "3. Blended Revenue per Won Deal Decomposition (Paasche + LY-Centered Mix)",
                "segment",
                acv_decomp,
                is_percentage=False,
            ),
            render_ratio_decomposition_md(
                "4. Win Rate Decomposition by Segment (Paasche + LY-Centered Mix)",
                "segment",
                win_rate_decomp,
                is_percentage=True,
            ),
            render_acceleration_md(
                "5. QoQ Growth Acceleration Bridge (Q3 2026 YoY vs Q2 2026 YoY)",
                "segment",
                accel,
            ),
            render_arr_waterfall_md("September 2026", arr_res),
            "### 6. Proactive GTM Alerts (Staged Behind Fail-Closed HITL Approval Gate)",
            (
                f"- **Renewal-Risk Accounts Detected:** {len(renewal_alerts)} "
                f"(Total ARR at risk: **{fmt_currency(sum(a.current_arr for a in renewal_alerts))}**)\n"
                f"- **Expansion-Ready Accounts Detected:** {len(expansion_signals)} "
                "(Est. expansion pipeline: "
                f"**{fmt_currency(sum(e.estimated_expansion_arr for e in expansion_signals))}**)\n"
                f"- **Unfollowed Sales Calls (>48h SLA):** {len(unfollowed_calls)} "
                "(Pipeline touched: "
                f"**{fmt_currency(sum(c.deal_arr_estimate for c in unfollowed_calls))}**)\n"
                f"- **HITL Gate Status:** **{len(staged_proposals)} action proposal(s)** staged as "
                "`PENDING_APPROVAL` — **0 executed automatically**."
            ),
            "```\n" + "\n\n".join(p.render_human_preview() for p in staged_proposals[:2]) + "\n```",
        ]
    )

    pnl_md = "\n\n---\n\n".join(
        [
            render_pnl_analysis_md(
                "Two-Layer P&L Bridge — Variable Contribution (%VC)",
                "Q3 2026 vs Q3 2025",
                "segment",
                pnl_vc,
                target_label="Variable Contribution (%VC)",
            ),
            render_pnl_analysis_md(
                "Full P&L Walk — Operating Income / EBITDA Margin",
                "Q3 2026 vs Q3 2025",
                "segment",
                pnl_ebitda,
                target_label="EBITDA Margin (%)",
            ),
        ]
    )

    exec_html = render_executive_html_briefing(
        period_label="Q3 2026",
        plan_bridge=plan_bridge,
        fcst_bridge=fcst_bridge,
        pnl_res=pnl_vc,
        arr_res=arr_res,
    )

    if export_examples:
        EXAMPLES_DIR.mkdir(parents=True, exist_ok=True)
        (EXAMPLES_DIR / "sample_executive_report.md").write_text(exec_md + "\n", encoding="utf-8")
        (EXAMPLES_DIR / "sample_pnl_bridge.md").write_text(pnl_md + "\n", encoding="utf-8")
        (EXAMPLES_DIR / "sample_executive_report.html").write_text(exec_html, encoding="utf-8")

    return {
        "health": health,
        "plan_bridge": plan_bridge,
        "fcst_bridge": fcst_bridge,
        "acv_decomp": acv_decomp,
        "win_rate_decomp": win_rate_decomp,
        "accel": accel,
        "pnl_vc": pnl_vc,
        "pnl_ebitda": pnl_ebitda,
        "arr_res": arr_res,
        "renewal_alerts": renewal_alerts,
        "expansion_signals": expansion_signals,
        "unfollowed_calls": unfollowed_calls,
        "staged_proposals": staged_proposals,
        "exec_md": exec_md,
        "pnl_md": pnl_md,
        "exec_html": exec_html,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run full Commercial, GTM & P&L demo analyses.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument(
        "--export-examples",
        action="store_true",
        help="Write generated Markdown and HTML reports to examples/",
    )
    args = parser.parse_args()
    out = run_all_analyses(args.db, export_examples=args.export_examples)
    print(out["exec_md"])
    print("\n" + "=" * 72 + "\n")
    print(out["pnl_md"])
    if args.export_examples:
        print(f"\n✅ Exported verified sample reports to {EXAMPLES_DIR}")


if __name__ == "__main__":
    main()

"""Seed a deterministic 24-month B2B SaaS + Commercial Revenue & P&L DuckDB warehouse.

Creates `data/demo_bi.duckdb` containing 7 realistic analytical tables:
  1. fct_revenue_daily    (2024-10-01 -> 2026-09-30, daily commercial & funnel data)
  2. fct_plan_forecast    (2025-10-01 -> 2026-09-30, Annual Plan vs Rolling Forecast)
  3. fct_monthly_pnl      (2024-10-01 -> 2026-09-01, full Gross Rev -> COGS -> VC -> EBITDA
                           with an intentional Jan 2026 GL reclassification!)
  4. fct_arr_movements    (2025-10-01 -> 2026-09-01, account-level ARR waterfall)
  5. crm_accounts_health  (current account snapshot with Renewal Risk & Expansion signals)
  6. crm_opportunities    (pipeline & win-rate snapshots)
  7. crm_sales_calls      (completed calls including >48h unfollowed discovery calls)
"""

from __future__ import annotations

import argparse
import math
import random
from datetime import date, datetime, timedelta
from pathlib import Path

import duckdb
import pandas as pd

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "demo_bi.duckdb"

SEGMENTS = ("Enterprise", "Mid-Market", "SMB Self-Serve", "Channel Partners")
PRODUCT_LINES = (
    "Core Platform",
    "Security & Patching",
    "Enterprise Support",
    "Cloud Add-ons",
)
REGIONS = ("North America", "EMEA", "LATAM", "APAC")
DEAL_TIERS = ("1-[<$10K]", "2-[$10K-$50K]", "3-[$50K-$150K]", "4-[$150K+]")


def _month_starts(start: date, months: int) -> list[date]:
    out: list[date] = []
    y, m = start.year, start.month
    for _ in range(months):
        out.append(date(y, m, 1))
        m += 1
        if m > 12:
            m = 1
            y += 1
    return out


def build_demo_warehouse(db_path: Path | str = DEFAULT_DB_PATH, seed: int = 42) -> Path:
    rng = random.Random(seed)
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    if db_file.exists():
        db_file.unlink()

    con = duckdb.connect(str(db_file))

    # ------------------------------------------------------------------
    # 1. fct_revenue_daily & 2. fct_plan_forecast (24 months: Oct 2024 -> Sep 2026)
    # ------------------------------------------------------------------
    seg_base = {
        "Enterprise": 18_500.0,
        "Mid-Market": 11_200.0,
        "SMB Self-Serve": 7_400.0,
        "Channel Partners": 5_800.0,
    }
    seg_yoy_growth = {
        "Enterprise": 1.29,  # Strong beat vs Plan
        "Mid-Market": 1.24,  # Solid on-plan
        "SMB Self-Serve": 1.07,  # Clear dragger vs Plan (and lower ACV growing share in deals!)
        "Channel Partners": 1.34,  # Fast accelerating channel
    }
    seg_plan_growth = {
        "Enterprise": 1.24,
        "Mid-Market": 1.23,
        "SMB Self-Serve": 1.22,
        "Channel Partners": 1.26,
    }
    seg_fcst_growth = {
        "Enterprise": 1.27,
        "Mid-Market": 1.23,
        "SMB Self-Serve": 1.13,
        "Channel Partners": 1.31,
    }
    seg_acv = {
        "Enterprise": 62_000.0,
        "Mid-Market": 21_500.0,
        "SMB Self-Serve": 4_400.0,
        "Channel Partners": 15_800.0,
    }
    prod_weight = {
        "Core Platform": 0.42,
        "Security & Patching": 0.27,
        "Enterprise Support": 0.18,
        "Cloud Add-ons": 0.13,
    }
    reg_weight = {
        "North America": 0.50,
        "EMEA": 0.26,
        "LATAM": 0.14,
        "APAC": 0.10,
    }

    rev_rows: list[dict] = []
    pf_rows: list[dict] = []

    start_dt = date(2024, 10, 1)
    end_dt = date(2026, 9, 30)
    cur = start_dt
    while cur <= end_dt:
        # Deterministic yearly progression & seasonality
        year_factor = 1.0 + 0.08 * math.sin(2.0 * math.pi * cur.timetuple().tm_yday / 365.0)
        is_weekday = 1.15 if cur.weekday() < 5 else 0.62
        is_cy = cur >= date(2025, 10, 1)
        is_q3_2026 = cur >= date(2026, 7, 1)

        for seg in SEGMENTS:
            growth = seg_yoy_growth[seg] if is_cy else 1.0
            # Intentional Q3 2026 inflection: SMB softens further, Enterprise & Channel accelerate
            if is_q3_2026 and seg == "SMB Self-Serve":
                growth *= 0.91
            elif is_q3_2026 and seg == "Enterprise":
                growth *= 1.05
            elif is_q3_2026 and seg == "Channel Partners":
                growth *= 1.04

            for prod in PRODUCT_LINES:
                # Cloud Add-ons grows rapidly in CY (slight margin drag later in P&L)
                prod_mult = 1.16 if (is_cy and prod == "Cloud Add-ons") else 1.0
                for reg in REGIONS:
                    noise = 1.0 + rng.uniform(-0.04, 0.04)
                    base_daily = (
                        seg_base[seg] * prod_weight[prod] * reg_weight[reg] * year_factor * is_weekday
                    )
                    net_rev = round(base_daily * growth * prod_mult * noise, 2)
                    disc_rate = 0.09 if seg == "Enterprise" else (0.05 if seg == "SMB Self-Serve" else 0.07)
                    if is_q3_2026 and seg == "SMB Self-Serve":
                        disc_rate += 0.025  # heavier promo discounting in Q3
                    gross_rev = round(net_rev / (1.0 - disc_rate), 2)
                    discounts = round(-(gross_rev - net_rev), 2)

                    # Deal count & ACV mechanics (realistic ratio decomposition behavior)
                    acv_mult = 0.94 if (is_q3_2026 and seg == "SMB Self-Serve") else (1.03 if is_cy else 1.0)
                    eff_acv = seg_acv[seg] * acv_mult
                    # Scale deal volume so SMB has many low-ACV deals (creating clear mix effect)
                    won_deals = max(1, int(round((net_rev * 12.0) / eff_acv)))
                    if is_q3_2026 and seg == "SMB Self-Serve":
                        won_deals = max(1, int(round(won_deals * 1.18)))  # higher low-ACV unit mix
                    win_rate = (
                        0.26
                        if seg == "Enterprise"
                        else 0.31
                        if seg == "Mid-Market"
                        else 0.22
                        if seg == "SMB Self-Serve"
                        else 0.34
                    )
                    if is_q3_2026 and seg == "SMB Self-Serve":
                        win_rate -= 0.03
                    closed_opps = max(won_deals, int(round(won_deals / win_rate)))
                    sqls = max(closed_opps, int(round(closed_opps * 2.1)))
                    mqls = max(sqls, int(round(sqls * 3.4)))
                    units = max(won_deals, int(round(net_rev / (185.0 if seg != "SMB Self-Serve" else 95.0))))

                    rev_rows.append(
                        {
                            "order_date": cur,
                            "segment": seg,
                            "product_line": prod,
                            "region": reg,
                            "is_valid_revenue": True,
                            "gross_revenue": gross_rev,
                            "discounts": discounts,
                            "net_revenue": net_rev,
                            "units_sold": units,
                            "orders_count": won_deals,
                            "won_deals": won_deals,
                            "closed_opps": closed_opps,
                            "mqls": mqls,
                            "sqls": sqls,
                        }
                    )

                    if is_cy:
                        plan_rev = round(base_daily * seg_plan_growth[seg], 2)
                        fcst_rev = round(base_daily * seg_fcst_growth[seg], 2)
                        pf_rows.append(
                            {
                                "period_date": cur,
                                "segment": seg,
                                "product_line": prod,
                                "region": reg,
                                "plan_revenue": plan_rev,
                                "forecast_revenue": fcst_rev,
                                "plan_gross_profit": round(plan_rev * 0.77, 2),
                                "forecast_gross_profit": round(fcst_rev * 0.755, 2),
                            }
                        )
        cur += timedelta(days=1)

    df_rev = pd.DataFrame(rev_rows)
    df_pf = pd.DataFrame(pf_rows)
    con.register("df_rev", df_rev)
    con.register("df_pf", df_pf)
    con.execute("CREATE TABLE fct_revenue_daily AS SELECT * FROM df_rev")
    con.execute("CREATE TABLE fct_plan_forecast AS SELECT * FROM df_pf")

    # ------------------------------------------------------------------
    # 3. fct_monthly_pnl (24 months: Oct 2024 -> Sep 2026)
    #    Includes INTENTIONAL Jan 2026 accounting reclassification:
    #    ~2.1% of Net Revenue moved from cogs_support_delivery -> cogs_payment_billing
    # ------------------------------------------------------------------
    pnl_rows: list[dict] = []
    tier_weights = {
        "Enterprise": {"3-[$50K-$150K]": 0.45, "4-[$150K+]": 0.55},
        "Mid-Market": {"2-[$10K-$50K]": 0.65, "3-[$50K-$150K]": 0.35},
        "SMB Self-Serve": {"1-[<$10K]": 0.80, "2-[$10K-$50K]": 0.20},
        "Channel Partners": {"2-[$10K-$50K]": 0.55, "3-[$50K-$150K]": 0.45},
    }

    df_rev["period_month"] = pd.to_datetime(df_rev["order_date"]).dt.to_period("M").dt.to_timestamp().dt.date
    monthly_rev = df_rev.groupby(["period_month", "segment", "product_line"], as_index=False)[
        ["gross_revenue", "discounts", "net_revenue"]
    ].sum()

    for row in monthly_rev.itertuples(index=False):
        pm: date = row.period_month
        seg: str = row.segment
        prod: str = row.product_line
        post_reclass = pm >= date(2026, 1, 1)
        is_q3_2026 = pm >= date(2026, 7, 1)

        for tier, tw in tier_weights[seg].items():
            net_rev = round(float(row.net_revenue) * tw, 2)
            gross_rev = round(float(row.gross_revenue) * tw, 2)
            disc_ref = round(net_rev - gross_rev, 2)

            # Base COGS rates (% of Net Revenue, stored NEGATIVE)
            cloud_rate = -0.075 if prod != "Cloud Add-ons" else -0.145
            if is_q3_2026 and prod == "Cloud Add-ons":
                cloud_rate -= 0.042  # real cloud compute margin erosion in Q3 2026
            if is_q3_2026 and seg == "SMB Self-Serve":
                cloud_rate -= 0.018

            # INTENTIONAL RECLASSIFICATION at 2026-01-01:
            # 2.1% of Net Revenue (Onboarding/Billing Flat Fee) moves from Support -> Payment/Billing
            if not post_reclass:
                pay_rate = -0.022
                supp_rate = -0.088 if seg != "Enterprise" else -0.068
            else:
                pay_rate = -0.043  # +2.1% cost shifted in (looks -2.1pp worse naively)
                supp_rate = -0.067 if seg != "Enterprise" else -0.047  # looks +2.1pp better naively

            partner_rate = -0.145 if seg == "Channel Partners" else -0.005

            cogs_cloud = round(net_rev * cloud_rate, 2)
            cogs_pay = round(net_rev * pay_rate, 2)
            cogs_supp = round(net_rev * supp_rate, 2)
            cogs_partner = round(net_rev * partner_rate, 2)
            gross_profit = round(net_rev + cogs_cloud + cogs_pay + cogs_supp + cogs_partner, 2)

            # Variable GTM Costs (stored NEGATIVE)
            paid_acq_rate = (
                -0.145
                if seg == "SMB Self-Serve"
                else -0.065
                if seg == "Mid-Market"
                else -0.032
                if seg == "Enterprise"
                else -0.015
            )
            if is_q3_2026 and seg in ("SMB Self-Serve", "Mid-Market"):
                paid_acq_rate -= 0.026  # higher paid acquisition spend in Q3 2026

            comm_rate = -0.085 if seg in ("Enterprise", "Mid-Market") else -0.020
            rebate_rate = -0.012 if seg == "Enterprise" else -0.006
            se_rate = -0.045 if seg == "Enterprise" else -0.018

            var_paid = round(net_rev * paid_acq_rate, 2)
            var_comm = round(net_rev * comm_rate, 2)
            var_reb = round(net_rev * rebate_rate, 2)
            var_se = round(net_rev * se_rate, 2)
            vc = round(gross_profit + var_paid + var_comm + var_reb + var_se, 2)

            # Fixed OpEx (stored NEGATIVE; slight operating leverage as revenue scales in CY)
            lev = 0.94 if pm >= date(2025, 10, 1) else 1.0
            opex_rd = round(net_rev * (-0.175 * lev), 2)
            opex_sm = round(net_rev * (-0.125 * lev), 2)
            opex_ga = round(net_rev * (-0.082 * lev), 2)
            ebitda = round(vc + opex_rd + opex_sm + opex_ga, 2)

            pnl_rows.append(
                {
                    "period_month": pm,
                    "segment": seg,
                    "product_line": prod,
                    "deal_tier": tier,
                    "gross_revenue": gross_rev,
                    "discounts_and_refunds": disc_ref,
                    "net_revenue": net_rev,
                    "cogs_cloud_hosting": cogs_cloud,
                    "cogs_payment_billing": cogs_pay,
                    "cogs_support_delivery": cogs_supp,
                    "cogs_partner_revshare": cogs_partner,
                    "gross_profit": gross_profit,
                    "var_paid_acquisition": var_paid,
                    "var_sales_commissions": var_comm,
                    "var_customer_rebates": var_reb,
                    "var_solutions_eng": var_se,
                    "variable_contribution": vc,
                    "opex_fixed_rd": opex_rd,
                    "opex_fixed_sm": opex_sm,
                    "opex_fixed_ga": opex_ga,
                    "ebitda": ebitda,
                }
            )

    df_pnl = pd.DataFrame(pnl_rows)
    con.register("df_pnl", df_pnl)
    con.execute("CREATE TABLE fct_monthly_pnl AS SELECT * FROM df_pnl")

    # ------------------------------------------------------------------
    # 4. fct_arr_movements (12 months: Oct 2025 -> Sep 2026, exact closure)
    # ------------------------------------------------------------------
    arr_rows: list[dict] = []
    months_cy = _month_starts(date(2025, 10, 1), 12)
    account_pool = [
        (f"ACC-{i:03d}", SEGMENTS[i % 4], PRODUCT_LINES[i % 4], REGIONS[i % 4], 18_000.0 + (i % 7) * 24_000.0)
        for i in range(1, 61)
    ]
    running_arr = {a[0]: a[4] for a in account_pool}

    for pm in months_cy:
        for acc_id, seg, prod, reg, _ in account_pool:
            beg = round(running_arr[acc_id], 2)
            if beg == 0.0:
                continue
            r = rng.random()
            new_arr = round(rng.uniform(8_000, 22_000), 2) if (pm.month in (1, 4, 7, 9) and r < 0.14) else 0.0
            exp_arr = round(beg * rng.uniform(0.06, 0.14), 2) if 0.14 <= r < 0.34 else 0.0
            contr_arr = round(beg * rng.uniform(0.05, 0.12), 2) if 0.86 <= r < 0.94 else 0.0
            churn_arr = beg if (r >= 0.988 and seg == "SMB Self-Serve") else 0.0
            if churn_arr > 0:
                contr_arr = 0.0
                exp_arr = 0.0
            ending = round(beg + new_arr + exp_arr - contr_arr - churn_arr, 2)
            running_arr[acc_id] = max(0.0, ending)
            arr_rows.append(
                {
                    "period_month": pm,
                    "account_id": acc_id,
                    "segment": seg,
                    "product_line": prod,
                    "region": reg,
                    "beginning_arr": beg,
                    "new_arr": new_arr,
                    "expansion_arr": exp_arr,
                    "contraction_arr": contr_arr,
                    "churn_arr": churn_arr,
                    "ending_arr": ending,
                }
            )

    df_arr = pd.DataFrame(arr_rows)
    con.register("df_arr", df_arr)
    con.execute("CREATE TABLE fct_arr_movements AS SELECT * FROM df_arr")

    # ------------------------------------------------------------------
    # 5. crm_accounts_health (Renewal Risk + Expansion candidates)
    # ------------------------------------------------------------------
    as_of = date(2026, 9, 30)
    accounts_health = pd.DataFrame(
        [
            # 3 Clear Renewal-Risk accounts
            {
                "account_id": "ACC-101",
                "account_name": "Meridian Freight Systems",
                "segment": "Enterprise",
                "product_line": "Security & Patching",
                "owner_email": "sarah.chen@acmecloud.io",
                "current_arr": 148_000.0,
                "renewal_date": date(2026, 11, 12),
                "as_of_date": as_of,
                "health_score": 42,
                "health_score_delta_qoq": -24,
                "usage_delta_qoq_pct": -31.5,
                "seat_utilization_pct": 54.0,
                "open_p1_tickets": 3,
                "days_since_sponsor_touch": 74,
                "multi_product_interest": False,
            },
            {
                "account_id": "ACC-102",
                "account_name": "Helios FinTech Group",
                "segment": "Mid-Market",
                "product_line": "Core Platform",
                "owner_email": "marcus.reed@acmecloud.io",
                "current_arr": 64_000.0,
                "renewal_date": date(2026, 11, 28),
                "as_of_date": as_of,
                "health_score": 53,
                "health_score_delta_qoq": -18,
                "usage_delta_qoq_pct": -22.0,
                "seat_utilization_pct": 61.0,
                "open_p1_tickets": 1,
                "days_since_sponsor_touch": 68,
                "multi_product_interest": False,
            },
            {
                "account_id": "ACC-103",
                "account_name": "Vanguard Retail Cloud",
                "segment": "Enterprise",
                "product_line": "Enterprise Support",
                "owner_email": "elena.rossi@acmecloud.io",
                "current_arr": 92_000.0,
                "renewal_date": date(2026, 12, 10),
                "as_of_date": as_of,
                "health_score": 57,
                "health_score_delta_qoq": -16,
                "usage_delta_qoq_pct": -14.0,
                "seat_utilization_pct": 69.0,
                "open_p1_tickets": 2,
                "days_since_sponsor_touch": 45,
                "multi_product_interest": False,
            },
            # 3 Clear Expansion-Ready accounts
            {
                "account_id": "ACC-201",
                "account_name": "Northwind BioLabs",
                "segment": "Enterprise",
                "product_line": "Core Platform",
                "owner_email": "sarah.chen@acmecloud.io",
                "current_arr": 180_000.0,
                "renewal_date": date(2027, 4, 15),
                "as_of_date": as_of,
                "health_score": 91,
                "health_score_delta_qoq": +6,
                "usage_delta_qoq_pct": +38.0,
                "seat_utilization_pct": 94.0,
                "open_p1_tickets": 0,
                "days_since_sponsor_touch": 12,
                "multi_product_interest": True,
            },
            {
                "account_id": "ACC-202",
                "account_name": "Cobalt Manufacturing",
                "segment": "Mid-Market",
                "product_line": "Security & Patching",
                "owner_email": "david.ortiz@acmecloud.io",
                "current_arr": 76_000.0,
                "renewal_date": date(2027, 3, 20),
                "as_of_date": as_of,
                "health_score": 86,
                "health_score_delta_qoq": +4,
                "usage_delta_qoq_pct": +29.5,
                "seat_utilization_pct": 89.0,
                "open_p1_tickets": 0,
                "days_since_sponsor_touch": 19,
                "multi_product_interest": True,
            },
            {
                "account_id": "ACC-203",
                "account_name": "Atlas Telecom LATAM",
                "segment": "Channel Partners",
                "product_line": "Enterprise Support",
                "owner_email": "elena.rossi@acmecloud.io",
                "current_arr": 112_000.0,
                "renewal_date": date(2027, 5, 1),
                "as_of_date": as_of,
                "health_score": 88,
                "health_score_delta_qoq": +5,
                "usage_delta_qoq_pct": +33.0,
                "seat_utilization_pct": 91.0,
                "open_p1_tickets": 0,
                "days_since_sponsor_touch": 15,
                "multi_product_interest": False,
            },
            # Healthy baseline account
            {
                "account_id": "ACC-301",
                "account_name": "Summit Healthcare Systems",
                "segment": "Enterprise",
                "product_line": "Core Platform",
                "owner_email": "marcus.reed@acmecloud.io",
                "current_arr": 125_000.0,
                "renewal_date": date(2026, 11, 20),
                "as_of_date": as_of,
                "health_score": 82,
                "health_score_delta_qoq": +1,
                "usage_delta_qoq_pct": +7.0,
                "seat_utilization_pct": 74.0,
                "open_p1_tickets": 0,
                "days_since_sponsor_touch": 21,
                "multi_product_interest": False,
            },
        ]
    )
    con.register("accounts_health", accounts_health)
    con.execute("CREATE TABLE crm_accounts_health AS SELECT * FROM accounts_health")

    # ------------------------------------------------------------------
    # 6. crm_opportunities & 7. crm_sales_calls (Unfollowed discovery calls!)
    # ------------------------------------------------------------------
    opps_df = pd.DataFrame(
        [
            {
                "opportunity_id": "OPP-01",
                "account_id": "ACC-401",
                "segment": "Enterprise",
                "stage": "Negotiation",
                "acv": 135_000.0,
                "owner_email": "sarah.chen@acmecloud.io",
                "speed_to_lead_min": 14.0,
            },
            {
                "opportunity_id": "OPP-02",
                "account_id": "ACC-402",
                "segment": "Mid-Market",
                "stage": "Proposal",
                "acv": 48_000.0,
                "owner_email": "marcus.reed@acmecloud.io",
                "speed_to_lead_min": 32.0,
            },
            {
                "opportunity_id": "OPP-03",
                "account_id": "ACC-403",
                "segment": "Enterprise",
                "stage": "Discovery",
                "acv": 110_000.0,
                "owner_email": "david.ortiz@acmecloud.io",
                "speed_to_lead_min": 19.0,
            },
            {
                "opportunity_id": "OPP-04",
                "account_id": "ACC-404",
                "segment": "SMB Self-Serve",
                "stage": "Qualification",
                "acv": 9_500.0,
                "owner_email": "elena.rossi@acmecloud.io",
                "speed_to_lead_min": 145.0,
            },
        ]
    )
    con.register("opps_df", opps_df)
    con.execute("CREATE TABLE crm_opportunities AS SELECT * FROM opps_df")

    calls_df = pd.DataFrame(
        [
            {
                "call_id": "CALL-901",
                "account_id": "ACC-401",
                "account_name": "Kestrel Aerospace",
                "owner_email": "sarah.chen@acmecloud.io",
                "call_type": "discovery",
                "call_timestamp": datetime(2026, 9, 26, 15, 0),
                "call_status": "completed",
                "followup_sent": False,
                "followup_timestamp": None,
                "hours_since_call": 96.0,
                "call_notes_summary": "Requested Linux EOL compliance matrix and 500-node enterprise quote",
                "deal_arr_estimate": 135_000.0,
            },
            {
                "call_id": "CALL-902",
                "account_id": "ACC-402",
                "account_name": "Redwood Payments",
                "owner_email": "marcus.reed@acmecloud.io",
                "call_type": "demo",
                "call_timestamp": datetime(2026, 9, 27, 18, 0),
                "call_status": "completed",
                "followup_sent": False,
                "followup_timestamp": None,
                "hours_since_call": 69.0,
                "call_notes_summary": (
                    "CISO team liked live kernel patching demo; asked for SOC2 + sandbox keys"
                ),
                "deal_arr_estimate": 68_000.0,
            },
            {
                "call_id": "CALL-903",
                "account_id": "ACC-101",
                "account_name": "Meridian Freight Systems",
                "owner_email": "sarah.chen@acmecloud.io",
                "call_type": "renewal_check",
                "call_timestamp": datetime(2026, 9, 28, 10, 0),
                "call_status": "completed",
                "followup_sent": False,
                "followup_timestamp": None,
                "hours_since_call": 53.0,
                "call_notes_summary": "Flagged unresolved P1 patching tickets blocking Q4 renewal approval",
                "deal_arr_estimate": 148_000.0,
            },
            {
                "call_id": "CALL-904",
                "account_id": "ACC-201",
                "account_name": "Northwind BioLabs",
                "owner_email": "sarah.chen@acmecloud.io",
                "call_type": "demo",
                "call_timestamp": datetime(2026, 9, 29, 14, 0),
                "call_status": "completed",
                "followup_sent": True,
                "followup_timestamp": datetime(2026, 9, 29, 17, 30),
                "hours_since_call": 25.0,
                "call_notes_summary": "Sent expansion proposal and ROI sheet within 3.5h",
                "deal_arr_estimate": 45_000.0,
            },
        ]
    )
    con.register("calls_df", calls_df)
    con.execute("CREATE TABLE crm_sales_calls AS SELECT * FROM calls_df")

    con.close()
    return db_file


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed demo DuckDB BI & P&L warehouse.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="Output DuckDB file path")
    args = parser.parse_args()
    out = build_demo_warehouse(args.db)
    print(f"✅ Seeded demo BI warehouse at: {out}")


if __name__ == "__main__":
    main()

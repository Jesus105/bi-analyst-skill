"""Proactive GTM Revenue Intelligence: Renewal Risk, Expansion Signals & Unfollowed Calls.

Every external/CRM action proposed by these detectors is strictly staged through
`ApprovalGate` in PENDING_APPROVAL state — never auto-sent or auto-written.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from bi_analyst.approval_gate import ActionProposal, ApprovalGate, RiskTier


@dataclass(frozen=True)
class RenewalRiskAlert:
    account_id: str
    account_name: str
    segment: str
    owner_email: str
    current_arr: float
    days_to_renewal: int
    health_score: int
    risk_signals: list[str]
    severity: str  # "CRITICAL" | "HIGH"
    draft_subject: str
    draft_body: str


@dataclass(frozen=True)
class ExpansionSignal:
    account_id: str
    account_name: str
    segment: str
    owner_email: str
    current_arr: float
    seat_utilization_pct: float
    usage_delta_qoq_pct: float
    signals: list[str]
    estimated_expansion_arr: float


@dataclass(frozen=True)
class UnfollowedCallAlert:
    call_id: str
    account_id: str
    account_name: str
    owner_email: str
    call_type: str
    hours_since_call: float
    deal_arr_estimate: float
    call_notes_summary: str
    draft_subject: str
    draft_body: str


def detect_renewal_risks(
    accounts_df: pd.DataFrame,
    renewal_horizon_days: int = 90,
    min_signals: int = 2,
) -> list[RenewalRiskAlert]:
    """Identify accounts renewing soon with compounding usage/health/support risk."""
    alerts: list[RenewalRiskAlert] = []
    if accounts_df.empty:
        return alerts

    df = accounts_df.copy()
    df["renewal_dt"] = pd.to_datetime(df["renewal_date"])
    df["as_of_dt"] = pd.to_datetime(df["as_of_date"])
    df["days_to_renewal"] = (df["renewal_dt"] - df["as_of_dt"]).dt.days

    candidates = df[(df["days_to_renewal"] >= 0) & (df["days_to_renewal"] <= renewal_horizon_days)]
    for row in candidates.itertuples(index=False):
        signals: list[str] = []
        if float(row.usage_delta_qoq_pct) <= -20.0:
            signals.append(f"Usage dropped {row.usage_delta_qoq_pct:.1f}% QoQ")
        if int(row.health_score) < 60 or int(row.health_score_delta_qoq) <= -15:
            signals.append(f"Health score {row.health_score}/100 ({row.health_score_delta_qoq:+d} pts QoQ)")
        if int(row.open_p1_tickets) >= 2:
            signals.append(f"{row.open_p1_tickets} open P1 support tickets")
        if int(row.days_since_sponsor_touch) >= 60:
            signals.append(f"No exec sponsor touch in {row.days_since_sponsor_touch} days")

        if len(signals) < min_signals:
            continue

        arr = float(row.current_arr)
        severity = "CRITICAL" if (arr >= 50_000 or len(signals) >= 3) else "HIGH"
        signals_bullets = "\n".join(f"- {s}" for s in signals)
        draft_subject = (
            f"[{severity} Renewal Risk] {row.account_name} "
            f"(${arr:,.0f} ARR | {int(row.days_to_renewal)}d to renewal)"
        )
        draft_body = (
            f"Hi {row.owner_email.split('@')[0].title()},\n\n"
            f"Automated renewal check flagged {row.account_name} (${arr:,.0f} ARR, "
            f"renewing in {int(row.days_to_renewal)} days) with {len(signals)} risk signals:\n"
            f"{signals_bullets}\n\n"
            "Suggested next step: Schedule an executive sponsor & technical review this week "
            "and confirm open P1 resolution timeline with Support.\n\n"
            "[DRAFT — Requires human approval before delivery or CRM risk flag update]"
        )

        alerts.append(
            RenewalRiskAlert(
                account_id=str(row.account_id),
                account_name=str(row.account_name),
                segment=str(row.segment),
                owner_email=str(row.owner_email),
                current_arr=arr,
                days_to_renewal=int(row.days_to_renewal),
                health_score=int(row.health_score),
                risk_signals=signals,
                severity=severity,
                draft_subject=draft_subject,
                draft_body=draft_body,
            )
        )

    return sorted(alerts, key=lambda a: a.current_arr, reverse=True)


def detect_expansion_signals(accounts_df: pd.DataFrame) -> list[ExpansionSignal]:
    """Identify healthy accounts nearing seat capacity or showing multi-product pull."""
    signals_out: list[ExpansionSignal] = []
    if accounts_df.empty:
        return signals_out

    for row in accounts_df.itertuples(index=False):
        if int(row.health_score) < 75:
            continue
        reasons: list[str] = []
        if float(row.seat_utilization_pct) >= 85.0:
            reasons.append(f"Seat utilization at {row.seat_utilization_pct:.0f}% of contract cap")
        if float(row.usage_delta_qoq_pct) >= 25.0:
            reasons.append(f"Usage grew +{row.usage_delta_qoq_pct:.1f}% QoQ")
        if bool(row.multi_product_interest):
            reasons.append("Active multi-product evaluation / pricing page intent")

        if len(reasons) < 2:
            continue

        arr = float(row.current_arr)
        est_expansion = round(arr * 0.25, -2)  # conservative 25% upsell benchmark
        signals_out.append(
            ExpansionSignal(
                account_id=str(row.account_id),
                account_name=str(row.account_name),
                segment=str(row.segment),
                owner_email=str(row.owner_email),
                current_arr=arr,
                seat_utilization_pct=float(row.seat_utilization_pct),
                usage_delta_qoq_pct=float(row.usage_delta_qoq_pct),
                signals=reasons,
                estimated_expansion_arr=est_expansion,
            )
        )

    return sorted(signals_out, key=lambda s: s.estimated_expansion_arr, reverse=True)


def detect_unfollowed_calls(
    calls_df: pd.DataFrame,
    sla_hours: float = 48.0,
) -> list[UnfollowedCallAlert]:
    """Find completed external sales/discovery calls with zero follow-up past SLA."""
    alerts: list[UnfollowedCallAlert] = []
    if calls_df.empty:
        return alerts

    missed = calls_df[
        (calls_df["call_status"] == "completed")
        & (~calls_df["followup_sent"].astype(bool))
        & (calls_df["hours_since_call"] >= sla_hours)
    ]

    for row in missed.itertuples(index=False):
        arr_est = float(row.deal_arr_estimate)
        draft_subject = f"Following up on our {row.call_type.replace('_', ' ')} call — {row.account_name}"
        draft_body = (
            f"Hi {row.account_name} team,\n\n"
            f"Thanks again for taking the time on our recent {row.call_type.replace('_', ' ')} "
            f"conversation. Based on our notes ({row.call_notes_summary}), I wanted to share "
            "next steps and confirm a quick follow-up slot this week.\n\n"
            f"Best,\n{row.owner_email}\n\n"
            "[DRAFT — Staged for rep review & approval before sending]"
        )
        alerts.append(
            UnfollowedCallAlert(
                call_id=str(row.call_id),
                account_id=str(row.account_id),
                account_name=str(row.account_name),
                owner_email=str(row.owner_email),
                call_type=str(row.call_type),
                hours_since_call=float(row.hours_since_call),
                deal_arr_estimate=arr_est,
                call_notes_summary=str(row.call_notes_summary),
                draft_subject=draft_subject,
                draft_body=draft_body,
            )
        )

    return sorted(alerts, key=lambda a: a.deal_arr_estimate, reverse=True)


def stage_gtm_actions_behind_gate(
    gate: ApprovalGate,
    renewal_alerts: list[RenewalRiskAlert],
    unfollowed_calls: list[UnfollowedCallAlert],
) -> list[ActionProposal]:
    """Stage all proposed CRM updates & rep/customer email drafts behind HITL ApprovalGate."""
    proposals: list[ActionProposal] = []

    for alert in renewal_alerts:
        payload: dict[str, Any] = {
            "account_id": alert.account_id,
            "crm_field_updates": {
                "renewal_risk_flag": alert.severity,
                "risk_signals": alert.risk_signals,
            },
            "internal_email_draft": {
                "to": alert.owner_email,
                "subject": alert.draft_subject,
                "body": alert.draft_body,
            },
        }
        proposals.append(
            gate.propose(
                action_type="crm_flag_and_renewal_alert",
                target_system="hubspot_crm+email_draft",
                risk_tier=RiskTier.TIER_2_CRM_OR_CUSTOMER,
                summary=(
                    f"Flag {alert.account_name} (${alert.current_arr:,.0f} ARR) as "
                    f"{alert.severity} renewal risk & notify {alert.owner_email}"
                ),
                affected_records=[alert.account_id],
                payload=payload,
            )
        )

    for call in unfollowed_calls:
        payload = {
            "call_id": call.call_id,
            "account_id": call.account_id,
            "owner_email": call.owner_email,
            "customer_followup_draft": {
                "subject": call.draft_subject,
                "body": call.draft_body,
            },
        }
        proposals.append(
            gate.propose(
                action_type="stage_unfollowed_call_draft",
                target_system="crm_email_draft",
                risk_tier=RiskTier.TIER_2_CRM_OR_CUSTOMER,
                summary=(
                    f"Stage follow-up draft for {call.account_name} "
                    f"({call.hours_since_call:.0f}h elapsed, est. ${call.deal_arr_estimate:,.0f} ARR)"
                ),
                affected_records=[call.call_id, call.account_id],
                payload=payload,
            )
        )

    return proposals

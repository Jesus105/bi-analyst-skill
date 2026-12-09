"""Fail-closed unit tests for the Human-in-the-Loop (HITL) Approval Gate."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from bi_analyst.approval_gate import (
    ApprovalDecision,
    ApprovalDeniedError,
    ApprovalGate,
    ApprovalStatus,
    RiskTier,
)


def test_fail_closed_blocks_unapproved_execution() -> None:
    gate = ApprovalGate()
    proposal = gate.propose(
        action_type="hubspot_update_deal",
        target_system="hubspot",
        risk_tier=RiskTier.TIER_2_CRM_OR_CUSTOMER,
        summary="Update renewal risk flag for ACC-101",
        affected_records=["ACC-101"],
        payload={"account_id": "ACC-101", "renewal_risk_flag": "CRITICAL"},
    )
    executed = False

    def side_effect(payload: dict) -> str:
        nonlocal executed
        executed = True
        return "updated"

    with pytest.raises(ApprovalDeniedError, match="PENDING_APPROVAL"):
        gate.execute(proposal.proposal_id, side_effect)
    assert executed is False


def test_fail_closed_blocks_bot_self_approval_and_hash_tampering() -> None:
    gate = ApprovalGate()
    proposal = gate.propose(
        action_type="send_customer_email",
        target_system="gmail",
        risk_tier=RiskTier.TIER_2_CRM_OR_CUSTOMER,
        summary="Send follow-up email",
        affected_records=["CALL-901"],
        payload={"to": "cto@prospect.com", "body": "Following up..."},
    )

    # Bot identity must be rejected
    with pytest.raises(ApprovalDeniedError, match="Invalid human approver"):
        gate.review(
            ApprovalDecision(
                proposal_id=proposal.proposal_id,
                approver="claude",
                approved=True,
                expected_payload_hash=proposal.payload_hash,
                reason="Auto approved",
            )
        )

    # Wrong payload hash must be rejected
    with pytest.raises(ApprovalDeniedError, match="Payload hash mismatch"):
        gate.review(
            ApprovalDecision(
                proposal_id=proposal.proposal_id,
                approver="cro@company.com",
                approved=True,
                expected_payload_hash="0" * 64,
                reason="Looks good",
            )
        )


def test_valid_human_approval_executes_once_and_writes_audit_log(tmp_path: Path) -> None:
    audit_file = tmp_path / "hitl_audit.jsonl"
    gate = ApprovalGate(audit_log_path=audit_file)
    t0 = datetime(2026, 9, 30, 12, 0, tzinfo=timezone.utc)

    proposal = gate.propose(
        action_type="hubspot_flag_risk",
        target_system="hubspot",
        risk_tier=RiskTier.TIER_2_CRM_OR_CUSTOMER,
        summary="Flag Meridian Freight as CRITICAL renewal risk",
        affected_records=["ACC-101"],
        payload={"account_id": "ACC-101", "risk": "CRITICAL"},
        now=t0,
    )

    gate.review(
        ApprovalDecision(
            proposal_id=proposal.proposal_id,
            approver="vp.sales@acmecloud.io",
            approved=True,
            expected_payload_hash=proposal.payload_hash,
            reason="Verified with CSM and Support lead",
        ),
        now=t0 + timedelta(minutes=5),
    )

    calls: list[dict] = []
    result = gate.execute(
        proposal.proposal_id,
        lambda p: calls.append(p) or "OK",
        now=t0 + timedelta(minutes=6),
    )
    assert result == "OK"
    assert len(calls) == 1
    assert proposal.status == ApprovalStatus.EXECUTED

    # Second execution attempt MUST be blocked (idempotency guard)
    with pytest.raises(ApprovalDeniedError, match="already executed"):
        gate.execute(proposal.proposal_id, lambda p: "DUPLICATE")

    # Audit log must capture PROPOSED -> APPROVED -> EXECUTED
    lines = audit_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 3


def test_expired_proposal_is_denied() -> None:
    gate = ApprovalGate(default_ttl_minutes=15)
    t0 = datetime(2026, 9, 30, 12, 0, tzinfo=timezone.utc)
    proposal = gate.propose(
        action_type="crm_merge",
        target_system="hubspot",
        risk_tier=RiskTier.TIER_3_DESTRUCTIVE,
        summary="Merge duplicate contacts",
        affected_records=["C-1", "C-2"],
        payload={"keep": "C-1", "merge": "C-2"},
        now=t0,
    )
    with pytest.raises(ApprovalDeniedError, match="expired"):
        gate.review(
            ApprovalDecision(
                proposal_id=proposal.proposal_id,
                approver="revops@acmecloud.io",
                approved=True,
                expected_payload_hash=proposal.payload_hash,
                reason="Checked duplicates",
            ),
            now=t0 + timedelta(minutes=20),
        )
    assert proposal.status == ApprovalStatus.EXPIRED

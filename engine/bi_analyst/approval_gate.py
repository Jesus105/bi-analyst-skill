"""Fail-closed Human-in-the-Loop (HITL) Approval Gate.

Ensures that NO mutating CRM action, warehouse write, or outbound customer/rep
message can execute without an explicit, tamper-proof human approval matching
the exact canonical payload SHA-256 hash.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable


class ApprovalDeniedError(PermissionError):
    """Raised whenever execution is attempted without valid human approval."""


class RiskTier(str, Enum):
    TIER_1_INTERNAL_DRAFT = "tier_1_internal_draft"
    TIER_2_CRM_OR_CUSTOMER = "tier_2_crm_or_customer"
    TIER_3_DESTRUCTIVE = "tier_3_destructive"


class ApprovalStatus(str, Enum):
    PENDING_APPROVAL = "PENDING_APPROVAL"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXECUTED = "EXECUTED"
    EXPIRED = "EXPIRED"


# Reserved non-human identities that are strictly forbidden from self-approving
FORBIDDEN_APPROVER_IDENTITIES = frozenset(
    {"", "agent", "ai", "bot", "system", "claude", "gemini", "auto", "automation"}
)


def compute_payload_hash(payload: dict[str, Any]) -> str:
    """Deterministic SHA-256 fingerprint over canonical JSON payload."""
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass
class ActionProposal:
    proposal_id: str
    action_type: str
    target_system: str
    risk_tier: RiskTier
    summary: str
    affected_records: list[str]
    payload: dict[str, Any]
    payload_hash: str
    created_at: str
    expires_at: str
    status: ApprovalStatus = ApprovalStatus.PENDING_APPROVAL
    approver: str | None = None
    decision_reason: str | None = None
    decided_at: str | None = None
    executed_at: str | None = None

    def render_human_preview(self) -> str:
        """Human-readable approval ticket for CLI, Slack, or PR review."""
        lines = [
            f"[HITL APPROVAL GATE — {self.status.value}]",
            f"  Proposal ID : {self.proposal_id}",
            f"  Action Type : {self.action_type}",
            f"  Target      : {self.target_system}",
            f"  Risk Tier   : {self.risk_tier.value}",
            f"  Records     : {', '.join(self.affected_records) or 'N/A'}",
            f"  Summary     : {self.summary}",
            f"  Payload SHA : {self.payload_hash[:16]}...",
            f"  Expires At  : {self.expires_at}",
        ]
        return "\n".join(lines)


@dataclass(frozen=True)
class ApprovalDecision:
    proposal_id: str
    approver: str
    approved: bool
    expected_payload_hash: str
    reason: str


class ApprovalGate:
    """Deterministic fail-closed gate for all side-effecting agent actions."""

    def __init__(
        self,
        audit_log_path: str | Path | None = None,
        default_ttl_minutes: int = 30,
    ) -> None:
        self._proposals: dict[str, ActionProposal] = {}
        self._audit_log_path = Path(audit_log_path) if audit_log_path else None
        self._default_ttl_minutes = default_ttl_minutes

    def propose(
        self,
        action_type: str,
        target_system: str,
        risk_tier: RiskTier,
        summary: str,
        affected_records: list[str],
        payload: dict[str, Any],
        ttl_minutes: int | None = None,
        now: datetime | None = None,
    ) -> ActionProposal:
        """Stage a side-effecting action in PENDING_APPROVAL state (never executes)."""
        ts = now or datetime.now(timezone.utc)
        ttl = ttl_minutes if ttl_minutes is not None else self._default_ttl_minutes
        proposal = ActionProposal(
            proposal_id=f"prop_{uuid.uuid4().hex[:10]}",
            action_type=action_type,
            target_system=target_system,
            risk_tier=risk_tier,
            summary=summary,
            affected_records=list(affected_records),
            payload=json.loads(json.dumps(payload, default=str)),  # immutable snapshot copy
            payload_hash=compute_payload_hash(payload),
            created_at=ts.isoformat(),
            expires_at=(ts + timedelta(minutes=ttl)).isoformat(),
            status=ApprovalStatus.PENDING_APPROVAL,
        )
        self._proposals[proposal.proposal_id] = proposal
        self._write_audit_event("PROPOSED", proposal)
        return proposal

    def review(
        self,
        decision: ApprovalDecision,
        now: datetime | None = None,
    ) -> ActionProposal:
        """Record an explicit human approve/reject decision with fail-closed validation."""
        ts = now or datetime.now(timezone.utc)
        proposal = self._proposals.get(decision.proposal_id)
        if proposal is None:
            raise ApprovalDeniedError(f"Unknown proposal_id: {decision.proposal_id}")

        if proposal.status != ApprovalStatus.PENDING_APPROVAL:
            raise ApprovalDeniedError(
                f"Proposal {proposal.proposal_id} is not pending (current: {proposal.status.value})."
            )

        # Reject missing or non-human approver identities
        approver_clean = (decision.approver or "").strip()
        if approver_clean.lower() in FORBIDDEN_APPROVER_IDENTITIES or "@" not in approver_clean:
            raise ApprovalDeniedError(
                f"Invalid human approver '{decision.approver}'. "
                "Must be a verified human email (automated/bot self-approval is forbidden)."
            )

        if not (decision.reason or "").strip():
            raise ApprovalDeniedError("Human approval/rejection must include a non-empty reason.")

        # Check TTL expiry
        if ts > datetime.fromisoformat(proposal.expires_at):
            proposal.status = ApprovalStatus.EXPIRED
            self._write_audit_event("EXPIRED", proposal)
            raise ApprovalDeniedError(f"Proposal {proposal.proposal_id} expired at {proposal.expires_at}.")

        # Verify exact payload digest match (blocks tampered payloads)
        if decision.expected_payload_hash != proposal.payload_hash:
            raise ApprovalDeniedError(
                "Payload hash mismatch: payload changed after preview or wrong hash supplied."
            )

        proposal.approver = approver_clean
        proposal.decision_reason = decision.reason.strip()
        proposal.decided_at = ts.isoformat()
        proposal.status = ApprovalStatus.APPROVED if decision.approved else ApprovalStatus.REJECTED
        self._write_audit_event(proposal.status.value, proposal)
        return proposal

    def execute(
        self,
        proposal_id: str,
        executor: Callable[[dict[str, Any]], Any],
        now: datetime | None = None,
    ) -> Any:
        """Execute an approved proposal at most once; fail-closed on ANY violation."""
        ts = now or datetime.now(timezone.utc)
        proposal = self._proposals.get(proposal_id)
        if proposal is None:
            raise ApprovalDeniedError(f"Unknown proposal_id: {proposal_id}")

        if proposal.status == ApprovalStatus.EXECUTED:
            raise ApprovalDeniedError(f"Proposal {proposal_id} was already executed (idempotency guard).")

        if proposal.status != ApprovalStatus.APPROVED:
            raise ApprovalDeniedError(
                f"Fail-closed block: proposal {proposal_id} has status '{proposal.status.value}', "
                "not 'APPROVED'."
            )

        if ts > datetime.fromisoformat(proposal.expires_at):
            proposal.status = ApprovalStatus.EXPIRED
            self._write_audit_event("EXPIRED_BEFORE_EXEC", proposal)
            raise ApprovalDeniedError(
                f"Proposal {proposal_id} expired before execution ({proposal.expires_at})."
            )

        # Re-hash live payload right before execution to guarantee zero mutation
        current_hash = compute_payload_hash(proposal.payload)
        if current_hash != proposal.payload_hash:
            raise ApprovalDeniedError(f"Integrity failure: payload mutated after approval for {proposal_id}.")

        result = executor(proposal.payload)
        proposal.status = ApprovalStatus.EXECUTED
        proposal.executed_at = ts.isoformat()
        self._write_audit_event("EXECUTED", proposal, extra={"result_preview": str(result)[:200]})
        return result

    def list_proposals(self, status: ApprovalStatus | None = None) -> list[ActionProposal]:
        proposals = list(self._proposals.values())
        if status is not None:
            return [p for p in proposals if p.status == status]
        return proposals

    def _write_audit_event(
        self,
        event: str,
        proposal: ActionProposal,
        extra: dict[str, Any] | None = None,
    ) -> None:
        if self._audit_log_path is None:
            return
        self._audit_log_path.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "event": event,
            "logged_at": datetime.now(timezone.utc).isoformat(),
            "proposal": asdict(proposal),
        }
        if extra:
            record.update(extra)
        with self._audit_log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, default=str) + "\n")

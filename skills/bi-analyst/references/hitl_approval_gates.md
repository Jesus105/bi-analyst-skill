# Human-in-the-Loop (HITL) Fail-Closed Approval Gates

> **Core Safety Principle:** Read-only analytics run autonomously. **Every action that mutates customer/CRM data, updates production warehouse tables, or communicates externally to customers or reps MUST pass through a deterministic, fail-closed Human Approval Gate.**

---

## 1. Boundary Classification (Autonomous vs Approval-Gated)

| Action Class | Examples | Policy |
|---|---|---|
| **Tier 0 — Read-Only Analysis** | `SELECT` queries, DuckDB/warehouse aggregations, ratio bridges, P&L waterfalls, local report drafts, health checks | **Autonomous** (always read-only, partition-filtered) |
| **Tier 1 — Internal Drafts & Alerts** | Staging a Slack executive briefing, drafting a renewal-risk summary email, generating a Google Sheet preview | **HITL Required** before sending/publishing |
| **Tier 2 — CRM & Customer Data Writes** | Updating HubSpot deal stages, merging duplicate contacts/companies, flagging CRM renewal risk, creating expansion opps, sending follow-up emails to prospects/customers | **Strict Fail-Closed HITL Required** (human must approve exact diff + payload digest) |
| **Tier 3 — Destructive / Financial Writes** | Deleting CRM records, overwriting GL/Plan tables, modifying billing/pricing rules | **Strict Fail-Closed HITL + Dual Review** (never auto-executed by agent) |

---

## 2. Fail-Closed Contract (`engine/bi_analyst/approval_gate.py`)

"Fail-closed" means: **if anything is missing, ambiguous, expired, modified, or unverified, execution is DENIED by default.**

Every gated action follows a 4-stage lifecycle:

1. **Stage Proposal (`gate.propose(...)`):**
   - Captures `action_type`, `target_system` (e.g., `hubspot`, `slack`, `email`, `bigquery`), `summary`, `affected_records`, `preview_diff`, and exact `payload`.
   - Computes a deterministic **SHA-256 `payload_hash`** over the canonical JSON payload.
   - Assigns a TTL expiration (default 30 minutes) and status `PENDING_APPROVAL`.
2. **Present Clear Human Preview:**
   Show the human reviewer a concise, scannable preview:
   - What will change (before → after diff) or exact message text
   - Exact recipient(s) or CRM record ID(s)
   - Risk tier and rollback plan
   - Proposal ID + short payload fingerprint
3. **Explicit Human Sign-Off (`gate.approve(...)` or `gate.reject(...)`):**
   - Reviewer supplies their identity (`approver`), `decision`, `reason`, and matching `payload_hash`.
   - Any mismatch in hash (payload tampered after preview), expired TTL, self-approval by an automated bot token, or missing approver **immediately rejects execution** (`ApprovalDeniedError`).
4. **Single-Use Execution & Immutable Audit Log (`gate.execute(...)`):**
   - An approved proposal can execute **at most once** (idempotency guard prevents accidental double-sends or duplicate CRM writes).
   - Writes an append-only JSONL audit receipt recording `proposal_id`, `payload_hash`, `approver`, `approved_at`, `executed_at`, and `result`.

---

## 3. Practical GTM Examples

### Example A — Renewal-Risk Account Alert & Follow-Up Draft
```
[HITL GATE — PENDING_APPROVAL]
Proposal ID : prop_9f2a1c8e
Target      : email_draft + hubspot_deal_note
Risk Tier   : Tier 2 (Customer-facing / CRM write)
Record      : Acme Logistics Inc. (ARR: $96,000 | Renewal in 38 days)
Trigger     : Active seats -31% QoQ, Health Score 44 (-22 pts), 3 open P1 tickets
Proposed CRM Update:
  - renewal_risk_flag: "LOW" → "HIGH"
  - next_action: "Executive sponsor check-in scheduled"
Proposed Email Draft (to AE sarah@company.com — NOT sent to customer directly):
  Subject: [Action Needed] Renewal Risk — Acme Logistics ($96K ARR, 38d to renewal)
  Body: ...
Payload SHA-256: 7b4e...9c12
Status: BLOCKED until explicit human approval.
```

### Example B — HubSpot Duplicate Merge / CRM Cleanup
- Agent detects 14 duplicate contact/company records or 8 completed discovery calls with no logged follow-up after 48h.
- Agent produces a clean review table showing `record_id`, `proposed_change`, and `confidence_score`.
- Human selects which exact Proposal IDs to approve (`approve` / `reject` per item) before any API write runs.

---

## 4. Non-Negotiable Rules for Coding Agents

1. **Default to Dry-Run:** Every script with external side effects must default to `--dry-run` / staged draft mode.
2. **Never Bypass the Gate:** Never fabricate an approval token, never substitute `"agent"` as `approver`, and never skip staging because a prompt sounded urgent.
3. **Never Hide Failures:** If an external delivery or webhook fails after approval, raise loud alerts and log the failure state — never swallow exceptions silently.

# Team Adoption Playbook (CRO, Sales, Marketing & FP&A Rollout)

> **Building an AI skill is 70% of the job; getting Sales, Marketing, and Finance leaders to actually trust and use it every Monday is the other 30% that determines real ROI.**

---

## 1. Rollout Rhythm (First 30 Days)

| Week | Objective | Concrete Activities |
|---|---|---|
| **Week 1 — Shadow & Reconcile** | Prove 100% mathematical parity with existing CFO/RevOps spreadsheets | Run the skill in parallel with last month's Board deck & weekly sales report. Fix every semantic discrepancy in `schema_catalog_template.md` and `common_pitfalls.md` until totals match to the cent (`✅`). |
| **Week 2 — Champion Pilot (2–3 Leaders)** | Partner directly with 1 Sales leader, 1 Marketing leader, and 1 FP&A partner | Run 20-minute 1:1 onboarding sessions. Bookmark their top 5 recurring questions in the prompt cookbook below. |
| **Week 3 — Self-Serve Launch & Office Hours** | Open self-serve access to RevOps, AEs/CSMs, and Demand Gen | Host two 30-minute weekly **AI Analytics Office Hours** where colleagues bring real live questions and watch the skill solve them in 90 seconds. |
| **Week 4 — Proactive Alerts + HITL Workflow** | Ship weekly scheduled health checks + Renewal-Risk / Unfollowed-Call drafts | Enable Monday-morning draft staging behind `ApprovalGate` so reps/managers approve outreach in 2 clicks with zero unreviewed customer messages. |

---

## 2. Executive Prompt Cookbook (Copy-Paste Prompts for Non-Technical Leaders)

Share this cheat sheet in Slite / Notion / Slack so leaders never face a "blank prompt" problem:

### For the CRO / VP of Sales
1. *"Give me Q3 Net Revenue vs Annual Plan and Rolling Forecast by segment. Auto deep-dive the biggest dragger."*
2. *"Break down our blended ACV and Win Rate movement YoY into Rate vs Mix so I know if reps are discounting or if deal mix shifted."*
3. *"Show me all accounts renewing in the next 90 days with declining usage or open P1 tickets, and stage draft check-in notes for each AE to approve."*
4. *"Find every completed discovery or demo call from the last 7 days with no logged follow-up after 48 hours and draft follow-up emails for rep sign-off."*

### For the VP of Marketing
1. *"Why did MQL-to-SQL conversion move this quarter? Split channel conversion rate vs channel mix."*
2. *"Compare Q3 vs Q2 YoY pipeline acceleration across paid, organic, and partner channels."*
3. *"Show paid acquisition cost as % of Net Revenue across segments alongside gross margin so we can see true unit-economics efficiency."*

### For the CFO / FP&A Lead
1. *"Run a full 2-layer P&L bridge on Q3 Gross Margin %, %VC, and EBITDA YoY. Flag any GL reclassifications and drill into the top 2 dragging cost lines."*
2. *"Reconcile September ARR waterfall (Beginning → New + Expansion − Contraction − Churn → Ending) with GRR, NRR, and Quick Ratio."*
3. *"Export this week's Revenue & P&L briefing as conditional-colored HTML ready to paste into Google Docs."*

---

## 3. The "Fix the Skill, Not Just the Instance" Feedback Loop

Whenever a colleague gets an unexpected number, missing filter, or confusing column name:

1. **Never patch it only in chat.**
2. Diagnose the root cause (schema change? missing filter? accounting reclassification? new business unit?).
3. Open a small Git PR updating:
   - `skills/bi-analyst/references/schema_catalog_template.md` (if schema changed)
   - `skills/bi-analyst/references/common_pitfalls.md` (document the trap permanently)
   - `tests/` (add a deterministic regression test so CI catches it forever)
   - `CHANGELOG.md` (record what was fixed and why)
4. Share a 2-line update in the team's `#gtm-ai-updates` channel so trust compounds every single week.

---

## 4. Adoption Metrics to Track

- **Self-Serve Deflection Rate:** % of recurring leadership questions answered via the skill without filing a RevOps/BI ticket.
- **Time-to-Insight:** Minutes from executive question to reconciled answer (target: `< 3 minutes` vs `2–5 business days`).
- **Silent-Failure Catch Rate:** Number of stale ETL / fan-out / reclassification anomalies caught by `health_check.py` *before* Monday leadership review.
- **HITL Approval Precision:** % of staged CRM/outreach proposals approved by humans without manual rewrite (tracks draft quality over time).

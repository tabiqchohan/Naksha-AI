# M17 Incident Ownership Matrix

- Status: role-based ownership documented; actual named assignment is `OWNER ACTION REQUIRED`.
- No employee names, personal email addresses or on-call availability were invented.
- No production recovery action was performed in M17.

## 1. Severity Levels

| Severity | Definition | Initial response | Update cadence | Escalation |
|---|---|---|---|---|
| SEV1 - Critical | Broad outage, data-integrity risk, payment/credit loss, suspected account compromise, or backup unavailable with no recovery evidence | Acknowledge within 15 minutes; assign Incident Commander | Every 30 minutes until contained | Immediate escalation to Operations Owner and relevant functional owner |
| SEV2 - High | Major feature degraded, generation/payment failure spike, or multiple users affected | Acknowledge within 30 minutes | Every 60 minutes | Escalate to functional owner after 60 minutes without mitigation |
| SEV3 - Medium | Limited feature issue, single-user impact, warning-level alert, or backlog risk | Acknowledge within 1 business day | Daily until closed | Escalate if scope expands or backlog persists |
| SEV4 - Low | Cosmetic, documentation, low-impact regression, or informational anomaly | Triage within 2 business days | As needed | Escalate if repeated or user-impacting |

These are proposed operational targets, not independently verified SLAs. The owner must approve final targets.

## 2. Roles

| Role | Accountability | Current assignment |
|---|---|---|
| Incident Commander | Declares severity, coordinates response, owns timeline and closure | OWNER ACTION REQUIRED |
| Platform On-Call | API availability, latency, 5xx, database connectivity, general backend health | OWNER ACTION REQUIRED |
| Generation/Quality On-Call | AI provider, generation success, geometry/CBM validation quality | OWNER ACTION REQUIRED |
| Payments On-Call | Payment webhooks, provider signature/transaction issues | OWNER ACTION REQUIRED |
| Credits/Finance Owner | Credit ledger, balances, refunds, reconciliation, financial impact | OWNER ACTION REQUIRED |
| Security On-Call | Auth/authorization anomalies, suspected compromise, abuse | OWNER ACTION REQUIRED |
| Data/Platform Owner | Database, backup, restore, data integrity, retention | OWNER ACTION REQUIRED |
| Support Lead | Customer intake, triage, communication, backlog, escalation | OWNER ACTION REQUIRED |
| Operations Owner | Final business escalation, approvals, staffing and rota | OWNER ACTION REQUIRED |

## 3. Incident Ownership Matrix

| Incident type | Primary owner | Supporting roles | Initial severity | Required evidence | Closure criteria |
|---|---|---|---|---|---|
| Availability/API outage | Platform On-Call | Incident Commander, Data/Platform Owner | SEV1 if broad; SEV2 if partial | Health responses, request IDs, error rate, deploy timeline, dependency status | Service stable, alerts clear, user impact ended, follow-up actions assigned |
| Generation outage or severe quality regression | Generation/Quality On-Call | Platform On-Call, Support Lead | SEV1 if broad; SEV2 if localized | Attempt/success/failure counts, provider errors, validation categories, affected request IDs, release identifier | Failure rate back within threshold, quality sampled, credits reconciled |
| Geometry/CBM validation failures | Generation/Quality On-Call | Platform On-Call, Support Lead | SEV2 if multiple users; SEV3 if isolated | Validation category counts, sanitized geometry examples, release/version, affected plan IDs | Root cause identified, fix tested, regression coverage added |
| Payment webhook or payment inconsistency | Payments On-Call | Credits/Finance Owner, Incident Commander | SEV1 if funds/entitlement at risk | Provider event ID, transaction reference, amount/currency, signature result, idempotency result, ledger state | Ledger reconciled, provider confirmed, duplicate protection verified, customer communication completed |
| Credit reservation/commit/release inconsistency | Credits/Finance Owner | Platform On-Call | SEV1 if balances/refunds wrong | Usage record, ledger entries, reservation state, balance before/after, operation/request ID | Reserved credits resolved, balances reconciled, compensating entry approved and recorded |
| Database connectivity or integrity | Data/Platform Owner | Platform On-Call, Incident Commander | SEV1 if data risk/outage | DB probe results, pool state, provider status, error logs, integrity checks | Connectivity restored, integrity checks pass, backup status confirmed |
| Authentication/security incident | Security On-Call | Platform On-Call, Incident Commander, Operations Owner | SEV1 if compromise suspected | Auth failure patterns, sanitized request metadata, token/session evidence, affected accounts, timeline | Access contained, credentials/sessions handled per owner approval, monitoring confirms normal behavior |
| Backup/recovery incident | Data/Platform Owner | Operations Owner | SEV1 if no recoverable backup evidence | Backup job status, retention/PITR evidence, restore test result, RPO/RTO assessment | Verified backup/restore evidence exists or risk formally accepted by owner |
| Customer support escalation | Support Lead | Relevant functional owner, Incident Commander | SEV2/SEV3 based on impact | Ticket ID, account ID (not in metrics), project/export reference, reproduction steps, timestamps | Customer issue resolved or workaround accepted, backlog updated |
| Regression after release | Incident Commander | Platform, Generation, Payments, Support | SEV1/SEV2 based on impact | Release SHA, failing tests, production symptom, rollback assessment, affected paths | Fix deployed/deployed rollback approved, regression tests pass, incident reviewed |

## 4. Required Incident Evidence

- Incident ID, severity, start/end timestamps in UTC.
- Detection source and first alert/request ID.
- Affected capability and user-impact statement.
- Sanitized logs/metrics; never secrets, tokens, prompts, project content or customer addresses.
- Current and previous release identifiers where relevant.
- Actions taken, approvals, and decision owners.
- Customer communication record if applicable.
- Recovery verification and residual risk.
- Follow-up actions with owner and due date.

## 5. Escalation Rules

1. Any SEV1 requires an Incident Commander and notification to Operations Owner.
2. Any suspected data loss, unauthorized access or payment/credit loss requires immediate escalation to the relevant functional owner; do not attempt unilateral remediation.
3. Any alert with no assigned owner remains open and must be escalated to Operations Owner.
4. Any production rollback, data correction, compensating credit entry or provider reconfiguration requires explicit owner approval.
5. No production restore is permitted without the backup/recovery approval process and an isolated verification plan.

## 6. Rota Requirements

- Define primary and secondary coverage for Platform, Generation/Quality, Payments, Security, Data and Support.
- Publish coverage hours and handoff process.
- Record an escalation contact path that does not expose personal data in monitoring.
- Review rota monthly and after any SEV1/SEV2 incident.
- Keep actual names/contact details outside this repository unless the owner approves a private operational location.

## 7. Open Ownership Gaps

| Gap | Status | Required action |
|---|---|---|
| Named Incident Commander | OWNER ACTION REQUIRED | Assign primary and backup |
| Named Platform/Generation/Payments/Security/Data/SLA owners | OWNER ACTION REQUIRED | Assign roles and coverage |
| Verified support channel and Support Lead | OWNER ACTION REQUIRED | Configure channel and triage owner |
| Approved severity targets and SLA | OWNER ACTION REQUIRED | Review and approve proposed targets |
| Paging/alert routing | OWNER ACTION REQUIRED | Configure provider and recipients |
| Production backup owner and restore approval path | OWNER ACTION REQUIRED | Assign and document |

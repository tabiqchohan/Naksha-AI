# M17 Support Operations

- Status: **NOT VERIFIED** - no owner-configured support channel, ticketing system, SLA or named Support Lead is verified.
- M15 support conditions remain visible and unresolved.
- No customer was contacted and no external notification was sent in M17.
- The platform must not be described as having operational customer support until the owner configures and independently verifies a channel.

## 1. Preserved M15 Conditions

From `M15_LEGAL_OPERATIONS_EVIDENCE/support_ops.md` and `final_status.json`:
- `SUPPORT_INFO` contact fields are empty in `frontend/src/lib/legalContent.js`.
- The Flutter legal/support screen states the owner dependency.
- Bug report/feedback `mailto` links are only generated when a support email is configured.
- Account/data deletion has no verified self-service endpoint; it requires an owner process with identity verification.
- Payment refunds/chargebacks are provider-dependent and NOT VERIFIED.
- Independent legal review is pending; policies are drafts.

## 2. Required Support Channel Configuration

| Item | Required owner input | Current status |
|---|---|---|
| Support email/helpdesk URL | Verified destination and ownership | NOT VERIFIED |
| Ticketing system | Tool, access, retention, export | NOT VERIFIED |
| Support Lead | Named role assignment | OWNER ACTION REQUIRED |
| Response/update targets | Approved SLA by severity | OWNER ACTION REQUIRED |
| Escalation path | Functional owners and after-hours path | OWNER ACTION REQUIRED |
| Privacy/consent notice | Approved support data handling | OWNER ACTION REQUIRED |
| Customer status messaging | Approved templates | NOT VERIFIED |

## 3. Intake Standard

Every report should collect:
- Summary and steps to reproduce.
- Expected vs actual behavior.
- Device/browser/app version.
- Project or export reference (not full project content in public tools).
- Timestamp and timezone.
- Screenshots only if they do not expose secrets or third-party data.
- Account contact through the approved secure channel.

Do **not** request:
- Passwords, one-time codes, API keys, tokens or full payment credentials.
- Unnecessary identity documents or addresses.
- Full project content or prompts in public tickets.

## 4. Triage and Priority

| Priority | Customer impact | Initial handling | Escalation |
|---|---|---|---|
| P0 / SEV1 | Cannot use product, suspected data loss/compromise, payment/credit loss, broad outage | Immediate acknowledgement; Incident Commander; security/payment/data owners as applicable | Operations Owner immediately |
| P1 / SEV2 | Major capability degraded, multiple users, repeated generation/export failure | Acknowledge within 30 minutes target; route to functional owner | Functional owner after 60 minutes without mitigation |
| P2 / SEV3 | Single-user functional issue or workaround available | Triage within 1 business day | Escalate if scope expands |
| P3 / SEV4 | Cosmetic, documentation, low-impact feedback | Triage within 2 business days | Product backlog review |

Targets are proposed, not verified SLAs. Owner must approve final targets and coverage hours.

## 5. Workflow

1. **Receive** through the approved channel and create a ticket reference.
2. **Classify** as bug, usage/help, billing/credit, data deletion, security or feedback.
3. **Check for incident correlation** using sanitized metrics, time window and affected capability.
4. **Triage** severity using the matrix; escalate P0/P1 immediately.
5. **Investigate** with the relevant runbook and functional owner.
6. **Communicate** status, workaround and next update time without unverified claims.
7. **Resolve** and confirm with the customer where possible.
8. **Close** with root cause/category, resolution, and follow-up action if needed.
9. **Review** recurring issues weekly and add regression coverage or documentation.

## 6. Special Handling

### Billing/credit discrepancy
- Collect account contact through secure channel, operation time, transaction/project reference and ledger evidence.
- Backend ledger/balance is authoritative.
- Do not manually credit without Credits/Finance approval.
- Closed testing: paid purchases/subscriptions remain disabled unless `SUBSCRIPTIONS_ENABLED` is explicitly enabled and verified.

### Account/data deletion
- Verify identity through an approved process.
- Do not promise deletion until the backend/retention process is confirmed.
- Record request, approval, completion and any legally required retention.

### Security report
- Route immediately to Security On-Call.
- Preserve evidence; do not request or store credentials.
- Coordinate all disclosure with Security/Operations Owner.

### Export/project issue
- Request project/export reference; avoid collecting whole project files.
- Reproduce in an isolated environment with authorization.
- Do not claim data recovery until verified.

## 7. Support Metrics

| Metric | Definition | Current availability |
|---|---|---|
| `support_unresolved_issues` | Open unresolved support issues | Gauge implemented; NOT populated / NOT VERIFIED |
| Incoming issues | New tickets per period | No verified channel |
| Backlog age | Age of unresolved tickets | NOT VERIFIED |
| First response time | Time to first human response | NOT VERIFIED |
| Resolution time | Time to closure | NOT VERIFIED |
| Category mix | Bug/help/billing/security/feedback | NOT VERIFIED |
| Escalation count | Tickets escalated to incident process | NOT VERIFIED |
| Reopen rate | Reopened/resurfaced issues | NOT VERIFIED |

No support volume or SLA values were fabricated.

## 8. Evidence and Privacy

- Store tickets in the approved system with least-privilege access.
- Redact secrets, tokens, payment data and unnecessary personal information.
- Define retention and deletion rules with owner/legal approval.
- Export only aggregate metrics for weekly review; do not place customer content in monitoring labels.
- Keep security incidents in a restricted evidence location.

## 9. Owner Actions

1. Select and configure support email/helpdesk/ticketing.
2. Publish the channel in web and mobile legal/support surfaces.
3. Assign Support Lead and backup coverage.
4. Approve response/resolution targets and escalation path.
5. Approve privacy/retention rules for support data.
6. Populate `support_unresolved_issues` from the support tool.
7. Verify the channel end-to-end with a test request and record evidence.
8. Keep the status **NOT VERIFIED** until independent verification is complete.

# M15 Support & Operations (Draft)

## Support channel
- Status: **NOT VERIFIED**. `SUPPORT_INFO` has empty contact fields in `frontend/src/lib/legalContent.js` and Flutter screen states owner dependency.
- Required owner input: verified support email/helpdesk/ticketing URL, escalation owner, SLA/response targets, bug triage workflow.

## Bug reporting / feedback
- Web Policy Center includes Bug Report and Feedback sections; mailto links are only generated when support email is configured.
- Mobile Legal/Support screen includes bug/feedback/billing/deletion guidance with NOT VERIFIED channel status.
- Required report fields: summary, steps, expected/actual, device/browser/app version, project ID, screenshots, timestamp; no secrets/sensitive unnecessary data.

## Data deletion / account requests
- Project deletion: available for authenticated owner in current implementation.
- Account/data deletion: **no verified self-service endpoint**; requires support process with identity verification. NOT VERIFIED operational.

## Billing/credit discrepancy handling
- Collect: account email, operation time, project/transaction ID, credit balance/ledger evidence.
- Authoritative source: backend ledger/balance; UI refresh required.
- Closed testing: purchases/subscriptions disabled by policy unless `SUBSCRIPTIONS_ENABLED` verified enabled.

## Chargebacks/refunds
- Generation failure credit release/refund: implemented in backend credit logic (verified by code/tests context).
- Payment refunds/chargebacks: provider-dependent, **NOT VERIFIED** operational; no chargeback model/webhook reconciliation evidence.

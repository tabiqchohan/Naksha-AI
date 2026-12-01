# M15 Reconciliation Playbook (Draft, Evidence-Bound)

Last updated: 2026-11-30
Status: **NOT VERIFIED as operational reconciliation** - formulas/sources mapped from repository code/models only. No production ledger exports, provider statements, or owner accounting workflow were verified.

## Source-of-truth hierarchy
1. **Backend DB/models/ledger** (authoritative for in-app credits/subscriptions/transactions where present): `CreditLedger`, `CreditTransaction`, `GenerationUsage`, `Subscription`, `Invoice`, `User`.
2. **Payment provider dashboards/statements** (Stripe/JazzCash/Easypaisa) for settled cash, fees, refunds, disputes/chargebacks - **NOT VERIFIED** (no live/provider evidence).
3. **AI/provider cost dashboards/invoices** for model/token/inference cost - **NOT VERIFIED** (no provider billing evidence; app does not persist provider cost fields).
4. **Accounting/tax records** - owner responsibility, **NOT VERIFIED**.

## Formulas / procedures

| Metric | Formula / method | Primary sources | Limitations / NOT VERIFIED |
|---|---|---|---|
| Revenue (gross, recorded in-app) | Sum `CreditTransaction.amount` where `status IN ('SUCCESS','COMPLETED')` and `transaction_type IN ('PURCHASE','SUBSCRIPTION','SUBSCRIPTION_PURCHASE')`, grouped by currency/provider/date. | `credit_transactions` | May include initiated/unsettled records depending on provider flow; provider fees/taxes/refunds/chargebacks not reconciled. Live provider settlement NOT VERIFIED. |
| Revenue (net) | Gross recorded - provider fees - refunds - chargebacks/disputes +/- adjustments. | Provider statements + CreditTransaction/Invoice + refund/chargeback records | Provider fees, chargebacks, adjustments NOT VERIFIED; no chargeback model/table. |
| AI cost | Sum(provider tokens/requests * provider unit cost) per operation/day/model. | Provider billing/API usage dashboards; app logs only partially | **NOT VERIFIED**. `generation_usages` has no token/cost fields; cannot compute actual AI spend from DB alone. |
| Generation cost (credits) | Sum `GenerationUsage.credits_consumed` by operation_type/date/user. Also cross-check `CreditLedger` entries with reason containing generation operation. | `generation_usages`, `credit_ledger`, `credit_service.OPERATION_COSTS` | Covers credit cost, not cash/AI/provider cost. Historical rows before instrumentation may be incomplete. |
| Credit consumption | `SUM(credit_ledger.delta WHERE delta < 0)` for consumption events; or opening + grants/purchases/refunds - closing. | `credit_ledger`, `users.credits_balance` | Ledger is authoritative when present; legacy balance drift possible before full backfill - investigate mismatches. |
| Credit refunds/releases | `SUM(credit_ledger.delta WHERE delta > 0 AND reason indicates refund/release/compensation)`; include failed generation compensation. | `credit_ledger`, `credit_transactions` | Reason taxonomy should be standardized; manual review needed for ambiguous reasons. |
| Subscription purchases | Count/sum successful subscription transactions/invoices/subscription records by period/plan/provider. | `subscriptions`, `invoices`, `credit_transactions` | Closed testing disables purchases (`SUBSCRIPTIONS_ENABLED=false` by policy). Live subscription settlement/provider reconciliation NOT VERIFIED. |
| Refunds | Successful refund transactions + credit releases linked to failed operations/provider refunds. | `credit_transactions` type/status refund-related, `credit_ledger`, provider refund reports | Provider refund execution/chargeback reversal NOT VERIFIED. |
| Chargebacks/disputes | Count/sum from provider dispute reports; match to user/transaction/invoice. | Provider dashboards/statements | **NOT VERIFIED / NOT IMPLEMENTED**: no chargeback model/webhook reconciliation evidence in repo. Owner must track manually until implemented. |
| Churn | Users/subscriptions active in period N not active in N+1, or canceled/expired without renewal. | `subscriptions.status`, `current_period_end`, login/activity logs | No verified analytics pipeline; cancellations/renewals/provider events NOT VERIFIED. Define churn precisely before reporting. |

## Reconciliation cadence (owner-dependent, NOT VERIFIED)
- Daily: failed generations with unreleased reservations, negative-balance anomalies, duplicate idempotency keys.
- Weekly: credit ledger vs balance drift, purchase/subscription records vs provider dashboard.
- Monthly: gross/net revenue, AI spend, refunds/chargebacks, churn, tax/accounting export.

## Current implementation anchors
- Credit costs: `backend/app/services/credit_service.py` (`OPERATION_COSTS`, reserve/commit/release).
- Closed testing: `backend/app/services/subscription_service.py`, `backend/app/routers/payments.py`.
- Models: `backend/app/models/credit_transaction.py`, `credit_ledger.py`, `generation_usage.py`, `subscription.py`, `invoice.py`, `user.py`.
- Admin ledger/audit endpoints exist but operational use/process is owner-dependent.

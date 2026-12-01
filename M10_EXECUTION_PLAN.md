# M10 Execution Plan

**Scope:** `prompts13.md` + owner-approved `prompts14.md` (M10 only)  
**Base:** M9 PASS WITH CONDITIONS, Git HEAD `2240d20688c93b7d0c1143f9e091e6c0aeb0320e`  
**Owner decision status:** APPROVED 2026-11-28 — see `M10_OWNER_DECISION_REQUEST.md`

## Initial source inventory

### Existing working functionality

- FastAPI monetization stack with PKR/USD credit packs and paid plan pricing.
- `CreditService` with reservation, commit, release, purchase grant, monthly allocation and admin adjustment primitives.
- `CreditLedger`, `CreditUsage`, `Transaction`, `Subscription` and `Invoice` models.
- Stripe purchase checkout, subscription checkout and webhook handler.
- JazzCash and Easypaisa purchase/local-subscription checkout and webhook handlers.
- `/payments/pricing`, `/payments/history`, `/payments/subscription/status` and transaction status endpoints.
- M9 credit history and admin credit adjustment/audit trails.
- Frontend pricing/wallet surfaces and Flutter wallet screens exist and must be preserved.
- Baseline paid plan values in `backend/app/main.py:121-137` match the approved roadmap:
  - Starter PKR 1499 / USD 7 / 80 credits.
  - Pro PKR 4499 / USD 19 / 300 credits.
  - Architect PKR 11999 / USD 49 / 1000 credits.
  - Studio PKR 29999 / USD 129 / 3000 credits.

### Existing incomplete functionality

- `/payments/pricing` exposes only paid subscription plans; Free is present in the backend plan catalog but not in this endpoint.
- `CreditService.reserve_credits` is not used by any router.
- `CreditUsage` is not created by generation or variants endpoints.
- Generation/variant paths have no stable request idempotency key.
- No automated flag-OFF no-unlimited-generation test exists; tests force the flag ON.
- Live provider credentials and deployed flag state are NOT VERIFIED from repository evidence.

### Confirmed defects

- `backend/app/auth/dependencies.py:43-53` bypasses credit checks when `SUBSCRIPTIONS_ENABLED=false`.
- `backend/app/auth/dependencies.py:44-45` bypasses credit checks for `pro` and `enterprise` regardless of balance.
- `backend/app/routers/plans.py:159-194` uses direct `deduct_credit`, charges only `free` users, charges 1 credit instead of roadmap cost 8, and charges variants once per request rather than per chargeable generation.
- No reservation commit/release path exists for generation failures or partial variant failures.
- `backend/app/routers/payments.py:45-53` directly increments `User.credits` instead of using the ledger purchase grant.
- Stripe webhook signature failures are converted to HTTP 400 by the catch-all handler instead of a clear 401.
- Stripe webhook event idempotency checks for an `evt_<event_id>` ledger row that is never written, so duplicate events are not durably detected.
- Stripe purchase errors leave the `Transaction` in `pending`; no failed status transition is applied.
- Stripe/JazzCash/Easypaisa webhook processing does not consistently validate amount, currency, payment status or transaction ownership before granting credits.
- JazzCash/Easypaisa webhook signature verification is conditional on a secret being present; fail-closed behavior needs verification against deployment requirements.

### Existing tests and missing coverage

- Existing: `test_monetization_m1.py`, `test_subscription_m3.py`, `test_stripe_m4.py`, `test_pakistan_payments_m5.py`, `test_credit_engine.py`, `test_plans.py`, `test_payments.py`.
- Missing: reservation integration, duplicate generation idempotency, failed-generation refund, concurrent reservation, flag-OFF restriction, durable duplicate webhook, invalid Stripe signature status, invalid amount/currency, failed payment status.

## Approved policy implementation

- Keep `SUBSCRIPTIONS_ENABLED=false`; no flag enablement.
- Enforce 24 one-time closed-testing credits per eligible account, idempotent and non-replenishing.
- Charge 8 credits per generation/variant operation via `CreditService.reserve_credits`; commit once on success; release/refund full reservation on failure/timeout/exception.
- Block insufficient balance, duplicate charge, and concurrent overspend.
- Keep paid checkout/purchase/renewal disabled; no paid entitlement activation from unverified requests.
- Preserve existing PKR/USD plans, provider integrations, transaction history, ledger/admin audit, and legitimate historical balances.
- Resolve Free-plan display inconsistency through authoritative catalog/config source; distinguish permanent Free entitlement from 24-credit closed-testing allocation.
- No migrations, env/secret/prod/deploy/git-destructive actions, no M11.

## Implementation rules

- Preserve all M0–M9 files, reports, evidence and working-tree changes.
- No commit, amend, push, PR, deploy, migration, production DB, environment or secret changes.
- No new plans, providers, pricing redesign or unrelated refactor.
- No historical report edits.
- No real payment transactions.
- Continue only safe workstreams if the owner decision remains absent.

## Verification plan

- Backend: `python -m compileall -q app tests`, focused payment tests, full `python -m pytest -q`.
- Frontend: `npm test`, `npm run lint`, `npm run build`.
- Flutter: `flutter test`.
- Evidence: `M10_MONETIZATION_EVIDENCE/` with source inventory, test logs, pricing comparison and provider verification status.
- Report: `NAKSHA_AI_PHASE10_MONETIZATION_FINAL_REPORT.md` with explicit verdict and NOT VERIFIED items.

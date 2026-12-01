# M10 Monetization Evidence Summary

## Owner decision
- Approved 2026-11-28 via prompts/prompts14.md: SUBSCRIPTIONS_ENABLED=false, 24 one-time closed-testing credits per eligible account, 8 credits per generation/variant, max 3 successful operations, no auto refill, paid checkout/purchases/renewals disabled, no live payments.

## Implemented
- One-time closed-testing allocation: CreditService.ensure_closed_testing_allocation with deterministic ledger marker closed_testing_alloc_v1_<user_id>. Preserves existing balances/history by writing zero-amount marker when account already has credits/ledger.
- Generation/variants: atomic 8-credit reservation via CreditService.reserve_credits, commit on success, full release/refund on failure/validation/exception, duplicate idempotency key rejected (409), variants use same reservation rules.
- Flag-off enforcement: check_credits enforces closed-testing balance when subscriptions disabled; pro/enterprise bypass only when subscriptions enabled.
- Payment hardening preserved: ledger purchase grants, durable webhook idempotency markers, Stripe invalid signature 401, amount/currency/status validation, fail-closed local webhook secrets, failed tx transitions.
- Pricing: /payments/pricing now includes authoritative plan_catalog with Free 0/0/10 and paid plans matching baseline; closed-testing metadata included; LandingPage Free corrected to 10 credits.

## Tests (actual)
- Backend full: 197 passed in 54.46s, exit 0 (ackend_full_pytest_rerun.txt).
- Frontend: 
pm test 41 pass/0 fail, 
pm run lint exit 0 with 5 pre-existing warnings, 
pm run build success with pre-existing chunk warning.
- Flutter: lutter test 39 passed, exit 0.

## Not verified / limitations
- Live Stripe/JazzCash/Easypaisa sandbox or production verification: NOT VERIFIED (no credentials/authorization/real transactions).
- Production env/deployed SUBSCRIPTIONS_ENABLED value: NOT VERIFIED.
- Account-abuse limitations remain: no invasive device fingerprinting/IP restrictions added per policy; allocation is per account only.

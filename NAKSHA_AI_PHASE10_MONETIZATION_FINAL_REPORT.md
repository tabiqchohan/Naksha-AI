# NAKSHA AI — M10 MONETIZATION FINAL REPORT

**Repository:** `D:\Quarter04\home-builder-app`  
**Branch:** `main`  
**Git HEAD:** `2240d20688c93b7d0c1143f9e091e6c0aeb0320e`  
**Prompts:** `prompts/prompts13.md`, `prompts/prompts14.md` (owner approval)  
**Roadmap:** `NAKSHA_AI_FINAL_IMPLEMENTATION_ROADMAP_DRAFT.md:138-147,233`  
**Verdict:** **PASS WITH CONDITIONS**

## 1. Executive verdict

M10 is implemented for the owner-approved closed-testing policy. Core generation accounting now uses atomic 8-credit reservation/commit/refund with idempotency and duplicate protection; flag-off closed testing enforces 24 one-time credits (3 successful operations) with no auto refill; paid checkout/purchases remain disabled; existing payment infrastructure and webhook hardening are preserved. Conditions remain because live provider sandbox/production verification, deployed env verification, and full anti-abuse identity controls are outside authorized scope.

## 2. Initial source inventory

- Existing monetization: `CreditService`, `CreditLedger`/`CreditUsage`, `Transaction`/`Subscription`/`Invoice`, Stripe/JazzCash/Easypaisa routes, pricing/wallet surfaces, M9 admin credit adjustments/audit.
- Pre-fix defects addressed: generation bypassed reservation (1 credit, free-only, variants once/request), flag-off allowed unbounded generation, webhook idempotency/signature/amount validation gaps, local webhooks not fail-closed without secret, Free pricing inconsistency on landing page.

## 3. Existing functionality preserved

- PKR/USD plan catalog preserved: Free 0/0/10, Starter 1499/7/80, Pro 4499/19/300, Architect 11999/49/1000, Studio 29999/129/3000.
- Stripe/JazzCash/Easypaisa integrations, transaction history, credit ledger, admin audit, frontend/Flutter wallet/pricing surfaces preserved.
- M0–M9 behavior preserved; full regression suites pass.

## 4. Exact defects found and fixed

| Defect | Fix | Status |
|---|---|---|
| Generation/variants not using `reserve_credits`, wrong cost, no idempotency/refund | `plans.py` uses `CreditService.reserve_credits` cost 8, idempotency keys, commit on success, release on failure; duplicate completed key returns 409 | Implemented/tested |
| `SUBSCRIPTIONS_ENABLED=false` bypassed credit checks/unlimited generation | `check_credits` enforces closed-testing allocation and minimum 8 credits when flag off; pro/enterprise bypass only when flag on | Implemented/tested |
| No one-time 24-credit allocation | Deterministic ledger marker `closed_testing_alloc_v1_<user_id>`; preserves existing balances/history | Implemented/tested |
| Concurrent overspend risk | Atomic `UPDATE users SET credits=credits-cost WHERE credits>=cost`; reservation/ledger written in same flow | Implemented/tested |
| Payment/webhook hardening gaps | Ledger purchase grants, durable webhook markers, Stripe 401 on invalid signature, amount/currency/status checks, fail-closed local secrets, failed tx transitions | Implemented/tested |
| Free plan display inconsistency (3 vs 10) | `/payments/pricing` authoritative `plan_catalog` includes Free 10; LandingPage shows 10 credits | Implemented/tested |

## 5. Files changed

| File | Reason |
|---|---|
| `backend/app/auth/dependencies.py` | Flag-off closed-testing enforcement; remove pro/enterprise bypass when disabled. |
| `backend/app/routers/auth.py` | Closed-testing allocation on register/login/me; preserve existing balances. |
| `backend/app/routers/plans.py` | Reserve/commit/release for generate and generate-variants; idempotency keys; duplicate protection. |
| `backend/app/routers/payments.py` | Prior M10 hardening preserved: ledger grants, webhook idempotency/signature/amount/currency/status checks, fail-closed local secrets. |
| `backend/app/services/credit_service.py` | One-time 24-credit allocation marker; atomic reservation deduction; no pro/enterprise bypass when flag off. |
| `backend/app/models/schemas.py` | Added `idempotency_key` to `GeneratePlanRequest`. |
| `frontend/src/components/LandingPage.jsx` | Free plan display corrected to 10 credits (authoritative catalog). |
| `backend/tests/*` | Updated/new tests for auth/plans/m2/M10 closed testing/payment security; fixed expectations for approved policy. |
| `M10_OWNER_DECISION_REQUEST.md`, `M10_EXECUTION_PLAN.md` | Updated with owner approval/policy. |
| `M10_MONETIZATION_EVIDENCE/*`, this report | Evidence and verdict. |

## 6. Credit reservation and refund flow

- Reserve: `CreditService.reserve_credits` locks user row, checks balance, atomically deducts credits with conditional UPDATE, creates `CreditUsage(status=reserved)` and `CreditLedger(entry_type=reservation, amount=-cost, idempotency_ref=res_<key>)`.
- Commit: on successful generation/variants, usage marked `completed`, total_generations incremented once per request.
- Release/refund: on validation/error/exception, `release_reservation` marks `released`, writes compensating `CreditLedger(entry_type=refund, amount=+cost, idempotency_ref=rel_<key>)` idempotently.
- Duplicate: same idempotency key + same payload/signature returns existing usage; completed duplicate request returns 409; conflicting payload rejected 400.

## 7. Idempotency and concurrency evidence

- Implemented/tested: duplicate generation same key no double-charge (409); duplicate variant same key 409; failed generation refunds full 8 credits; concurrent requests with 8-credit balance cannot overspend (`completed <= 1`, `reservations <= 1`).
- Payment/webhook idempotency: duplicate JazzCash/Stripe webhook grants once; durable ledger markers.

## 8. Flag ON/OFF behavior

- `SUBSCRIPTIONS_ENABLED=false` (default): closed-testing allocation enforced, generation requires 8 credits, paid purchase/checkout/renewal endpoints return 403, pro/enterprise bypass disabled. **Tested**.
- `SUBSCRIPTIONS_ENABLED=true`: existing paid-plan behavior and pro/enterprise bypass path preserved in code/tests where applicable. **Partially tested by existing suite with conftest default true; flag-off specific behavior also tested**.

## 9. Closed-testing quota decision and owner approval

Approved 2026-11-28 by `prompts/prompts14.md`. Policy recorded in `M10_OWNER_DECISION_REQUEST.md`: 24 one-time credits, 8 credits/op, max 3 ops, no refill, paid flows disabled, no live payments.

## 10. PKR/USD pricing comparison

Authoritative backend catalog now exposed by `/payments/pricing` `plan_catalog`: Free 0/0/10, Starter 1499/7/80, Pro 4499/19/300, Architect 11999/49/1000, Studio 29999/129/3000. Landing page Free corrected to 10 credits. Packs unchanged. See `M10_MONETIZATION_EVIDENCE/pricing_comparison.md`.

## 11. Provider-by-provider webhook verification

| Provider | Signature | Amount/currency/status | Idempotency | Status |
|---|---|---|---|---|
| Stripe | Invalid signature 401 via `stripe.Webhook.construct_event` | `payment_status=paid`, `currency=usd`, `amount_total` validated; mismatch marks tx failed | `evt_<event_id>` ledger marker | Automated tests PASS; sandbox/live NOT VERIFIED |
| JazzCash | HMAC SHA256; missing secret 503 fail-closed | `pp_ResponseCode` and `pp_Amount` validated; failures mark tx failed | `webhook_jazzcash_<txn>` marker | Automated tests PASS; sandbox/live NOT VERIFIED |
| Easypaisa | HMAC SHA256; missing secret 503 fail-closed | status/currency PKR/amount validated; failures mark tx failed | `webhook_easypaisa_<txn>` marker | Automated tests PASS; sandbox/live NOT VERIFIED |

## 12. Test commands and exact results

| Command | Result | Evidence |
|---|---:|---|
| `python -m compileall -q app tests` (backend) | exit 0 | console |
| `python -m pytest tests/test_m10_closed_testing.py -q` | 9 passed | console |
| `python -m pytest -q` (backend full, rerun after M2 fix) | **197 passed, 0 failed, 54.46s**, exit 0 | `M10_MONETIZATION_EVIDENCE/backend_full_pytest_rerun.txt` |
| `npm test` (frontend) | **41 pass, 0 fail**, exit 0 | `M10_MONETIZATION_EVIDENCE/frontend_test.txt` |
| `npm run lint` (frontend) | exit 0, 5 pre-existing warnings | `M10_MONETIZATION_EVIDENCE/frontend_lint.txt` |
| `npm run build` (frontend) | exit 0, pre-existing chunk warning | `M10_MONETIZATION_EVIDENCE/frontend_build.txt` |
| `flutter test` (mobile) | **39 passed, 0 failed**, exit 0 | `M10_MONETIZATION_EVIDENCE/flutter_test.txt` |

## 13. Sandbox verification evidence

**NOT VERIFIED.** No authorized sandbox credentials or live provider calls used.

## 14. Live provider verification status

**NOT VERIFIED.** No live Stripe/JazzCash/Easypaisa credentials, production env access, or real-money transactions.

## 15. Remaining risks and conditions

- **Sandbox/live provider verification not performed** (condition). Automated webhook tests cover signature/idempotency/amount/currency/status logic with mocks.
- **Deployed `SUBSCRIPTIONS_ENABLED` value not verified** from repo/runtime; code default is false and render.yaml does not set it.
- **Account-abuse limitation**: allocation is one-time per eligible account; no invasive device fingerprinting/IP restrictions added per owner constraint. Duplicate-account abuse remains a documented limitation.
- **Closed-testing marker for legacy credited accounts** records zero-amount marker to avoid duplicate grants while preserving balance; policy-compliant but should be monitored.
- **M10 only**: no M11 started.

## 16. NOT VERIFIED

- Live/sandbox Stripe/JazzCash/Easypaisa end-to-end transactions.
- Production env/secret/deployed flag values.
- Refund/reversal provider flows not already supported.
- Invasive anti-abuse controls (explicitly disallowed by owner policy).

## Final

M10 complete under approved closed-testing policy with conditions above. No git commit/amend/push/PR/deploy/migration/prod DB/env/secret changes performed.
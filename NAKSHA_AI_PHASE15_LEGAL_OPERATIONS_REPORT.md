# NAKSHA AI — Phase 15 Legal, Business & Customer Operations Report

**Date:** 2026-11-30  
**Workspace:** `D:\Quarter04\home-builder-app`  
**Branch/HEAD:** `main` @ `2240d20688c93b7d0c1143f9e091e6c0aeb0320e` (dirty worktree preserved; no commit/amend/push/PR/deploy/migration/prod DB/env/secret change)  
**Scope:** M15 per `prompts/prompts21.md` — publish required legal/policy/support/reconciliation artifacts and wire reachable UI surfaces; preserve M0–M14 behavior/artifacts/conditions.  
**Final status:** **PASS WITH CONDITIONS** (local implementation/evidence complete; legal review/support/provider/deployed operational verification remain owner-dependent/NOT VERIFIED)

## 1) Executive Summary
- Implemented a verified-facts-based Policy Center on web (`PolicyCenterModal` + `legalContent.js`) covering Terms, Privacy, Billing, Refund, Credit, AUP, AI Disclaimer, Engineering/Architectural Disclaimer, Data Retention/Deletion, FAQ, Support/Bug/Feedback/Data-deletion guidance.
- Wired policy/support access from landing/footer, profile, and buy-credits flows; kept legacy `PrivacyPolicyModal`/`TermsModal` as wrappers.
- Added Flutter parity via `LegalSupportScreen` and links from profile, buy-credits, and subscription wallet screens.
- Added reconciliation/support-ops evidence docs with formulas, sources, and explicit NOT VERIFIED limits.
- Verification: frontend lint/test/build pass (pre-existing FloorPlan2DCanvas warnings remain), backend compileall + targeted payments tests pass (8), mobile analyze has 1 info warning in new screen, mobile tests pass (39).
- No fake legal review/support/payment/provider/deployed claims made.

## 2) Behavior/Policy Traceability (verified facts)
| Area | Verified behavior (code) | Policy/docs | Status |
|---|---|---|---|
| Closed testing | `SUBSCRIPTIONS_ENABLED=false` default; purchases/subscription activation gated in payments router; closed-testing 24-credit allocation distinct from Free baseline 10. | Terms, Billing, Credits, Refund, FAQ, Support | Verified in code; live flag NOT VERIFIED |
| Credit cost | `OPERATION_COSTS`: plan_generation=8, plan_revision=3, ai_consultation=2, design_improvement=2, plan_repair=4, others 0. | Credits, FAQ, Billing | Verified |
| Reserve/commit/release | Idempotent reserve/commit/release in `credit_service.py`; generation failure refund path present. | Credits, Refund, FAQ | Verified by code/tests context |
| Purchases/payments | Stripe/JazzCash/Easypaisa/dev integrations exist; disabled during closed testing; pricing catalog in `/api/v1/payments/pricing`. | Billing, Refund, Terms | Code present; live provider ops NOT VERIFIED |
| Project deletion | Authenticated owner project delete endpoint exists. | Data Retention, Support, FAQ | Verified |
| Account deletion | No verified self-service account deletion endpoint. | Data Retention, Support, FAQ | NOT VERIFIED as self-service; support process required |
| Support channel | No configured/verified support email/helpdesk/ticket URL in repo. | Support, FAQ | NOT VERIFIED |
| AI/provider data retention | Provider-dependent; no provider terms evidence in repo. | Privacy, AI Disclaimer | NOT VERIFIED |

Evidence: `M15_LEGAL_OPERATIONS_EVIDENCE/behavior_policy_traceability.md`, `behavior_policy_traceability.json`, `behavior_audit_quick.txt`.

## 3) Published/Reachable Artifacts
### Web
- `frontend/src/lib/legalContent.js` — policy/FAQ/support content; `LEGAL_REVIEW_STATUS` pending; `SUPPORT_INFO` NOT VERIFIED.
- `frontend/src/components/PolicyCenterModal.jsx` — tabbed Policies/FAQ/Support/Bug/Feedback/Data deletion UI; mobile-readable layout.
- `frontend/src/components/PrivacyPolicyModal.jsx`, `frontend/src/components/TermsModal.jsx` — wrappers to PolicyCenterModal.
- `frontend/src/App.jsx` — PolicyCenterModal wired; footer links (Terms/Privacy/Billing & Credits/Support & FAQ).
- `frontend/src/components/LandingPage.jsx` — footer policy/support links via `onOpenPolicy`.
- `frontend/src/components/ProfileModal.jsx` — Help/Policies & Support button.
- `frontend/src/components/BuyCreditsModal.jsx` — closed-testing/billing disclaimer + Billing/Credit/Refund policy link.

### Flutter
- `mobile/lib/screens/legal_support_screen.dart` — policy/FAQ/support parity screen; NOT VERIFIED support status.
- `mobile/lib/profile_screen.dart` — Legal/Policies/Support entry.
- `mobile/lib/buy_credits_screen.dart` — closed-testing dialog includes Policies action.
- `mobile/lib/screens/subscription_wallet_screen.dart` — AppBar Policies action.

### Ops/Reconciliation
- `M15_LEGAL_OPERATIONS_EVIDENCE/reconciliation_playbook.md` — formulas, sources, cadence, limits.
- `M15_LEGAL_OPERATIONS_EVIDENCE/reconciliation_formulas.json` — machine-readable metric map.
- `M15_LEGAL_OPERATIONS_EVIDENCE/support_ops.md` — support/bug/feedback/deletion/discrepancy handling; NOT VERIFIED channel.

## 4) Verification Evidence
| Check | Result | Evidence/notes |
|---|---:|---|
| `frontend npm run lint` | PASS (warnings) | Pre-existing FloorPlan2DCanvas set-state-in-effect warnings; M15 unused-prop warnings resolved |
| `frontend npm test` | PASS | 41 passed, 0 failed (`src/lib/*.test.js`) |
| `frontend npm run build` | PASS | Vite build succeeded; PolicyCenterModal chunk emitted |
| `backend python -m compileall app tests` | PASS | includes `app/routers/payments.py` |
| `backend pytest tests/test_payments.py tests/test_pakistan_payments_m5.py -q` | PASS | 8 passed |
| `mobile flutter analyze` | PASS WITH INFO | 1 info: `prefer_const_constructors` in `legal_support_screen.dart:85` |
| `mobile flutter test` | PASS | 39 passed |

## 5) Conditions / NOT VERIFIED / Owner Dependencies
- **Independent legal review pending** — drafts are not legal advice/compliance certification. Owner must obtain qualified counsel review before relying on them.
- **Support channel NOT VERIFIED** — no verified support email/helpdesk/ticket URL/SLA/escalation owner configured.
- **Live payments/refunds/chargebacks NOT VERIFIED** — no live/sandbox provider settlement, refund, dispute/chargeback evidence; no chargeback model/webhook reconciliation.
- **Production retention/backup/provider AI terms NOT VERIFIED** — deployment config, backup/log retention, provider data retention/training terms not evidenced.
- **Deployed/browser/device visual QA NOT VERIFIED** — no deployed Vercel/mobile device/browser screenshot verification in this run.
- **M11–M14 prior conditions preserved** — Vercel prod old bundle/M11 wiring not deployed from HEAD; M12 npm/pip-audit/proxy/body-limit/prod env/DB pool/PITR/E2E gaps; M13 supported-case-only; M14 live Neon/env identity/domain assignment NOT VERIFIED.

## 6) Recommendation
**M15 = PASS WITH CONDITIONS** for local policy/support/reconciliation implementation and feasible verification. Do not claim legal approval, operational support readiness, live payment/chargeback operations, or deployed production readiness until owner-dependent evidence is obtained. Next owner actions: provide/verify support channel + SLA, obtain legal review, verify provider/payment/refund/chargeback operations, confirm retention/backup/provider terms, and perform deployed browser/device QA.

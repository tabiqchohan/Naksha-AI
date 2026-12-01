# M14 Execution Plan - Production Readiness & Release Verification

## Scope
- Read-only M14 verification per `prompts/prompts20.md`.
- No deploy, no migration execution, no prod data modification, no release publishing, no secret exposure.
- Preserve dirty worktree and all M0-M13 artifacts/conditions.

## Checklist
1. **Release-state inventory**: capture branch/HEAD/origin, git log/status, dirty worktree summary, milestone artifact/report presence.
2. **Config/deploy verification (no secret values)**: inspect `backend/.env.example`, `backend/app/config.py`, `render.yaml`, `Procfile`, `backend/Dockerfile` (if present), `frontend/vercel.json`, `.github/workflows/ci.yml`, frontend/backend package manifests; record env-name presence and risky defaults.
3. **DB/migrations**: inspect Alembic config/env/versions chain, prod DB reconciliation artifacts (`NAKSHA_AI_PRODUCTION_DATABASE_*`, `0005_prod_reconciliation.py`); report applied/expected state as evidenced, NOT VERIFIED where live DB inaccessible.
4. **Security/readiness sanity**: confirm CORS/rate-limit/body-limit/auth/health/error-sanitization/payment-flag wiring from code/config; note dependency audit status from M12 evidence.
5. **Public endpoint checks (read-only)**: capture DNS/SSL/HTTP evidence for Render health and Vercel prod root/assets; compare Vercel bundle to local M11 dist fingerprint.
6. **Safe cross-module smoke checks**: run lightweight local read-only checks feasible in dirty worktree (compileall/targeted tests/build fingerprints) and cite prior M12/M13 evidence; do not mutate prod.
7. **Evidence/reporting**: write all outputs to `M14_PRODUCTION_READINESS_EVIDENCE/`; produce `NAKSHA_AI_PHASE14_PRODUCTION_READINESS_FINAL_REPORT.md` with verdict, PASS/WARN/FAIL/NOT VERIFIED items, risks, and no-fake-green claims.

## Constraints
- Owner-approved M10 closed-testing remains in force: `SUBSCRIPTIONS_ENABLED=false`, 24/8 credits, no live payments.
- M11 deployment condition unresolved; Vercel prod currently old bundle until owner-approved corrective action.
- M12/M13 conditions preserved.

# M17 Regression Maintenance and CI

- Local regression status: **PASS**
- Remote GitHub Actions status: **NOT VERIFIED**
- No dependency upgrade, broad refactor or deployment was performed.

## 1. CI Workflow Inventory

File: `.github/workflows/ci.yml`

| Job | Purpose | Key commands / behavior |
|---|---|---|
| Backend | API regression | Install backend requirements, run pytest |
| Frontend | Web regression/build | Install frontend dependencies, lint, build |
| Mobile | Flutter regression/build | Flutter analyze, debug APK build |
| Deploy | Post-CI deployment hooks | Render/Vercel deploy hooks on main when secrets are configured |

Triggers/configuration were inspected, not executed remotely. Do not claim remote CI is green.

## 2. Local Commands and Results

| Check | Command | Result |
|---|---|---|
| M17 targeted backend | `python -m pytest tests/test_m17_operations.py -q` (from `backend`) | **10 passed in 2.84s** |
| Full backend | `python -m pytest -q` (from `backend`) | **219 passed in 96.07s** |
| Frontend lint | `npm run lint` (from `frontend`) | PASS; 2 pre-existing warnings in `FloorPlan2DCanvas.jsx:129/153` |
| Frontend tests | `npm test` (from `frontend`) | **45 passed, 0 failed** |
| Frontend build | `npm run build` (from `frontend`) | PASS; Vite production build completed |
| Flutter analyze | `flutter analyze` (from `mobile`) | 1 info: `prefer_const_constructors` at `legal_support_screen.dart:85:11` |
| Flutter tests | `flutter test` (from `mobile`) | **39/39 passed** |

Raw outputs are preserved in this directory:
- `pytest_m17.txt`
- `pytest_m17_after_fix.txt`
- `pytest_full_after_fix.txt`
- `pytest_full.txt` (initial run with test-harness rate-limit interference)
- `frontend_lint.txt`
- `frontend_test.txt`
- `frontend_build.txt`
- `flutter_analyze.txt`
- `flutter_test.txt`

## 3. Test-Harness Fixes

### API rate-limit interference
The initial full suite run produced many `429 Too Many Requests` failures because `backend/tests/conftest.py` raised the auth rate limit but left `RATE_LIMIT_API_PER_MINUTE` at the default `120`. The suite legitimately makes more than 120 API requests within a minute from the same TestClient bucket.

Fix:
- Added `os.environ["RATE_LIMIT_API_PER_MINUTE"] = "10000"` in `backend/tests/conftest.py`.
- This is test-only configuration; production defaults are unchanged.

### M3 provider retry constant
Three M3 tests referenced `ai_orchestration.PROVIDER_MAX_ATTEMPTS`, but the implementation only exposed `_provider_max_attempts()`. This caused `AttributeError` failures.

Fix:
- Added `PROVIDER_MAX_ATTEMPTS = _provider_max_attempts()` in `backend/app/services/ai_orchestration.py`.
- The existing dynamic helper remains in use for runtime retry decisions.
- No retry behavior or provider configuration changed.

After both fixes, the full backend suite passed: **219 passed**.

## 4. Coverage of Critical Paths

| Critical path | Existing coverage | M17 additions/notes |
|---|---|---|
| Generation | M3/M4/M5/M6/M9 plan tests; M17 generation metrics test | Attempt/success/failure observability tested |
| Validation/geometry | Geometry/CBM/editor tests; M17 validation metric test | Categories recorded; no generation false-success |
| Credits | Credit/payment tests; M17 helper test | Reservation/commit/release/inconsistency tested |
| Payments | Stripe/JazzCash/Easypaisa webhook tests; M17 failure metric test | Live provider transactions NOT VERIFIED |
| Auth/security | Auth, admin, WebSocket tests; M17 admin auth test | Non-admin dashboard access denied |
| CBM/BOQ/export | CBM editor/BOQ/drawing/export tests | Export failure metric exists; success not separately counted |
| Frontend/CBM sync | 45 frontend tests | Lint/build PASS |
| Mobile | 39 Flutter tests | Analyze info-only issue remains |

## 5. Regression Process

1. Every bug fix or change should add or update a focused regression test.
2. Run targeted tests first.
3. Run the full backend suite before handoff.
4. Run frontend lint/test/build for web changes.
5. Run Flutter analyze/test for mobile changes.
6. Preserve raw outputs for milestone evidence.
7. Do not auto-upgrade dependencies or perform broad refactors during incident response.
8. Do not claim remote CI/deploy success without a remote run URL/evidence.
9. For production regressions, follow `incident_runbooks.md` and obtain deployment approval.
10. Review test flakiness and rate-limit interference; keep test-only limits isolated from production config.

## 6. Known Risks and Gaps

| Risk | Status | Owner action |
|---|---|---|
| Remote CI not inspected | NOT VERIFIED | Provide latest GitHub Actions run and status |
| Dependency audits incomplete | M14 noted unresolved npm audit issues and unavailable `pip-audit` | Run approved audits, triage and patch with regression tests |
| Flutter analyze info issue | Open (1 info) | Add `const` in `legal_support_screen.dart:85` |
| Frontend lint warnings | Pre-existing 2 warnings | Review React effect/state pattern separately |
| No external monitoring test | Metrics are in-process only | Configure provider and verify alert delivery |
| Test suite duration | ~96s full backend | Keep within CI timeout; monitor flakiness |
| No load/performance regression suite | NOT VERIFIED | Add approved load testing before scale claims |

## 7. Remote CI and Deployment Boundary

- No commit, push, PR or deployment was performed.
- The workflow file is inspected only; remote jobs may not match local state because the worktree is uncommitted.
- Deploy hooks must not be triggered without separate owner authorization.
- Do not treat local PASS as production deployment evidence.

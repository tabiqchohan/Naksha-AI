# NAKSHA AI - PHASE 17 POST-LAUNCH OPERATIONS REPORT

**Milestone:** M17 - Original Roadmap Phase 17  
**Repository:** `D:\Quarter04\home-builder-app`  
**Branch:** `main`  
**HEAD:** `2240d20688c93b7d0c1143f9e091e6c0aeb0320e`  
**Date:** 2026-11-30  
**Final verdict:** **PASS WITH CONDITIONS**

---

## 1. Executive Verdict

M17 is **PASS WITH CONDITIONS**.

The source-level operational implementation and evidence are complete for this repository: an in-process operational monitor, 33 defined metrics, 13 alert rules with role-based owners and runbooks, admin visibility, generation/credit/payment/validation instrumentation, incident/support/backup/regression documentation, and a daily/weekly review framework. Local regression checks are green.

The milestone cannot be PASS unconditionally because required live operational access and independent evidence were unavailable:
- No external monitoring provider or alert delivery is configured.
- No named incident/on-call ownership or rota was assigned.
- Production PostgreSQL backup/PITR/restore recoverability is NOT VERIFIED.
- Support channel, SLA and volume are NOT VERIFIED.
- Vercel still serves the stale `nakashaai` bundle; Render health reports `environment":"development"`.
- Live payment, analytics and remote CI verification are NOT VERIFIED.
- Dependency/security audit gaps from M14 remain for owner triage.

No commit, push, PR, deployment, production config change, migration, data change, publishing, ad spend, outreach, monitoring-service purchase or production recovery action was performed.

---

## 2. Exact Approved Scope and Completion Status

| Approved scope item | Status | Evidence / note |
|---|---|---|
| Daily/weekly uptime monitoring | PASS WITH CONDITIONS | Health check, API metrics, daily/weekly template; no external uptime provider |
| Generation success/failure monitoring | PASS (source-level) | `generation_attempts_total`, `generation_success_total`, `generation_failures_total`; tested |
| Validation failure monitoring | PASS (source-level) | `validation_failures_total` by category; export failure metrics |
| Payment and credit monitoring | PASS (source-level) | Webhook/credit counters; closed-testing policy preserved; live payments NOT VERIFIED |
| Database health monitoring | PASS WITH CONDITIONS | `/health` DB probe and `database_up`; production backup/PITR NOT VERIFIED |
| Error-rate monitoring | PASS (source-level) | HTTP 4xx/5xx, latency, request counters |
| Support-volume monitoring | NOT VERIFIED | Gauge and process documented; no verified support channel |
| Business metrics | PASS (definitions) / NOT VERIFIED (live) | Signup metric, M16 funnel instrumentation, business dictionary; no production values |
| Incident ownership | PASS WITH CONDITIONS | Role-based matrix; named assignment OWNER ACTION REQUIRED |
| Security alerts | PASS (source-level) | WebSocket/auth failure alert and security runbook; live security tooling NOT VERIFIED |
| Backup verification | NOT VERIFIED | Historical M12 SQLite drill only; no current production restore evidence |
| Regression maintenance | PASS (local) / NOT VERIFIED (remote CI) | 219 backend, 45 frontend, 39 Flutter tests pass locally |
| No unapproved scope expansion | PASS | No M18, feature, roadmap, deployment or production change |

**Sequence completion:** dashboards/alerts -> ownership rota -> incident/support procedures -> weekly review cadence. All were implemented at source/document level; live operational execution remains owner-dependent.

---

## 3. Files Inspected and Modified

### Inspected for M17 baseline
- `prompts/prompts23.md`
- `NAKSHA_AI_MASTER_ROADMAP.md` Phase 17
- `NAKSHA_AI_FINAL_IMPLEMENTATION_ROADMAP_DRAFT.md`
- `render.yaml`
- `.github/workflows/ci.yml`
- `backend/app/main.py`, `backend/app/config.py`, `backend/app/database.py`
- `backend/app/routers/plans.py`, `payments.py`, `auth.py`, `collaboration.py`, `admin.py`, `projects.py`
- `backend/app/services/ai_orchestration.py`, `credit_service.py`, `ai_engine.py`, `geometry_validator.py`, `cbm_adapter.py`
- `backend/tests/` including M3/M5/M9/M12/M13/M17 coverage
- `frontend/` M16 analytics, legal/policy and build output
- `mobile/` legal/support and subscription/wallet surfaces
- M12, M14, M15 and M16 reports/evidence
- `NAKSHA_AI_NEON_DATABASE_BACKUP_MIGRATION_REPORT.md`
- `NAKSHA_AI_VERCEL_PRODUCTION_FORENSIC_REPORT.md`

### M17 modified/new source files
| File | Change |
|---|---|
| `backend/app/services/operational_monitoring.py` | New metric catalog, alert rules, monitor, sanitization, dedupe and evaluator |
| `backend/app/main.py` | Request metrics and health/DB metrics |
| `backend/app/routers/plans.py` | Generation, validation and export failure metrics |
| `backend/app/services/credit_service.py` | Reservation, commit, release and inconsistency metrics |
| `backend/app/routers/payments.py` | Webhook attempt/success/failure/duplicate metrics |
| `backend/app/routers/auth.py` | Signup business metric |
| `backend/app/routers/collaboration.py` | WebSocket connection/auth/error metrics |
| `backend/app/routers/admin.py` | Admin-only operations dashboard endpoint |
| `backend/tests/test_m17_operations.py` | New M17 metric/alert/dashboard tests |
| `backend/tests/conftest.py` | Test-only API rate-limit setting to prevent false 429 failures |
| `backend/app/services/ai_orchestration.py` | Exposed `PROVIDER_MAX_ATTEMPTS` constant expected by existing M3 tests |

### M17 evidence/report files
- `M17_OPERATIONS_EVIDENCE/operational_baseline.md`
- `M17_OPERATIONS_EVIDENCE/monitoring_metric_catalog.md`
- `M17_OPERATIONS_EVIDENCE/alert_definitions.md`
- `M17_OPERATIONS_EVIDENCE/incident_ownership_matrix.md`
- `M17_OPERATIONS_EVIDENCE/incident_runbooks.md`
- `M17_OPERATIONS_EVIDENCE/support_operations.md`
- `M17_OPERATIONS_EVIDENCE/backup_recovery_verification.md`
- `M17_OPERATIONS_EVIDENCE/regression_maintenance.md`
- `M17_OPERATIONS_EVIDENCE/daily_weekly_review_template.md`
- `M17_OPERATIONS_EVIDENCE/business_metrics_dictionary.md`
- `M17_OPERATIONS_EVIDENCE/owner_actions_required.md`
- `M17_OPERATIONS_EVIDENCE/live_checks.md`
- `M17_OPERATIONS_EVIDENCE/final_status.json`
- Raw outputs `pytest_m17.txt`, `pytest_m17_after_fix.txt`, `pytest_full.txt`, `pytest_full_after_fix.txt`, `frontend_lint.txt`, `frontend_test.txt`, `frontend_build.txt`, `flutter_analyze.txt`, `flutter_test.txt`
- `NAKSHA_AI_PHASE17_OPERATIONS_REPORT.md`

All other modified/untracked worktree files are pre-existing M0-M16 work and were preserved.

---

## 4. Monitoring and Dashboard Implementation

### Core implementation
`backend/app/services/operational_monitoring.py` provides:
- `METRIC_CATALOG`: 33 metric definitions with area, description and calculation.
- `ALERT_RULES`: 13 actionable rules with severity, owner role, runbook, response and escalation.
- `OperationalMonitor`: thread-safe counters/gauges, dedupe TTL and snapshot generation.
- `evaluate_alerts()`: count, ratio, average, gauge and age-based evaluation.
- Label allowlist/sanitization that drops emails, tokens, passwords, user/project identifiers, prompts, content, addresses and payloads.
- Recording helpers for HTTP, health, generation, validation, exports, credits, payments, WebSocket, signup and backup.

### Integration points
| Area | Instrumentation |
|---|---|
| HTTP/API | Middleware records requests, 4xx/5xx and latency |
| Health/database | `/health` records check and DB probe gauge |
| Generation | Generate/variants record attempt, success and failure; failures never success |
| Validation | Geometry, AI orchestration, CBM and plan categories |
| Exports | Plan/CBM PDF, DXF, image and project failures |
| Credits | Reservation outcome, failures, commit, release, skipped transitions, inconsistency |
| Payments | Stripe/JazzCash/Easypaisa webhook attempts, success, failures, duplicates |
| WebSocket | Connections, auth failures, unexpected errors |
| Business | Successful signup counter; M16 frontend funnel remains available |
| Backup | Success timestamp/failure/verified helpers exist; no production job wired yet |

### Admin dashboard
- Endpoint: `GET /api/v1/admin/operations/dashboard`
- Access: authenticated admin only; non-admin returns `403`.
- Returns monitoring snapshot, active alerts, business metrics, metric catalog, alert definitions.
- Explicitly returns:
  - `live_monitoring`: `NOT VERIFIED`
  - `support_operations`: `NOT VERIFIED`
  - `backup_recovery`: `NOT VERIFIED`

### Limitation
The monitor is in-process only. It resets on restart, does not aggregate across instances, and has no external exporter, historical store, dashboard UI, pager or alert destination. It is safe and useful for source-level operations but is not a live operations system.

---

## 5. Alert Definitions and Verification

Thirteen rules are defined:

| Alert | Severity | Owner role | Runbook |
|---|---|---|---|
| `database_probe_down` | critical | Platform On-Call | `database_connection_failure` |
| `health_db_failure_streak` | critical | Platform On-Call | `database_connection_failure` |
| `api_5xx_rate_high` | critical | Platform On-Call | `api_outage` |
| `api_latency_average_high` | warning | Platform On-Call | `api_outage` |
| `generation_failure_rate_high` | critical | Generation/Quality On-Call | `generation_provider_timeout` |
| `validation_failure_spike` | warning | Generation/Quality On-Call | `invalid_generated_geometry` |
| `payment_webhook_failure` | critical | Payments On-Call | `payment_webhook_inconsistency` |
| `credit_reservation_failure` | critical | Platform On-Call | `stuck_credit_reservation` |
| `credit_inconsistency` | critical | Credits/Finance Owner | `stuck_credit_reservation` |
| `websocket_auth_failure_spike` | warning | Security On-Call | `account_compromise_auth_failure` |
| `support_backlog_high` | warning | Support Lead | `support_escalation` |
| `backup_evidence_missing_or_stale` | critical | Data/Platform Owner | `backup_failure` |
| `backup_failure` | critical | Data/Platform Owner | `backup_failure` |

**Verified locally:**
- Every rule has an owner role, runbook, recommended response and escalation.
- Every severity is `critical` or `warning`.
- API 5xx ratio, generation failure ratio, payment failure, database down and missing-backup conditions trigger as expected.
- WebSocket failure spike remains clear below threshold.
- Credit helper events are recorded.
- Admin dashboard authorization is enforced.

**Not verified:** actual delivery, paging, deduplication across instances, on-call acknowledgement or production threshold tuning. See `M17_OPERATIONS_EVIDENCE/alert_definitions.md`.

---

## 6. Operational Ownership Matrix

Severity model: SEV1 critical (broad outage/data/payment/security/backup risk), SEV2 high, SEV3 medium, SEV4 low.

Roles defined:
- Incident Commander
- Platform On-Call
- Generation/Quality On-Call
- Payments On-Call
- Credits/Finance Owner
- Security On-Call
- Data/Platform Owner
- Support Lead
- Operations Owner

The matrix covers availability, generation outage/quality, geometry/CBM, payment/credit, database, auth/security, backup/recovery, support escalation and post-release regression. Each row defines primary owner, supporting roles, initial severity, required evidence and closure criteria.

**Actual named assignment and rota:** `OWNER ACTION REQUIRED`. No employee names, personal emails or on-call availability were invented.

See `M17_OPERATIONS_EVIDENCE/incident_ownership_matrix.md`.

---

## 7. Incident and Support Runbooks

Documented runbooks:
1. API outage
2. Generation provider timeout/outage
3. Invalid/degraded generated geometry
4. Failed/stuck credit reservation
5. Duplicate/inconsistent payment webhook
6. Database connection failure
7. Suspected account compromise/authorization failure
8. Backup failure
9. Customer-reported project/export issue
10. Regression after release
11. Support backlog escalation

Each includes detection, initial triage, safe diagnostics, containment, recovery, customer communication, evidence, escalation and closure. All recovery actions are documented only; no production recovery was performed.

**Support status:** NOT VERIFIED. M15 conditions remain: `SUPPORT_INFO` contact fields are empty; no verified support email/helpdesk/ticketing, SLA, Support Lead or escalation path exists. Do not claim operational customer support.

See `M17_OPERATIONS_EVIDENCE/incident_runbooks.md` and `support_operations.md`.

---

## 8. Backup and Recovery Evidence

### Current verdict
**Production PostgreSQL backup/recovery: NOT VERIFIED.**

### Historical evidence
- `M12_SECURITY_RELIABILITY_EVIDENCE/backup_restore_drill.json` shows an isolated SQLite backup/restore drill PASS at `2026-11-29T19:16:21.638423Z`.
- The drill copied a SQLite DB, restored it to a new file and verified a row.
- It does not prove Neon/PostgreSQL backup, PITR, retention, encryption, access control or current recoverability.
- M12 notes explicitly state production backup/restore was not executed.

### Neon report
`NAKSHA_AI_NEON_DATABASE_BACKUP_MIGRATION_REPORT.md` claims a production snapshot and successful migration stamp. No snapshot ID, restore test, checksum or isolated restore artifact was available. It is historical documentation, not reproducible recovery evidence.

### Missing
- Backup schedule/frequency and retention.
- Latest backup artifact ID/timestamp.
- PITR availability.
- RPO/RTO approval.
- Isolated restore drill for current production PostgreSQL.
- Data-integrity verification after restore.
- Backup success/failure wiring to alerts.

See `M17_OPERATIONS_EVIDENCE/backup_recovery_verification.md`.

---

## 9. Regression and CI Results

### Local results
| Check | Command | Result |
|---|---|---|
| M17 targeted | `python -m pytest tests/test_m17_operations.py -q` | **10 passed** (2.84s initial; 2.95s after harness fix) |
| Full backend | `python -m pytest -q` | **219 passed in 96.07s** |
| Frontend lint | `npm run lint` | PASS; 2 pre-existing `FloorPlan2DCanvas.jsx` warnings |
| Frontend tests | `npm test` | **45 passed, 0 failed** |
| Frontend build | `npm run build` | PASS |
| Flutter analyze | `flutter analyze` | 1 info at `legal_support_screen.dart:85:11` |
| Flutter tests | `flutter test` | **39 passed** |

### Test-harness fixes
- Added test-only `RATE_LIMIT_API_PER_MINUTE=10000` in `backend/tests/conftest.py`. The initial full suite hit the default 120/min limit and produced false 429 failures. Production defaults are unchanged.
- Added `PROVIDER_MAX_ATTEMPTS = _provider_max_attempts()` in `backend/app/services/ai_orchestration.py` because existing M3 tests referenced that constant. No retry behavior changed.

### CI
`.github/workflows/ci.yml` contains backend, frontend, mobile and deploy-hook jobs. **Remote GitHub Actions status is NOT VERIFIED**; no remote run URL was inspected. Do not claim CI green.

### Dependency/security risk
M14 noted unresolved npm audit issues and unavailable `pip-audit`. No dependency upgrade or broad refactor was performed. Owner must run approved audits and patch with regression tests.

See `M17_OPERATIONS_EVIDENCE/regression_maintenance.md`.

---

## 10. Business Metrics and Actual Availability

Definitions cover active users, signups, first plan, first export, generation success/failure, validation failure, credit consumption/balances, payment failures, renewals, MRR/ARR, conversion, churn, refunds/chargebacks, AI provider errors/cost, support volume/backlog, availability and error rate.

**Actual production values available in M17:** none for business/historical reporting.
- Signup, generation, validation, credit, payment, WebSocket and API counters exist in-process.
- Admin dashboard can show current-process counters and database user totals when deployed.
- M16 analytics is source-level; live provider ingestion NOT VERIFIED.
- Support volume, revenue, MRR/ARR, paid conversion, churn, refunds, AI cost and uptime percentage are MISSING/NOT VERIFIED.

No historical metrics, revenue, customers, uptime percentages or AI costs were fabricated. Closed-testing policy remains: `SUBSCRIPTIONS_ENABLED=false`, 24 one-time credits, 8 credits per generation/variant, no automatic refill or paid purchases.

See `M17_OPERATIONS_EVIDENCE/business_metrics_dictionary.md`.

---

## 11. Live Checks and Timestamps

| Check | Timestamp (UTC) | Result |
|---|---:|---|
| Render `/health` earlier | 2026-11-30T18:06:10Z | Timeout |
| Render `/health` follow-up | 2026-11-30T18:14:15.7148458Z | `200` `{"status":"ok","database":"ok","version":"1.0.0","environment":"development"}` |
| Vercel root | 2026-11-30T18:14:17.7273906Z | `200`; title `nakashaai`; `/assets/index-CSagP44z.js`; `/assets/index-Bf8S15C4.css` |

Interpretation:
- API/database health is reachable, but deployed environment reports `development`; production parity NOT VERIFIED.
- Vercel still serves the stale bundle identified in M14/M16; latest build parity NOT VERIFIED.
- No authenticated production calls, DB queries, payment calls, support tests, monitoring delivery tests or remote CI checks were performed.

See `M17_OPERATIONS_EVIDENCE/live_checks.md`.

---

## 12. NOT VERIFIED Items and Owner Actions

### NOT VERIFIED
- Live monitoring ingestion, dashboards, alert delivery and paging.
- Named ownership/rota and on-call availability.
- Production PostgreSQL backup/PITR/restore and RPO/RTO.
- Support channel, volume, SLA and Support Lead.
- Vercel deployment parity and Render production environment parity.
- Live payment/webhook/refund/chargeback operations.
- Live analytics/funnel ingestion.
- Remote CI and deployment hook status.
- Dependency/security audit remediation.
- Actual business metrics and AI costs.

### Required owner actions
1. Assign named owners and backup/on-call rota.
2. Configure monitoring provider, dashboards and alert routing; test delivery.
3. Verify backup schedule/retention/PITR and run an isolated restore drill.
4. Configure and verify support channel, SLA and ticket ownership.
5. Deploy/verify latest approved Render/Vercel artifacts and environment parity.
6. Run remote CI and record evidence.
7. Run approved dependency/security audits and patch with tests.
8. Approve RPO/RTO, alert thresholds and support targets.
9. Verify analytics ingestion and AI cost source.
10. Keep paid operations disabled unless separately approved and verified.

Full list: `M17_OPERATIONS_EVIDENCE/owner_actions_required.md`.

---

## 13. Test Commands and Actual Outputs

```text
backend> python -m pytest tests/test_m17_operations.py -q
..........                                                               [100%]
10 passed in 2.84s

backend> python -m pytest -q
........................................................................ [ 32%]
........................................................................ [ 65%]
........................................................................ [ 98%]
...                                                                      [100%]
219 passed in 96.07s (0:01:36)

frontend> npm run lint
> oxlint
2 pre-existing warnings in src/components/FloorPlan2DCanvas.jsx (lines 129, 153)

frontend> npm test
 tests 45
 pass 45
 fail 0

frontend> npm run build
✓ built in 2.14s

mobile> flutter analyze
1 issue found: prefer_const_constructors at lib\screens\legal_support_screen.dart:85:11

mobile> flutter test
+39: All tests passed!
```

Raw outputs are preserved in `M17_OPERATIONS_EVIDENCE/`. The initial `pytest_full.txt` contains false 429 failures from the test-harness rate limit; `pytest_full_after_fix.txt` is the authoritative post-fix run.

---

## 14. Preservation Confirmation

- M0-M16 implementation work, reports, evidence directories, historical records and untracked files were preserved.
- No historical milestone report was deleted, renamed or overwritten.
- No approved roadmap change or new product scope was introduced.
- M10 closed-testing policy was not changed.
- M14 production-readiness conditions were not treated as resolved.
- M15 support/legal conditions and M16 marketing/analytics conditions remain visible.
- No production recovery action, migration, data modification, secret/env change, Render/Vercel config change, deployment, purchase, publication, ad spend or outreach occurred.

---

## 15. Git Status and No-Commit/No-Deploy Confirmation

- Branch: `main`
- HEAD: `2240d20688c93b7d0c1143f9e091e6c0aeb0320e`
- Worktree was already dirty before M17; existing modified/untracked files were preserved.
- Git status entries observed during M17: 285 before the final report; the report adds one untracked file (expected 286 after creation).
- M17 added untracked `M17_OPERATIONS_EVIDENCE/`, `backend/app/services/operational_monitoring.py`, `backend/tests/test_m17_operations.py` and this report; it modified existing tracked/untracked source files listed in Section 3.
- No commit, amend, push or PR was made.
- No deployment or deploy hook was triggered.
- No production configuration, environment variable, secret, migration or data was changed.

---

## 16. Final Conditions and Stop

M17 remains **PASS WITH CONDITIONS** until:
1. Every alert has a named owner/rota and verified delivery path.
2. Production backup/restore is proven with reproducible isolated evidence.
3. Support channel/SLA is configured and independently verified.
4. Deployment/environment parity is verified.
5. Remote CI and required regression checks are green.
6. Live payment/analytics/security monitoring is verified where applicable.

M17 is the final milestone in the approved M0-M17 roadmap. **STOP after M17.** Wait for separate explicit owner authorization before any consolidated commit, push, PR or deployment.

**Final report:** `NAKSHA_AI_PHASE17_OPERATIONS_REPORT.md`  
**Evidence directory:** `M17_OPERATIONS_EVIDENCE/`

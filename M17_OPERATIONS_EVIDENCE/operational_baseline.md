# M17 Operational Baseline

- Date: 2026-11-30
- Milestone: M17 - Post-Launch Operations
- Repository: `D:\Quarter04\home-builder-app`
- Branch: `main`
- HEAD: `2240d20688c93b7d0c1143f9e091e6c0aeb0320e`
- Scope source: `prompts/prompts23.md`, `NAKSHA_AI_MASTER_ROADMAP.md` Phase 17, `NAKSHA_AI_FINAL_IMPLEMENTATION_ROADMAP_DRAFT.md`
- Method: reuse M0-M16 reports and inspect only concrete operational gaps. No broad forensic re-audit was performed.

## 1. Baseline Summary

| Area | Implemented | Locally testable | Live independently verified | Owner credentials/configuration required | Remaining status |
|---|---|---|---|---|---|
| API availability | `/health` endpoint; request IDs; security/rate-limit middleware | Yes | Render health reachable on 2026-11-30 | Monitoring provider and alert delivery | Partial - live monitoring NOT VERIFIED |
| Frontend availability | Vercel deployment; static assets | Build locally | Vercel root returns 200 | Vercel deployment parity | Stale bundle / parity NOT VERIFIED |
| Backend errors | Structured request logs with request ID; sanitized 500 responses | Yes | No log-provider access | Log aggregation/export | Delivery NOT VERIFIED |
| API metrics | In-process request, 4xx/5xx, latency counters | Yes | Admin dashboard only if deployed | Scrape/exporter/dashboard provider | Live dashboard NOT VERIFIED |
| Database health | `/health` executes `SELECT 1`; SQLAlchemy DB config; pool settings | Yes | Render health reports database ok | Neon/Render access, PITR configuration | Production DB health monitoring NOT VERIFIED beyond public health |
| Generation | Attempt/success/failure counters across generate/variants | Yes | No production metric export | Monitoring provider | Source-level PASS; live NOT VERIFIED |
| Geometry/CBM validation | Validation failure counters by category; export failure counters | Yes | No production metric export | Monitoring provider | Source-level PASS; live NOT VERIFIED |
| Credits | Reservation, commit, release, skipped and inconsistency counters | Yes | No production metric export | Monitoring provider | Source-level PASS; live NOT VERIFIED |
| Payments | Webhook attempt/success/failure/duplicate counters | Yes | Closed-testing policy preserved; no live transactions run | Payment provider and monitoring provider | Live payments NOT VERIFIED |
| WebSocket | Connection, auth-failure and error counters | Yes | Not production-tested | Monitoring provider | Source-level PASS; live NOT VERIFIED |
| Support | M15 support process only; no verified operational channel | Documentation only | No | Support email/helpdesk/ticketing and owner | NOT VERIFIED |
| Business metrics | Signup counter; admin dashboard snapshot; M16 analytics instrumentation | Yes | M16 live analytics not verified | Analytics provider and production access | NOT VERIFIED live |
| Backup/recovery | Historical M12 isolated SQLite drill; Neon report claims snapshot | Isolated drill history | No current production backup artifact | Neon/Render backup access | Production PostgreSQL recoverability NOT VERIFIED |
| CI/regression | Local backend/frontend/Flutter checks; GitHub Actions workflow present | Yes | Remote CI run not inspected | GitHub Actions remote run evidence | Local PASS; remote CI NOT VERIFIED |
| Incident ownership | Role-based ownership matrix and runbooks | Document review | No real rota assigned | Owner assigns people/rota | OWNER ACTION REQUIRED |

## 2. Live Read-Only Checks

| Check | Timestamp (UTC) | Result | Interpretation |
|---|---:|---|---|
| Render `/health` earlier check | 2026-11-30T18:06:10Z | Timed out | Transient availability/ingestion uncertainty; not used as sole evidence |
| Render `/health` follow-up | 2026-11-30T18:14:15.7148458Z | `200` `{"status":"ok","database":"ok","version":"1.0.0","environment":"development"}` | API/database health reachable, but deployed environment reports `development`; production parity NOT VERIFIED |
| Vercel root | 2026-11-30T18:14:17.7273906Z | `200`; title `nakashaai`; `/assets/index-CSagP44z.js`; `/assets/index-Bf8S15C4.css` | Still the stale bundle identified in M14/M16; latest M11/M16/M17 changes not verified deployed |

No secret values were read or exposed. No production configuration was changed.

## 3. What Is Implemented

### Availability and backend
- `backend/app/main.py` exposes `/health`, records request IDs, enforces body-size and rate limits, applies security headers, and returns sanitized errors.
- HTTP middleware records request totals, 4xx, 5xx and latency counters through the M17 operational monitor.
- `/health` records database probe success/failure and updates the `database_up` gauge.

### Generation, validation and exports
- `backend/app/routers/plans.py` records generation attempts and success only after successful response preparation.
- Generation failures record sanitized reasons and are never counted as success.
- Validation failures are categorized for geometry constraints, AI orchestration, CBM and plan validation.
- Export failures are recorded for plan PDF/DXF, CBM drawings/PDF/DXF/image/project.

### Credits and payments
- `backend/app/services/credit_service.py` records reservation outcomes, commits, releases, skipped transitions and accounting inconsistencies.
- `backend/app/routers/payments.py` records Stripe, JazzCash and Easypaisa webhook attempts, successes, failures and duplicates with sanitized reasons.
- M10 closed-testing policy remains unchanged: `SUBSCRIPTIONS_ENABLED=false`, 24 closed-testing credits, 8 credits per generation/variant, no automatic refill or paid purchases.

### WebSocket, signup and business signals
- `backend/app/routers/collaboration.py` records authenticated connections, auth/authorization failures and unexpected errors.
- `backend/app/routers/auth.py` records successful business signups.
- `backend/app/routers/admin.py` exposes admin-only `GET /api/v1/admin/operations/dashboard` with in-process monitoring snapshot, business metrics, metric catalog, alert definitions, and explicit `NOT VERIFIED` flags for live monitoring, support and backup recovery.

### Monitoring implementation
- `backend/app/services/operational_monitoring.py` defines the metric catalog, alert rules, label sanitization, dedupe TTL, counter/gauge store and alert evaluator.
- The implementation is in-process only. No external monitoring service, exporter, paid plan or credential was added.

## 4. What Is Locally Testable

| Capability | Local evidence |
|---|---|
| Metric catalog completeness | `backend/tests/test_m17_operations.py::test_metric_catalog_covers_required_operational_areas` |
| Label sanitization / no sensitive labels | `test_monitor_records_and_sanitizes_labels` |
| Retry/dedupe behavior | `test_monitor_dedupes_retries` |
| Alert evaluation | `test_alert_evaluator_triggers_generation_payment_and_http_alerts`; `test_alert_evaluator_flags_database_and_missing_backup_evidence` |
| Alert ownership/runbook completeness | `test_every_alert_has_owner_runbook_response_and_escalation` |
| Credit metrics | `test_credit_metric_helpers_record_reservation_commit_release_and_inconsistency` |
| Health/admin dashboard | `test_health_and_admin_operations_dashboard_expose_metrics`; `test_operations_dashboard_requires_admin` |
| Generation/payment metrics | `test_generation_success_and_payment_failure_metrics_are_recorded` |
| Full backend regression | `219 passed in 96.07s` |
| Frontend lint/test/build | lint no errors (2 pre-existing warnings); 45/45 tests pass; production build PASS |
| Flutter analyze/test | 1 info-level `prefer_const_constructors`; 39/39 tests pass |

## 5. What Requires Owner Credentials or Configuration

- A monitoring provider/exporter and alert delivery destination.
- Render/Vercel access for deployed environment parity and deployment verification.
- Neon/Render database backup/PITR access and an isolated restore target.
- A verified support inbox/helpdesk/ticketing system, SLA and escalation ownership.
- Real named on-call/ownership assignments and rota.
- Production analytics provider ingestion from M16.
- Payment provider sandbox/live credentials only if paid operations are approved; closed testing must keep paid purchases disabled.
- Remote GitHub Actions run evidence and repository secrets status.

## 6. NOT VERIFIED Items

- Live alert delivery, paging, dashboards or metric ingestion.
- Production API uptime percentage.
- Production frontend deployment parity; Vercel still serves the stale `nakashaai` bundle.
- Render environment parity: public health reports `environment":"development"`.
- Production PostgreSQL backup configuration, PITR, retention, restore drill or RPO/RTO proof.
- Support operations, support volume, SLA response times or ticket backlog.
- Live payment/webhook transactions, refunds/chargebacks or provider operations.
- Live analytics/funnel ingestion.
- Remote CI status.
- Actual business/user/revenue/uptime/AI cost counts. No historical metrics were fabricated.

## 7. Historical Evidence Reused

- M12 `backup_restore_drill.json`: isolated SQLite copy/restore drill PASS at `2026-11-29T19:16:21.638423Z`. Historical only; does not prove current production PostgreSQL recoverability.
- M12 `backup_monitoring_notes.md`: production backup/restore was not executed.
- M14 final report: Vercel serves old bundle; Render health reports `development`; production DB migration state NOT VERIFIED.
- M15 `support_ops.md` and `final_status.json`: support channel/contact NOT VERIFIED.
- M16 `final_status.json`: live analytics/provider ingestion, Vercel parity, deployed screenshots and browser QA NOT VERIFIED.
- `NAKSHA_AI_NEON_DATABASE_BACKUP_MIGRATION_REPORT.md`: claims a Neon production snapshot and PASS migration, but no reproducible backup artifact or restore evidence was available in this run.

## 8. Preservation Boundary

- M0-M16 reports, evidence directories, historical records and untracked files were preserved.
- No historical report was deleted, renamed or overwritten.
- No roadmap or product scope change was made.
- No database migration, production data change, production environment/secret change, Render/Vercel config change, deployment, commit, amend, push or PR occurred.
- No monitoring service was purchased or activated.
- No external notification, customer contact, publishing, advertising, outreach or spend occurred.

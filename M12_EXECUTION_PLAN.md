# M12 Execution Plan

## Baseline
- Branch main, HEAD 2240d20, dirty worktree preserved (M10/M11 + prior milestone artifacts). No reset/clean.
- M11 final acceptance: PASS WITH CONDITIONS; Vercel prod serves old bundle, M11 wiring not in committed HEAD. No deployment/push/commit.

## Scope (approved M12)
- Security: input bounds, auth/authz/ownership, CORS/CSRF/XSS review, websocket auth/recovery/ownership, dependency audit, regression tests. Preserve M9 controls.
- AI reliability: bounded timeout/retry/fallback, malformed response/outage handling, preserve M2 deterministic geometry/validation, request tracing/diagnostics, no unbounded calls.
- DB reliability: pooling/session lifecycle/cleanup, connection failure/rollback, query/resource mgmt. No prod schema/migration.
- Frontend/3D perf: address build chunk-size warning via code splitting/lazy loading; Three.js disposal/renderer lifecycle; prevent duplicate render loops/leaks; preserve CBM/2D-3D sync.
- Monitoring/backups: health/logging/tracing review; backup docs; isolated restore drill with evidence; read-only prod health check if available.

## Key files/targets
- Backend: pp/main.py, pp/config.py, pp/database.py, pp/services/ai_engine.py, pp/services/ai_orchestration.py, pp/routers/*, pp/auth/*, pp/models/*, tests.
- Frontend: ite.config.js, src/App.jsx, heavy components/modals/canvas/3D, Model3DView.jsx, FloorPlan2DCanvas.jsx, package deps.
- Evidence: M12_SECURITY_RELIABILITY_EVIDENCE/*, final report.

## Planned changes
1. Add/confirm request size/input bounds and security regression tests; review CORS/CSRF/XSS and websocket controls.
2. Harden AI orchestration with explicit bounded timeout/retry/fallback/trace IDs and malformed-response handling; add tests.
3. Improve DB engine/session settings and lifecycle tests; document/execute isolated SQLite backup restore drill.
4. Frontend manual chunks/lazy-load heavy modals/views; verify Three.js cleanup; build comparison.
5. Run targeted/full relevant tests, dependency audits, capture evidence; write final report.

## Limitations to record
- No prod env/secret/deploy/migration/DB changes. Prod health only read-only if reachable. Vercel deployment mismatch remains M11 issue.

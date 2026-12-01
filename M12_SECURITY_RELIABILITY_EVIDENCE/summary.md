# M12 Security, Reliability & Performance Evidence

## Scope executed (local/code-level)
- Security hardening: request size guard, tighter CORS allowlist/regex, security headers, validation/error sanitization, API rate limit bucket, websocket message rate limit.
- AI reliability: configurable bounded provider timeout/retry/total timeout, malformed/timeout fallback to deterministic brief, request timing/attempt tracing in orchestration logs/result.
- DB reliability: SQLAlchemy pool/pre-ping/recycle settings, SQLite busy timeout, session rollback/close lifecycle; isolated SQLite backup/restore drill PASS.
- Frontend/3D performance: Vite manual chunks and lazy-loaded heavy modals/views/landing/3D; build chunk warning removed; Three.js disposal already present and retained.
- Verification: backend compileall, targeted pytest, frontend lint/test/build, npm audit, read-only prod health check.

## Key results
- Backend compileall: PASS.
- Pytest: `tests/test_m12_hardening.py tests/test_m9_platform.py tests/test_m10_closed_testing.py` = 21 passed; `tests/test_m10_payment_security.py tests/test_auth.py tests/test_plans.py tests/test_projects.py` = 20 passed.
- Frontend: lint exit 0 (2 pre-existing FloorPlan2DCanvas set-state-in-effect warnings), tests 41/41 pass, build exit 0.
- Build chunking: main app chunk reduced; separate chunks created (`react-vendor`, `three-vendor`, `icons-vendor`, lazy modal/view chunks). No >500kB warning emitted.
- Dependency audit: `npm audit --json` reports 3 vulnerabilities (dompurify low, source-map-js high, vite high in dev chain) - recorded, not auto-updated to avoid unrelated churn. `pip-audit` module not installed in environment; evidence recorded.
- Backup drill: isolated SQLite backup/copy/restore verified rows restored (`backup_restore_drill.json` PASS).
- Prod health (read-only): `GET https://naksha-ai-usaz.onrender.com/health` returned 200 `{"status":"ok","database":"ok","version":"1.0.0","environment":"development"}`.

## Not verified / limitations
- No production env/secret/deploy/migration/DB mutation performed.
- Vercel M11 deployment mismatch remains unresolved and outside M12 code changes.
- CORS tightened to configured origins + `naksha-ai*.vercel.app`; validate against any required preview domains before deploy.
- Request-size guard uses `Content-Length` header; reverse proxy/body parser limits still recommended in deployment.
- pip-audit unavailable locally; dependency review incomplete for Python without installing audit tool.
- Live provider outage behavior, real device/browser perf, and production DB pool behavior not externally verified.

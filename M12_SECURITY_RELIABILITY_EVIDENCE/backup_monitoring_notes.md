# Backup / Monitoring Notes (M12)

## Monitoring
- `/health` returns app/db status and version; request middleware adds `X-Request-ID` and logs request_id/method/path/status/ms for API paths.
- Validation errors return sanitized 422 payload; unhandled exceptions return sanitized 500 with request_id and server-side log.
- AI orchestration logs provider attempt failures and completion with request_id/source/attempts/elapsed_ms.

## Backup / restore
- Isolated SQLite drill executed locally: create DB, insert row, copy backup, restore backup to new DB, verify row. Result PASS (`backup_restore_drill.json`).
- Production backup/restore was NOT executed. Recommended before deploy: provider-managed automated backups, PITR if Postgres, periodic restore drill to isolated staging DB, verify migrations/app compatibility, and document RPO/RTO.

## Operational recommendations
- Enforce body size/rate limits at ingress/proxy as defense in depth.
- Keep secrets/env out of repo; rotate default SECRET_KEY in production.
- Run dependency audits in CI (`pip-audit`, `npm audit`) and patch with regression tests.
- Add alerting on /health degradation, 5xx rate, auth rate-limit spikes, AI fallback rate, DB pool exhaustion.

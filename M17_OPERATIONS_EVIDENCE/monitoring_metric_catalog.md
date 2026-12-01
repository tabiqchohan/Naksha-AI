# M17 Monitoring Metric Catalog

- Implementation: `backend/app/services/operational_monitoring.py`
- Exposure: in-process snapshot via `snapshot()` and admin-only `GET /api/v1/admin/operations/dashboard`
- Export status: **NOT VERIFIED** - no external metrics exporter or monitoring provider is configured
- Safety: only allowlisted labels are retained; emails, tokens, user/project identifiers, prompts, content, addresses and payloads are dropped before storage.

## 1. Metric Rules

- Counters are cumulative for the process lifetime and reset on process restart.
- Gauges represent the latest observed value.
- Labeled counters are stored in addition to the unlabeled total.
- `generation_success_total` is incremented only after a successful generation response is prepared.
- Failed generation is never counted as success.
- Retries can be deduplicated with a TTL key where the caller supplies a stable event key.
- `business_generation_success_total` is an alias event for business reporting; reports must use either it or `generation_success_total`, not both.

## 2. Catalog

| Metric | Area | Description | Calculation |
|---|---|---|---|
| `api_requests_total` | Availability | All API requests observed by middleware | Increment once per completed HTTP request |
| `api_5xx_total` | Backend | Responses with HTTP 500-599 | Increment once per 5xx response |
| `api_4xx_total` | Backend | Responses with HTTP 400-499 | Increment once per 4xx response |
| `api_latency_ms_sum` | Backend | Sum of request durations | Add elapsed milliseconds per completed request |
| `api_latency_ms_count` | Backend | Count of timed requests | Increment once per completed timed request |
| `health_checks_total` | Availability | `/health` checks | Increment once per health call |
| `health_db_failures_total` | Database | Health checks where DB probe failed | Increment once when `SELECT 1` fails |
| `database_up` | Database | Latest DB probe result | Gauge: 1 on success, 0 on failure |
| `generation_attempts_total` | Generation | Attempted generation requests, including retries | Increment before generation work begins |
| `generation_success_total` | Generation | Requests that returned a completed plan | Increment only after successful response preparation |
| `generation_failures_total` | Generation | Requests that did not complete successfully | Increment per failure with sanitized reason; never success |
| `validation_failures_total` | Geometry | Geometry, plan or CBM validation rejections | Increment per rejection by category |
| `export_failures_total` | Generation | PDF/DXF/export failures | Increment per failed export by export type and reason |
| `credit_reservations_total` | Credits | Credit reservation outcomes | Increment per result with status and operation |
| `credit_reservation_failures_total` | Credits | Rejected credit reservations | Increment per rejection by sanitized reason |
| `credit_commits_total` | Credits | Reservations committed to completed usage | Increment per successful commit |
| `credit_commit_skipped_total` | Credits | Commit attempts that could not transition | Increment for missing or non-reserved usage |
| `credit_releases_total` | Credits | Reservations released/refunded | Increment per release by reason |
| `credit_release_skipped_total` | Credits | Release attempts that could not transition | Increment for missing or non-reserved usage |
| `credit_inconsistencies_total` | Credits | Accounting inconsistencies requiring investigation | Increment on missing/contradictory usage or ledger records |
| `payment_webhook_attempts_total` | Payments | Payment webhook invocations | Increment before provider verification |
| `payment_webhook_success_total` | Payments | Webhooks processed successfully | Increment when `processed=true` |
| `payment_webhook_failures_total` | Payments | Rejected/not-processed webhooks | Increment per failure by sanitized reason |
| `payment_webhook_duplicates_total` | Payments | Duplicate webhook events | Increment per duplicate; not a new success |
| `websocket_connections_total` | WebSocket | Authenticated collaboration connections | Increment after auth and project authorization |
| `websocket_auth_failures_total` | WebSocket | WebSocket auth/authorization failures | Increment per rejected connection by reason |
| `websocket_errors_total` | WebSocket | Unexpected collaboration WebSocket errors | Increment outside normal disconnect |
| `business_signups_total` | Business | Successfully registered accounts | Increment after new user commit |
| `business_generation_success_total` | Business | Successful generation for business reporting | Same event as `generation_success_total`; do not double-count |
| `support_unresolved_issues` | Support | Open unresolved support issues | Gauge from support tooling; NOT VERIFIED until a channel exists |
| `backup_last_success_timestamp` | Database | Unix timestamp of latest verified successful backup | Gauge set only from reproducible backup evidence |
| `backup_failures_total` | Database | Failed backup jobs or verification checks | Increment per failed job/check |
| `backup_verified_total` | Database | Backups with reproducible verification evidence | Increment per verified artifact |

## 3. Required Label Policy

### Allowed label keys
`area`, `operation`, `reason`, `status`, `category`, `provider`, `method`, `environment`, `severity`, `event`, `outcome`.

### Rejected label keys
`email`, `password`, `token`, `access_token`, `authorization`, `secret`, `api_key`, `project`, `project_id`, `prompt`, `content`, `payload`, `address`, `ip`, `user_id`, `username`, and any key not present in the allowlist.

### Sanitization
- Label values are converted to text, replaced with `_` for characters outside `A-Za-z0-9_.:-`, trimmed, and limited to 80 characters.
- Empty sanitized values become `unknown`.
- Tests assert that an email, token, project content and user ID are not retained.

## 4. Known Instrumentation Gaps

- The metric store is process-local. Multi-instance aggregation is not implemented.
- Metrics reset on restart and are not persisted.
- `/health` is recorded when called; a separate external uptime probe is not configured.
- Public Render health currently returns `environment":"development"`, so production environment labeling is not trustworthy.
- AI provider call counts, token usage and estimated cost are not part of the current metric store; only generation outcome counters are available.
- Export **success** is not separately counted; only export failures are counted.
- Support backlog gauge is implemented but not populated because no support channel exists.
- Backup success/failure helpers exist but no current production backup job calls them.
- No dashboard UI beyond the admin JSON endpoint; no external monitoring provider is active.

## 5. Access and Safety

- The admin dashboard requires an authenticated admin user.
- Non-admin access returns `403`.
- The dashboard returns `live_monitoring`, `support_operations` and `backup_recovery` as `NOT VERIFIED` so callers cannot mistake the source-level snapshot for a verified live operations system.
- No secret, credential, customer content or project content is exposed by the metric catalog or dashboard.

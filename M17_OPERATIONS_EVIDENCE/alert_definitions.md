# M17 Alert Definitions

- Source of truth: `backend/app/services/operational_monitoring.py::ALERT_RULES`
- Delivery status: **NOT VERIFIED** - alerts are evaluated in-process; no pager, email, Slack, webhook or paid monitoring provider is configured.
- Owner status: role-based placeholders only; actual named assignment is `OWNER ACTION REQUIRED`.
- Verification: evaluator behavior is tested for API 5xx, generation failure, payment failure, database down, missing backup evidence; every rule is structurally checked for owner, runbook, response and escalation.

## 1. Evaluator Semantics

| Mode | Trigger |
|---|---|
| `count` | Triggered when observed >= threshold, except threshold `0` triggers when observed > 0 |
| `ratio` | Triggered when samples >= `min_samples` and numerator/denominator > threshold |
| `average` | Triggered when samples >= `min_samples` and sum/count > threshold |
| `gauge_zero` | Triggered when gauge is present and <= threshold |
| `gauge_above` | Triggered when gauge is present and > threshold |
| `age_hours` | Triggered when `(now - timestamp) / 3600 > threshold`; missing data triggers only when `missing_triggers` is true |

## 2. Alert Rules

| ID | Severity | Metric / Trigger | Owner role | Runbook | Recommended response | Escalation |
|---|---|---|---|---|---|---|
| `database_probe_down` | critical | `database_up` gauge is 0 | Platform On-Call | `database_connection_failure` | Check Render service status, database connectivity, pool and recent errors; preserve logs/request IDs | Escalate to Database/Platform Owner if not recovered within 15 minutes |
| `health_db_failure_streak` | critical | `health_db_failures_total` >= 3 | Platform On-Call | `database_connection_failure` | Confirm database health, inspect pool exhaustion, avoid restarts until data-integrity risk is assessed | Escalate to Database/Platform Owner immediately |
| `api_5xx_rate_high` | critical | `api_5xx_total / api_requests_total` > 5% with >= 20 samples | Platform On-Call | `api_outage` | Correlate request IDs, recent deploys and dependency health; roll back only with owner approval | Escalate to Incident Commander after 15 minutes or confirmed user impact |
| `api_latency_average_high` | warning | `api_latency_ms_sum / api_latency_ms_count` > 2000 ms with >= 20 samples | Platform On-Call | `api_outage` | Check database pool, AI provider latency and host resources before changes | Escalate to Platform Owner if elevated for 30 minutes |
| `generation_failure_rate_high` | critical | `generation_failures_total / generation_attempts_total` > 25% with >= 20 samples | Generation/Quality On-Call | `generation_provider_timeout` | Check AI provider status, validation categories and credit releases; never mark failed generation successful | Escalate to AI/Generation Owner if above threshold for 15 minutes |
| `validation_failure_spike` | warning | `validation_failures_total` >= 20 | Generation/Quality On-Call | `invalid_generated_geometry` | Review validation categories and affected request IDs; preserve sanitized examples without project content | Escalate to Quality Owner if multiple users or a new release is affected |
| `payment_webhook_failure` | critical | `payment_webhook_failures_total` >= 1 | Payments On-Call | `payment_webhook_inconsistency` | Verify signature, transaction reference, amount/currency and idempotency; do not manually credit without ledger review | Escalate to Payments Owner and Finance Owner |
| `credit_reservation_failure` | critical | `credit_reservation_failures_total` >= 3 | Platform On-Call | `stuck_credit_reservation` | Inspect CreditUsage and CreditLedger consistency; verify no negative balances or double refunds | Escalate to Credits/Finance Owner if balances are inconsistent |
| `credit_inconsistency` | critical | `credit_inconsistencies_total` >= 1 | Credits/Finance Owner | `stuck_credit_reservation` | Stop automated remediation and preserve ledger evidence; compensating entries require approval | Escalate immediately to Finance Owner and Platform Owner |
| `websocket_auth_failure_spike` | warning | `websocket_auth_failures_total` >= 10 | Security On-Call | `account_compromise_auth_failure` | Check token misuse, expired sessions or authorization regression; preserve sanitized metadata | Escalate to Security Owner if compromise or coordinated abuse is suspected |
| `support_backlog_high` | warning | `support_unresolved_issues` > 10 | Support Lead | `support_escalation` | Triage unresolved issues by severity and age; confirm channel and SLA status | Escalate to Operations Owner if backlog persists or channel is NOT VERIFIED |
| `backup_evidence_missing_or_stale` | critical | `backup_last_success_timestamp` missing, or age > 25 hours | Data/Platform Owner | `backup_failure` | Confirm provider backup configuration and verified restore evidence; never restore over production | Escalate to Data Owner; mark production recovery NOT VERIFIED until evidence exists |
| `backup_failure` | critical | `backup_failures_total` >= 1 | Data/Platform Owner | `backup_failure` | Inspect provider backup status and preserve failure details; do not attempt destructive restore | Escalate to Data Owner and Platform Owner |

## 3. Alert-to-Runbook Map

| Runbook | Alerts |
|---|---|
| `database_connection_failure` | `database_probe_down`, `health_db_failure_streak` |
| `api_outage` | `api_5xx_rate_high`, `api_latency_average_high` |
| `generation_provider_timeout` | `generation_failure_rate_high` |
| `invalid_generated_geometry` | `validation_failure_spike` |
| `payment_webhook_inconsistency` | `payment_webhook_failure` |
| `stuck_credit_reservation` | `credit_reservation_failure`, `credit_inconsistency` |
| `account_compromise_auth_failure` | `websocket_auth_failure_spike` |
| `support_escalation` | `support_backlog_high` |
| `backup_failure` | `backup_evidence_missing_or_stale`, `backup_failure` |

## 4. Verification Results

| Check | Result |
|---|---|
| Every rule has owner role, runbook, recommended response and escalation | PASS |
| Every severity is `critical` or `warning` | PASS |
| API 5xx ratio triggers above threshold | PASS |
| Generation failure ratio triggers above threshold | PASS |
| Payment webhook failure triggers on first failure | PASS |
| WebSocket failure spike stays clear below threshold | PASS |
| Database probe down triggers | PASS |
| Missing backup evidence triggers `missing_data` | PASS |
| Credit metric helper events are recorded | PASS |
| Live delivery to a monitoring provider | NOT VERIFIED |

## 5. Delivery Configuration Required

Owner must select and configure:
1. Metrics exporter or provider (for example an approved hosted monitoring service).
2. Scrape/push interval and retention.
3. Alert routing destination (email, chat, pager, ticket).
4. Primary and secondary on-call recipients.
5. Escalation timing and incident-commander process.
6. Dashboard access control and data-retention review.

No provider was purchased or activated in M17.

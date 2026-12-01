# M17 Daily and Weekly Operational Review Template

- Purpose: define recurring monitoring responsibilities and review cadence.
- Owner/rota assignment: `OWNER ACTION REQUIRED`.
- No historical metrics, uptime percentages, revenue, customer counts or AI costs were fabricated.

## 1. Data Labeling Rules

Every reported value must be labeled:

| Label | Meaning |
|---|---|
| ACTUAL | Independently measured from a verified production source |
| TEST | Generated in local/test environments only; never production evidence |
| ESTIMATE | Calculated from assumptions or partial data; state method |
| MISSING | Data unavailable or not instrumented |
| NOT VERIFIED | Source-level implementation exists but live behavior was not confirmed |

Do not combine labels in a way that implies verified production performance.

## 2. Daily Checklist

Run once per business day during active operations. Record reviewer and timestamp.

| Check | Source | Action if abnormal |
|---|---|---|
| API health and uptime | External uptime probe + `/health` | Open `api_outage` / `database_connection_failure` runbook |
| HTTP 5xx and latency | Monitoring provider (required) | Triage `api_5xx_rate_high` / latency alert |
| Generation success/failure rate | `generation_*` metrics | Open generation provider runbook; verify credits released |
| Validation failure categories | `validation_failures_total` | Review category spike; preserve sanitized samples |
| Payment webhook failures | `payment_webhook_*` metrics | Open payment runbook; verify no duplicate entitlement |
| Credit reservation/commit/release | `credit_*` metrics | Open credit runbook; check ledger consistency |
| Database health/pool | Provider + `/health` | Escalate on failed probe/pool exhaustion |
| WebSocket auth failures | `websocket_auth_failures_total` | Check token/session anomaly; escalate security if needed |
| Support volume/backlog | Support tool (when configured) | Triage P0/P1; escalate backlog |
| Security alerts | Provider/security tooling | Route to Security On-Call |
| Backup evidence | Provider + `backup_last_success_timestamp` | Escalate missing/stale backup immediately |
| CI/regression status | CI system | Triage failures; do not claim green without evidence |

Daily record:
- Date/time UTC:
- Reviewer role:
- Incidents opened/updated:
- Alerts firing:
- Data gaps:
- Actions assigned:

## 3. Weekly Review Template

### Week of: __________
### Prepared by role: __________
### Data sources verified: __________

#### 1. Previous week's incidents
- Incident IDs, severity, duration, customer impact.
- Root cause status and corrective actions.
- Repeat incidents or open SEV1/SEV2 items.

#### 2. Availability and error trends
- API uptime (ACTUAL/ESTIMATE/MISSING).
- Frontend availability/deployment parity.
- 5xx rate, latency, top failing routes (sanitized).
- Database/probe failures.

#### 3. Generation quality regressions
- Attempts, successes, failures, success rate.
- Validation failure categories.
- Provider timeouts/fallback rate.
- Quality sample results and credit releases.

#### 4. Credits and payment anomalies
- Reservations, commits, releases, skipped transitions, inconsistencies.
- Balances/consumption (aggregate only).
- Payment/webhook failures, duplicates, refunds/chargebacks.
- Closed-testing policy confirmation: paid operations must remain disabled unless explicitly approved.

#### 5. Support issues
- Incoming volume, unresolved backlog, aging, categories.
- First response/resolution times if available.
- Top recurring issues and documentation gaps.
- Channel/SLA verification status.

#### 6. Security alerts
- Auth/WebSocket failure trends.
- Suspected compromise/abuse.
- Access-control regressions and remediation status.

#### 7. Backup verification
- Last success timestamp and artifact ID.
- Retention/PITR status.
- Restore drill result or NOT VERIFIED.
- RPO/RTO status and owner acceptance.

#### 8. CI and regression status
- Latest CI run evidence (remote URL/status).
- Local/full backend/frontend/mobile results.
- Flaky tests, dependency/security audit risk.
- Regression coverage added.

#### 9. Risks and owner decisions
- Open conditions and blockers.
- Decisions needed: staffing, provider, backup, deployment, payment enablement.
- Risk acceptance with owner and expiry.

#### 10. Actions for the following week
- Action, owner role, due date, acceptance evidence.
- Escalations if an alert has no owner.

## 4. Cadence and Responsibilities

| Activity | Frequency | Responsible role | Output |
|---|---|---|---|
| Health/alert triage | Daily / continuous when delivery is configured | Platform On-Call | Incident tickets / daily note |
| Generation quality review | Daily and weekly | Generation/Quality On-Call | Failure/validation review |
| Payment/credit review | Daily and weekly | Payments + Credits/Finance | Ledger reconciliation |
| Security review | Daily alert triage; weekly trend | Security On-Call | Security review note |
| Backup verification | Daily evidence check; periodic drill | Data/Platform Owner | Backup evidence log |
| Support review | Daily triage; weekly trend | Support Lead | Backlog report |
| Business review | Weekly | Operations Owner | Weekly review record |
| Rota review | Monthly and after SEV1/SEV2 | Operations Owner | Updated rota |

## 5. Weekly Closure Criteria

- All SEV1/SEV2 incidents have an owner and next action.
- Any firing alert has an assigned owner and disposition.
- Backup status is explicitly verified or marked NOT VERIFIED.
- CI status is based on actual run evidence, not assumption.
- Missing data is labeled MISSING/NOT VERIFIED, not replaced with estimates.
- Actions for next week have role owners and due dates.
- No fabricated revenue, uptime, user or cost figures are included.

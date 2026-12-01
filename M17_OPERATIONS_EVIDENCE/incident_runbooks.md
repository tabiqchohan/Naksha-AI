# M17 Incident and Support Runbooks

- Status: documented, not operationally exercised in production.
- No production recovery, restore, rollback, data correction or provider change was performed in M17.
- All recovery actions require the authorization named in the ownership matrix.
- Preserve evidence; never copy secrets, tokens, prompts, project content or customer addresses into tickets or monitoring.

## 1. API Outage (`api_outage`)

**Detection**
- `api_5xx_rate_high` or `api_latency_average_high`.
- External uptime probe, user reports, or Render service alert.

**Initial triage**
1. Confirm scope: all endpoints or specific routes.
2. Check `/health` for status and database result.
3. Identify start time, recent deploy/config change and request IDs.
4. Assign severity and Incident Commander for SEV1/SEV2.

**Safe diagnostics**
- Review sanitized request logs, status codes, latency and dependency health.
- Check Render service state, database connectivity and connection pool.
- Check AI provider status only if generation routes are implicated.
- Do not dump request bodies, prompts or credentials.

**Containment**
- Stop nonessential changes; preserve logs.
- If a recent release is suspected, prepare a rollback proposal and obtain owner approval.
- If abuse/traffic is suspected, use existing rate limits; do not weaken them.

**Recovery**
- Apply the approved fix or rollback.
- Verify `/health`, 5xx rate, latency and representative user paths.
- Confirm alerts clear and no new error pattern appears.

**Customer communication**
- State affected capability, start time, current status and next update time.
- Do not claim root cause before verification.
- For security-related outages, coordinate wording with Security Owner.

**Evidence**
- Timeline, health responses, 5xx/latency snapshots, request IDs, deploy SHA, actions and approvals.

**Escalation/closure**
- Escalate after 15 minutes without mitigation or on confirmed broad impact.
- Close when service is stable, alerts are clear and follow-up actions are assigned.

## 2. Generation Provider Timeout or Outage (`generation_provider_timeout`)

**Detection**
- `generation_failure_rate_high`.
- Provider timeout/error logs, fallback warnings, user reports.

**Initial triage**
1. Confirm whether failures are provider-specific or all generation.
2. Check attempt/success/failure counts and validation categories.
3. Check credit releases/refunds for failed generations.
4. Identify whether fallback succeeded without presenting a failed generation as successful.

**Safe diagnostics**
- Review sanitized provider, attempt, elapsed-time and reason labels.
- Check provider status page and configured timeout/retry settings.
- Do not log prompts, model output containing user content, or API keys.

**Containment**
- Prefer existing deterministic fallback; do not fabricate successful output.
- If a provider is unhealthy, prepare a provider-chain change proposal and obtain owner approval.
- Preserve failed request IDs and credit evidence.

**Recovery**
- Restore provider availability or apply approved fallback configuration.
- Verify success rate, fallback rate, validation failures and credit reconciliation.
- Sample successful plans for quality regression.

**Customer communication**
- State that generation is delayed/degraded and whether retry is safe.
- Explain credit handling if failures occurred.
- Do not promise a recovery time without owner confirmation.

**Evidence**
- Provider/attempt counts, failure reasons, fallback rate, credit releases, affected request IDs, quality sample.

**Escalation/closure**
- Escalate if failure rate remains above 25% for 15 minutes or quality is severely degraded.
- Close when success rate is back within threshold, credits reconcile and regression tests pass.

## 3. Invalid or Degraded Generated Geometry (`invalid_generated_geometry`)

**Detection**
- `validation_failure_spike`; geometry/CBM validation rejection logs; user reports of unusable plans.

**Initial triage**
1. Identify validation category: geometry constraint, AI orchestration, CBM or plan validation.
2. Determine whether failures cluster by release, provider, plot type or jurisdiction.
3. Confirm failed generation was not counted as success and credits were released.

**Safe diagnostics**
- Review sanitized category counts and request IDs.
- Reproduce with non-sensitive synthetic inputs in a local/isolated environment.
- Do not copy customer prompts or project content into shared channels.

**Containment**
- If severe and release-related, prepare rollback/disable proposal for owner approval.
- Preserve validation payloads in a restricted location if needed, with sensitive data removed.
- Consider a user-facing warning only with owner approval.

**Recovery**
- Fix validation or generation logic; add regression test.
- Verify representative supported cases and credit handling.
- Re-run generation, geometry, CBM and export regression suites.

**Customer communication**
- Acknowledge affected projects/exports; provide safe retry or support path.
- Do not claim compliance/approval or guaranteed correctness.

**Evidence**
- Validation category counts, synthetic reproduction, release SHA, affected plan IDs in restricted storage, test results.

**Escalation/closure**
- Escalate if multiple users or a new release is affected.
- Close when validation failures return to baseline and regression coverage is added.

## 4. Failed or Stuck Credit Reservation (`stuck_credit_reservation`)

**Detection**
- `credit_reservation_failure`, `credit_inconsistency`, skipped commit/release, negative/duplicate balance reports.

**Initial triage**
1. Identify operation, user/account reference (restricted), reservation state and timestamps.
2. Compare CreditUsage and CreditLedger records.
3. Check whether generation succeeded, failed or was retried.
4. Determine financial/user impact and whether multiple accounts are affected.

**Safe diagnostics**
- Read-only database/ledger queries in an approved environment.
- Do not edit balances directly.
- Do not expose account identity in monitoring labels.

**Containment**
- Stop automated remediation if inconsistency is suspected.
- Preserve ledger and usage evidence.
- Prevent duplicate refunds/commits; document any manual workaround before execution.

**Recovery**
- Use an approved compensating entry or state transition.
- Verify balance before/after and ledger reconciliation.
- Re-test reservation, commit, release and retry/idempotency behavior.

**Customer communication**
- Confirm the credit status and correction only after ledger verification.
- Provide support reference; do not disclose other users or internal ledger details.

**Evidence**
- Usage/ledger snapshots, operation/request IDs, balance reconciliation, approval, compensating-entry reference.

**Escalation/closure**
- Escalate immediately for balance corruption, negative balance, double refund or multiple users.
- Close when ledger reconciles, user balance is correct and monitoring shows no recurrence.

## 5. Duplicate or Inconsistent Payment Webhook (`payment_webhook_inconsistency`)

**Detection**
- `payment_webhook_failure`; duplicate events; provider callback mismatch; user entitlement report.

**Initial triage**
1. Identify provider and event/transaction reference.
2. Verify signature/configuration status without exposing secrets.
3. Check amount, currency, owner mapping, idempotency and current entitlement/ledger.
4. Determine whether paid operations are enabled; closed testing must keep them disabled.

**Safe diagnostics**
- Use provider dashboard/read-only API where authorized.
- Compare stored event, transaction and ledger records.
- Do not manually mark paid or grant credits before verification.

**Containment**
- Preserve webhook payload in restricted storage with secrets redacted.
- Stop retries that could duplicate entitlement.
- If exploitation is suspected, escalate to Security and Payments Owner.

**Recovery**
- Replay or correct through the approved provider/ledger process.
- Verify exactly-once entitlement and ledger entry.
- Confirm duplicate event is recorded without new success.

**Customer communication**
- State payment status only after provider and ledger confirmation.
- Provide support reference; do not promise refund timing without provider evidence.

**Evidence**
- Provider event ID, signature result, transaction reference, amount/currency, idempotency outcome, ledger reconciliation, approvals.

**Escalation/closure**
- Escalate any fund/entitlement mismatch immediately to Payments and Finance Owners.
- Close when provider and ledger agree, duplicate protection is verified and customer status is correct.

## 6. Database Connection Failure (`database_connection_failure`)

**Detection**
- `database_probe_down`, `health_db_failure_streak`, connection/pool errors, elevated 5xx.

**Initial triage**
1. Confirm whether the failure is application, pool, network or provider.
2. Check Render/Neon service status and connection limits.
3. Identify start time, affected instances and recent changes.
4. Assess data-integrity risk before restarting anything.

**Safe diagnostics**
- Read-only health checks, pool metrics and sanitized logs.
- Avoid repeated connection storms.
- Do not run migrations or modify production data without separate approval.

**Containment**
- Preserve logs and request IDs.
- Follow owner-approved platform recovery procedure; do not improvise destructive actions.
- If data integrity is suspected, freeze write-heavy operations through an approved mechanism.

**Recovery**
- Restore connectivity/pool configuration per owner approval.
- Verify `/health`, database probe, representative reads/writes and error rate.
- Confirm backup status and data-integrity checks.

**Customer communication**
- State service impact and whether data is safe only if verified.
- Provide update cadence; do not speculate about data loss.

**Evidence**
- Health/database probe results, provider status, pool state, error logs, timeline, recovery approval, integrity checks.

**Escalation/closure**
- Escalate immediately to Data/Platform Owner for SEV1 or data-integrity risk.
- Close when connectivity is stable, integrity checks pass and backup status is confirmed.

## 7. Suspected Account Compromise or Authorization Failure (`account_compromise_auth_failure`)

**Detection**
- `websocket_auth_failure_spike`; auth anomaly reports; unexpected access errors; security alert.

**Initial triage**
1. Determine whether failures indicate expired tokens, a regression or abuse.
2. Identify affected accounts/sessions through restricted records.
3. Check authorization boundaries and recent auth changes.
4. Assign Security On-Call and Incident Commander for suspected compromise.

**Safe diagnostics**
- Review sanitized auth failure patterns and request metadata.
- Use read-only session/token metadata; never copy full tokens or passwords.
- Do not test other users' accounts without authorization.

**Containment**
- Follow owner-approved session revocation/credential rotation procedure.
- Preserve evidence before deleting sessions or logs.
- Block abusive patterns through approved controls; avoid broad lockouts without approval.

**Recovery**
- Fix authorization defect or complete credential/session remediation.
- Verify legitimate users can authenticate and access only their resources.
- Monitor auth failures and access anomalies after recovery.

**Customer communication**
- Coordinate with Security Owner; state required user action only after verification.
- Avoid exposing attack details or other users' data.

**Evidence**
- Sanitized failure counts, affected account references in restricted storage, timeline, containment actions, approvals, post-recovery monitoring.

**Escalation/closure**
- Escalate immediately for suspected compromise or cross-account access.
- Close when containment is confirmed, root cause addressed and monitoring is normal.

## 8. Backup Failure (`backup_failure`)

**Detection**
- `backup_evidence_missing_or_stale`, `backup_failure`, provider backup alert, failed restore drill.

**Initial triage**
1. Identify database provider, branch, backup type and last known success.
2. Determine whether failure is job, retention, access, storage or verification.
3. Assess RPO exposure and whether production writes should be paused; pause only with owner approval.

**Safe diagnostics**
- Read-only provider backup status and retention metadata.
- Do not delete snapshots or restore over production.
- Do not expose connection strings.

**Containment**
- Preserve failure evidence and provider incident details.
- Prepare an isolated restore plan using a non-production target.
- Escalate to Data Owner immediately.

**Recovery**
- Restore provider backup capability or approved retention configuration.
- Perform an isolated restore drill and data-integrity verification.
- Record RPO/RTO evidence and obtain owner acceptance.

**Customer communication**
- Do not claim backups are safe until verified.
- If data risk exists, coordinate disclosure with Operations Owner.

**Evidence**
- Backup job/provider status, last success, retention/PITR settings, isolated restore result, integrity checks, RPO/RTO, approvals.

**Escalation/closure**
- Escalate immediately; production recoverability remains NOT VERIFIED until reproducible evidence exists.
- Close only when verified backup/restore evidence is logged and accepted.

## 9. Customer-Reported Project or Export Issue (`support_escalation` for customer escalation)

**Detection**
- Support intake, user report, export failure metric, project load/save report.

**Initial triage**
1. Collect non-sensitive report fields: summary, steps, expected/actual, device/browser/app version, project/export reference, timestamp.
2. Confirm whether issue is isolated or widespread.
3. Classify as bug, usage issue, data issue, payment/credit issue or security issue.
4. Assign severity and route to functional owner.

**Safe diagnostics**
- Reproduce with user-authorized project context in a restricted environment.
- Do not request passwords, tokens or unnecessary personal data.
- Do not attach project content to public tickets.

**Containment**
- Provide safe workaround if verified.
- Preserve project/export evidence in restricted storage.
- For data loss/corruption, stop destructive actions and escalate.

**Recovery**
- Apply approved fix or data correction process.
- Verify export/project behavior with the reporter.
- Update regression tests if a defect is confirmed.

**Customer communication**
- Acknowledge receipt, set expectation based on approved SLA, provide reference.
- Do not claim resolution before verification.

**Evidence**
- Ticket ID, sanitized reproduction, affected project/export reference, fix/PR reference (when approved), customer confirmation.

**Escalation/closure**
- Escalate widespread/SEV1 issues or suspected data/security impact.
- Close when the customer confirms resolution or an approved workaround/decision is recorded.

## 10. Regression After Release (`api_outage`/quality runbook as applicable)

**Detection**
- CI/test failure, post-release error-rate increase, generation/validation regression, user report.

**Initial triage**
1. Identify release SHA, deploy time and affected paths.
2. Compare symptoms with prior release and test coverage.
3. Determine whether rollback, hotfix or forward-fix is appropriate.
4. Assign Incident Commander and functional owner.

**Safe diagnostics**
- Run local targeted tests and inspect CI logs (do not claim remote CI without evidence).
- Review sanitized production metrics/logs.
- Reproduce in isolated environment.

**Containment**
- Prepare rollback proposal; obtain owner approval before deployment.
- Preserve release artifacts and incident evidence.
- Avoid broad refactors during incident response.

**Recovery**
- Deploy approved rollback/hotfix through normal owner-authorized process.
- Verify critical generation, credits, auth, CBM and export paths.
- Add/repair regression coverage.

**Customer communication**
- State impact and remediation status; provide next update time.
- Avoid blaming providers/users without evidence.

**Evidence**
- Release SHA, failing tests, production symptoms, decision/approval, recovery verification, regression additions.

**Escalation/closure**
- Escalate SEV1/SEV2 immediately.
- Close when critical paths pass, production metrics normalize and follow-up actions are assigned.

## 11. Support Backlog Escalation (`support_escalation`)

**Detection**
- `support_backlog_high`; unresolved ticket age/volume; repeated customer issues.

**Initial triage**
1. Confirm support channel is verified; if not, mark operations NOT VERIFIED.
2. Segment tickets by severity, age, product area and duplication.
3. Identify safety, payment, data or security issues requiring immediate escalation.

**Safe diagnostics**
- Review ticket metadata without exposing personal data in broad channels.
- Check whether backlog is caused by an incident, documentation gap or staffing gap.

**Containment**
- Publish approved acknowledgement/status messaging if channel is operational.
- Prioritize SEV1/SEV2 and payment/data/security issues.
- Avoid promising fixes without owner confirmation.

**Recovery**
- Assign owners and target dates.
- Add FAQ/known-issue guidance where appropriate.
- Verify backlog trend and customer follow-up.

**Customer communication**
- Use approved channel and SLA; do not invent response guarantees.
- Provide specific reference and next update expectation.

**Evidence**
- Backlog counts/ages, categories, assignments, customer communications, closure confirmations.

**Escalation/closure**
- Escalate if backlog persists, channel is unverified or safety/payment/data/security issues appear.
- Close when backlog returns below threshold and unresolved high-severity items are assigned.

## 12. Runbook Review Status

| Runbook | Documented | Operationally exercised |
|---|---:|---:|
| API outage | Yes | No |
| Generation provider timeout/outage | Yes | No |
| Invalid/degraded geometry | Yes | No |
| Stuck credit reservation | Yes | No |
| Payment webhook inconsistency | Yes | No |
| Database connection failure | Yes | No |
| Account compromise/auth failure | Yes | No |
| Backup failure | Yes | No |
| Customer project/export issue | Yes | No |
| Regression after release | Yes | No |
| Support backlog escalation | Yes | No |

Operational exercise requires owner-approved staffing, credentials and a safe non-production environment.

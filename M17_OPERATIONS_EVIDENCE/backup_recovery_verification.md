# M17 Backup and Recovery Verification

- Verdict: **NOT VERIFIED** for current production PostgreSQL recoverability.
- No production backup, restore, PITR, migration or data modification was performed in M17.
- Historical M12 isolated SQLite evidence is preserved but is not proof of current production PostgreSQL recovery.

## 1. Backup Source and Ownership

| Item | Current evidence | Status |
|---|---|---|
| Production database target | Neon production branch configured through `DATABASE_URL` per existing reports; value not read/exposed | NOT INDEPENDENTLY VERIFIED in M17 |
| Database provider | Neon/PostgreSQL per M14 and Neon migration report | Historical claim |
| Backup source ownership | Data/Platform Owner role | OWNER ACTION REQUIRED |
| Render service data | SQLite fallback exists if `DATABASE_URL` absent; production DB parity risk from M14 | NOT VERIFIED |
| Backup artifacts | No current provider artifact available in this workspace | NOT VERIFIED |
| Access | No production backup/provider credentials used | NOT VERIFIED |

## 2. Configuration Status

| Requirement | Current status |
|---|---|
| Automated backup enabled | NOT VERIFIED |
| Backup frequency | NOT VERIFIED |
| Retention policy | NOT VERIFIED |
| PITR / point-in-time recovery | NOT VERIFIED |
| Cross-region or secondary copy | NOT VERIFIED |
| Backup encryption/access control | NOT VERIFIED |
| Backup success/failure alerting | NOT VERIFIED |
| Provider snapshot evidence | Claim only; no reproducible artifact |
| Restore target/environment | Not established for current production DB |
| RPO | Not approved or verified |
| RTO | Not approved or verified |

## 3. Historical M12 Evidence

File: `M12_SECURITY_RELIABILITY_EVIDENCE/backup_restore_drill.json`

- Timestamp: `2026-11-29T19:16:21.638423Z`
- Source: local SQLite `source.db`
- Backup: `source.db.bak`
- Restored: `restored.db`
- Verification: restored row `Alpha`
- Result: **PASS** for the isolated SQLite drill

Limitations:
- It proves a local SQLite copy/restore procedure, not Neon/PostgreSQL backup recoverability.
- It does not prove current production retention, PITR, encryption, access control or RPO/RTO.
- `M12_SECURITY_RELIABILITY_EVIDENCE/backup_monitoring_notes.md` explicitly states production backup/restore was NOT executed.

## 4. Neon Backup/Migration Report

`NAKSHA_AI_NEON_DATABASE_BACKUP_MIGRATION_REPORT.md` claims:
- Neon production branch snapshot was created before migration.
- Alembic was stamped to `0004_m3_subscription_rollover`.
- No data loss was observed.

M17 assessment:
- The report is historical documentation, not a reproducible backup artifact.
- No snapshot ID, restore test, checksum, table-count comparison or isolated restore result was available.
- Production DB migration/revision state remains NOT VERIFIED per M14.
- The claim must not be treated as current backup/recovery proof.

## 5. Proposed RPO/RTO Targets

These are proposed business targets only and require owner approval:

| Scenario | Proposed RPO | Proposed RTO | Required evidence |
|---|---:|---:|---|
| Database corruption/loss | <= 15 minutes if PITR available; otherwise <= 24 hours | <= 4 hours | Provider PITR/backup proof and isolated restore |
| Accidental deletion | <= 15 minutes if PITR available | <= 4 hours | PITR restore + integrity check |
| Provider outage | Provider-dependent | <= 8 hours | Provider SLA and failover plan |
| Full environment rebuild | Last verified backup | <= 1 business day | Rebuild/restore runbook and drill |

Do not publish these as achieved SLAs until verified.

## 6. Restore Prerequisites

- Written owner approval for a restore drill.
- Isolated non-production database target; never restore over production.
- Confirmed backup/snapshot identifier and timestamp.
- Verified application/migration compatibility for the target revision.
- Restricted credentials with least privilege.
- Snapshot of current state before any production-affecting action.
- Named incident/change owner and rollback/abort criteria.
- Secure evidence storage for results.

## 7. Isolated Restore Verification Procedure (Proposed)

1. Select a provider backup/snapshot and record ID, timestamp and size.
2. Provision an isolated PostgreSQL database with no production traffic.
3. Restore the snapshot to the isolated target.
4. Run schema/revision check and compare expected tables/constraints.
5. Run row-count and key-integrity checks against approved reference queries.
6. Verify representative application reads and a synthetic write/rollback.
7. Confirm no production connection string or credential was used.
8. Record elapsed time, data loss window and integrity result.
9. Destroy the isolated restore target after evidence capture, per owner policy.
10. Update RPO/RTO and close the verification action.

## 8. Data-Integrity Checks After Restore

- Migration revision matches expected application compatibility.
- Required tables (`users`, `projects`, `plan_catalog`, `subscriptions`, `invoices`, `credit_ledger`, `credit_usages`, `transactions`) exist.
- Primary/foreign keys and critical uniqueness constraints exist.
- Representative row counts are within expected bounds.
- No duplicate/orphan ledger or usage records in sampled checks.
- Application health and read paths succeed against the isolated target.
- Sensitive data remains access-controlled; no data is copied to reports.

## 9. Recovery Approval and Safety

- No destructive backup/restore operation is permitted without explicit owner approval.
- Production restore requires Incident Commander/Data Owner approval and a verified isolated drill.
- Any potential data loss requires customer/legal communication coordinated by Operations Owner.
- Do not delete old snapshots until retention policy is approved.
- Do not use production as the first restore test target.

## 10. Current Alerting Hooks

- `backup_last_success_timestamp` gauge exists.
- `backup_failures_total` counter exists.
- `backup_verified_total` counter exists.
- `backup_evidence_missing_or_stale` triggers when the success timestamp is missing or older than 25 hours.
- No current backup job/provider is wired to these helpers; therefore the alert fires as `missing_data`, correctly indicating that backup evidence is absent.

## 11. Owner Actions

1. Confirm Neon production branch, backup schedule, retention and PITR.
2. Provide read-only evidence of the latest successful backup/snapshot.
3. Approve RPO/RTO targets.
4. Authorize an isolated restore drill and target.
5. Record reproducible restore/integrity evidence.
6. Wire backup job success/failure to the metric helpers and alert delivery.
7. Assign Data/Platform Owner and backup on-call coverage.
8. Keep production recovery status **NOT VERIFIED** until steps 1-6 are complete.

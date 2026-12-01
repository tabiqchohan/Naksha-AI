# M17 Owner Actions Required

These actions are required to close M17 conditions. None were performed in M17 because they require owner credentials, staffing, approvals or production access.

## Priority 1 - Operational Safety

| # | Action | Why | Acceptance evidence |
|---|---|---|---|
| 1 | Assign named incident owners and backup/on-call rota for Platform, Generation/Quality, Payments, Credits/Finance, Security, Data, Support, Incident Commander | M17 has role-based placeholders only | Private rota with coverage hours, escalation contacts and review date |
| 2 | Select/configure monitoring provider and alert delivery | In-process metrics have no live delivery | Provider dashboard, scrape/push config, test alert received, retention/access policy |
| 3 | Verify production backup configuration, retention and PITR; authorize isolated restore drill | Current production PostgreSQL recoverability NOT VERIFIED | Provider evidence, isolated restore result, integrity checks, RPO/RTO approved |
| 4 | Assign support channel, Support Lead, SLA and escalation process | Support operations NOT VERIFIED | Configured channel, published contact path, test request, approved SLA |
| 5 | Confirm production environment parity and deploy latest approved artifacts | Render health reports `development`; Vercel serves stale bundle | Verified Render env, Vercel project/deployment SHA, latest bundle and health evidence |
| 6 | Review and approve alert thresholds and severities | Thresholds are initial defaults | Signed/recorded approval and any tuned values |

## Priority 2 - Verification and Reliability

| # | Action | Why | Acceptance evidence |
|---|---|---|---|
| 7 | Run remote CI and record current status | Remote CI NOT VERIFIED | GitHub Actions run URL/status for current branch/commit |
| 8 | Reduce/triage frontend lint warnings and Flutter info issue | Known warnings/info remain | Lint/analyze output clean or approved disposition |
| 9 | Run approved dependency/security audits and patch with regression tests | M14 noted npm audit gaps and unavailable pip-audit | Audit reports, triage, patched versions/tests or accepted risk |
| 10 | Verify M16 analytics provider ingestion | Live analytics/funnel NOT VERIFIED | Provider event receipt and funnel dashboard evidence |
| 11 | Add an external uptime probe for API and frontend | Current availability evidence is manual/read-only | Uptime provider configuration and test alert |
| 12 | Define AI cost/token usage source | AI cost per user not measurable | Approved cost data source and formula |

## Priority 3 - Business and Payment Operations

| # | Action | Why | Acceptance evidence |
|---|---|---|---|
| 13 | Keep `SUBSCRIPTIONS_ENABLED=false` and paid purchases disabled during closed testing | M10 policy | Config evidence and UI/API behavior check |
| 14 | If paid operations are later approved, verify Stripe/JazzCash/Easypaisa live/sandbox flows, webhooks, refunds and chargebacks | Live payments NOT VERIFIED | Provider evidence, transaction/ledger reconciliation, rollback plan |
| 15 | Approve RPO/RTO and customer communication templates | Backup and support conditions unresolved | Approved targets and templates |
| 16 | Complete independent legal review of M15 policy drafts | Legal review pending | Counsel sign-off or documented risk acceptance |
| 17 | Decide whether to enable/plan any paid monitoring service | M17 did not purchase/activate a service | Owner decision and budget approval, if applicable |

## Priority 4 - Documentation and Governance

| # | Action | Why | Acceptance evidence |
|---|---|---|---|
| 18 | Store named contacts/rota outside this repository or in an approved private location | Avoid inventing/exposing personal data | Private operational document reference |
| 19 | Approve metric retention and data-minimization policy | Operational metrics may contain sensitive labels | Approved retention/label policy |
| 20 | Exercise runbooks in a safe non-production environment | Runbooks are documented but not exercised | Drill record, gaps fixed, next review date |
| 21 | Schedule weekly operations review and monthly rota review | M17 defines cadence but no owner executes it | Calendar/invite and first review record |
| 22 | Preserve M0-M17 evidence and obtain separate approval before any commit/push/PR/deploy | M17 stop condition | Owner authorization record |

## Explicit Non-Actions

Until separately authorized, do not:
- Commit, amend, push or create a PR.
- Deploy to Render/Vercel or trigger deploy hooks.
- Change production environment variables, secrets or provider configuration.
- Run production migrations or modify production data.
- Restore over production.
- Purchase monitoring services or activate billing.
- Publish marketing content, run ads, contact customers or spend money.
- Enable paid subscriptions contrary to the M10 closed-testing policy.

## Minimum Closure Set

M17 can move from PASS WITH CONDITIONS to PASS only after:
1. Named ownership/rota exists.
2. Alert delivery is verified.
3. Production backup restore evidence is reproducible.
4. Support channel/SLA is verified.
5. Deployment/environment parity is verified.
6. Remote CI and required regression checks are green.

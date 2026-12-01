# M17 Business Metrics Dictionary

- Purpose: define business metrics and distinguish measured, test, estimated and missing data.
- Current status: definitions and source-level instrumentation exist; no verified live production values were produced in M17.
- No historical/revenue/customer/uptime/AI-cost values were fabricated.

## 1. Data Source Classes

| Source | Class | Notes |
|---|---|---|
| In-process operational monitor | ACTUAL only for the running process | Resets on restart; no external aggregation |
| Admin operations dashboard | ACTUAL for current process/database snapshot | Admin-only; not a historical analytics warehouse |
| Frontend M16 analytics | Source-level instrumentation | Provider ingestion NOT VERIFIED |
| Support tool | NOT VERIFIED | No verified channel |
| Payment provider | NOT VERIFIED / closed testing | Paid operations disabled by policy |
| Neon/Render provider | NOT VERIFIED | No provider access used |

## 2. Metric Definitions

| Metric | Definition / formula | Primary source | Availability |
|---|---|---|---|
| Active users | Unique users with meaningful activity in period | Analytics/DB query | NOT VERIFIED live |
| New signups | Count of successfully committed new accounts | `business_signups_total`; user table | Metric implemented; production value not exported |
| First successful plan generation | Unique users whose first generation succeeded | M16 `first_plan_generated`; generation counters | Instrumented; live NOT VERIFIED |
| First successful export | Unique users whose first export succeeded | M16 `first_export_completed`; export outcomes | Instrumented; live NOT VERIFIED |
| Generation attempts | Generation endpoint invocations, including retries | `generation_attempts_total` | Implemented |
| Generation successes | Requests returning a completed plan | `generation_success_total` | Implemented |
| Generation failures | Attempts not completing successfully | `generation_failures_total` | Implemented |
| Generation success rate | successes / attempts | Derived | Implemented; live value NOT VERIFIED |
| Generation failure rate | failures / attempts | Derived; alert threshold >25% | Implemented |
| Validation failure count | Geometry/plan/CBM rejections by category | `validation_failures_total` | Implemented |
| Validation failure rate | validation failures / generation attempts | Derived | Implemented; define denominator carefully |
| Credit consumption | Credits committed for completed usage | `credit_commits_total`; ledger | Implemented; aggregate ledger report NOT VERIFIED |
| Credit reservations | Credits reserved before work | `credit_reservations_total` | Implemented |
| Credit releases/refunds | Reserved credits returned on failure | `credit_releases_total` | Implemented |
| Remaining credit balances | Sum of available balances | DB ledger query | NOT VERIFIED live |
| Payment failures | Failed/rejected webhook events | `payment_webhook_failures_total` | Implemented; live transactions NOT VERIFIED |
| Payment success | Processed webhooks | `payment_webhook_success_total` | Implemented; live NOT VERIFIED |
| Payment duplicates | Provider events recognized as duplicate | `payment_webhook_duplicates_total` | Implemented |
| Subscription renewals | Successful renewal events | Provider/billing source | NOT APPLICABLE/disabled during closed testing; NOT VERIFIED |
| MRR | Normalized monthly recurring revenue | Billing/provider | NOT MEASURED; paid operations disabled |
| ARR | MRR x 12 | Billing/provider | NOT MEASURED |
| Paid conversion | Paid users / eligible users | Billing + user data | NOT MEASURED; paid disabled |
| Churn | Lost paid subscribers / starting subscribers | Billing | NOT MEASURED |
| Refund rate | Refunds / paid transactions | Billing/provider | NOT MEASURED |
| Chargebacks | Provider chargeback events | Provider | NOT MEASURED |
| AI provider errors | Provider failure attempts | Logs/metrics | Partially source-level; production aggregation NOT VERIFIED |
| AI cost per user | Provider cost / active users | Provider billing + usage | NOT VERIFIED; no reliable cost data |
| Gross margin | (Revenue - cost) / revenue | Finance | NOT MEASURED |
| Support volume | New tickets in period | Support tool | NOT VERIFIED |
| Unresolved support issues | Open tickets excluding resolved/closed | `support_unresolved_issues` gauge | Implemented; not populated |
| Availability | Successful checks / total checks | External uptime provider | NOT VERIFIED; local health only |
| Error rate | 5xx / total API requests | `api_5xx_total / api_requests_total` | Implemented |
| Backup success age | hours since last verified backup | `backup_last_success_timestamp` | Implemented; production evidence MISSING |

## 3. Required Distinctions

- **ACTUAL**: Only when read from a verified production source. State time window and source.
- **TEST**: Local test outputs (for example 219 backend tests or 45 frontend tests) are not business metrics.
- **ESTIMATE**: Any projection/assumption must show formula and uncertainty.
- **MISSING**: If the source is absent, report MISSING rather than zero.
- **NOT VERIFIED**: If code exists but live behavior is unconfirmed, use NOT VERIFIED.

## 4. Closed-Testing Policy Metrics

- `SUBSCRIPTIONS_ENABLED=false` remains the intended closed-testing policy.
- 24 one-time testing credits per eligible account; 8 credits per successful generation/variant.
- No automatic refill or paid purchase during closed testing.
- MRR/ARR/paid conversion/churn/refund metrics are not meaningful while paid operations are disabled.
- Do not infer revenue from credits or test data.
- Do not enable paid operations without separate explicit owner approval and payment/provider verification.

## 5. Reporting Rules

1. Never count failed generation as successful.
2. Do not double-count retries; use dedupe keys where applicable.
3. Use either `generation_success_total` or `business_generation_success_total`, not both.
4. Aggregate labels only; do not include user/project identifiers in reports.
5. State the observation window and timezone.
6. Separate test data from production data.
7. Mark unavailable values MISSING/NOT VERIFIED.
8. Do not use in-process counters as historical totals; they reset on restart.

## 6. Current Actual Availability

| Area | Actual production value available in M17? |
|---|---|
| Signups | No (metric exists; no production export) |
| Active users | No |
| Generation counts/rate | No production export |
| Validation failure counts | No production export |
| Credit consumption/balance | No production aggregate |
| Payment failures/revenue | No live payment verification; paid disabled |
| Support volume | No verified support channel |
| AI cost | No reliable cost data |
| Uptime percentage | No external uptime provider |
| Error rate | Source-level counters only; no production aggregation |
| Backup age | No current backup evidence |

The admin dashboard can display current-process counters and database user totals when running, but that is not a substitute for a production historical analytics/BI system.

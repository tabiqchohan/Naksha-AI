# M16 Analytics Event Specification

## Config (env-driven, no secrets committed)
- `VITE_ANALYTICS_PROVIDER=none|ga4|plausible` (default `none`)
- `VITE_GA_MEASUREMENT_ID`, `VITE_PLAUSIBLE_DOMAIN`, `VITE_ANALYTICS_DEBUG`

Default is safe no-op. No credentials invented.

## Required funnel events
| Event | Trigger | Success condition | Dedupe | Payload |
|---|---|---|---|---|
| `site_visit` | Landing view shown | page view occurred | once/session | `page`, `source` |
| `signup_completed` | Successful register API response | backend register success | once/session | `method` |
| `first_plan_generated` | Generate handler success after plan applied | generation API success | once/session | `result=success` |
| `first_export_completed` | Export handler success after download | download/export success | once/session | `format`, `result=success` |

## Guardrails
- Sensitive keys stripped (password/token/secret/api key/auth/cookie/email/address/prompt/project/content/floor/cbm).
- Session+localStorage dedupe prevents rerender/retry duplicates.
- Failed generation/export does not emit success events.
- Opening dialogs does not emit success events.
- Consent/privacy: provider disabled by default; owner must configure per legal/privacy requirements before production collection.

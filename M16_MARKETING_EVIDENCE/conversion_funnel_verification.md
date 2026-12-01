# M16 Conversion Funnel Verification

## Local/code verification
- `frontend/src/lib/analytics.js` implements sanitized, deduped event tracking; default provider `none`.
- `frontend/src/lib/analytics.test.js` covers sanitization, dedupe, explicit dedupe keys, no-op provider. Included in `npm test` (45 pass, 0 fail).
- Wiring: `App.jsx` tracks landing visit, successful signup, first successful plan generation, first successful export. `AuthModal.jsx` emits signup callback on successful registration.

## Required funnel status
| Step | Status | Notes |
|---|---|---|
| Website visitors | LOCAL CODE VERIFIED | `site_visit`; live analytics NOT VERIFIED |
| Signups | LOCAL CODE VERIFIED | `signup_completed` on successful register; live NOT VERIFIED |
| First successful plan generation | LOCAL CODE VERIFIED | `first_plan_generated` on success only; live NOT VERIFIED |
| First successful export | LOCAL CODE VERIFIED | `first_export_completed` on success only; live NOT VERIFIED |

## NOT VERIFIED
- Live provider dashboard ingestion (no configured production credentials).
- Real-user journey on deployed latest build (M14 Vercel stale bundle).

# M17 Live Read-Only Checks

- Date: 2026-11-30
- Scope: public health and deployment surface only.
- No credentials or secrets were read/exposed. No configuration changed.

## 1. Render API Health

Earlier check:
- Time: `2026-11-30T18:06:10Z`
- Result: timeout
- Interpretation: transient uncertainty; not used as sole evidence.

Follow-up check:
- Time: `2026-11-30T18:14:15.7148458Z`
- URL: `https://naksha-ai-usaz.onrender.com/health`
- HTTP status: `200`
- Body:

```json
{"status":"ok","database":"ok","version":"1.0.0","environment":"development"}
```

Interpretation:
- API and database probe are reachable.
- Deployed environment reports `development`, so production environment parity is NOT VERIFIED.
- No external uptime monitor or metric ingestion was available.

## 2. Vercel Frontend

- Time: `2026-11-30T18:14:17.7273906Z`
- URL: `https://naksha-ai.vercel.app/`
- HTTP status: `200`
- Title: `nakashaai`
- Script: `/assets/index-CSagP44z.js`
- Style: `/assets/index-Bf8S15C4.css`

Interpretation:
- The production frontend still serves the stale bundle identified in M14/M16.
- Latest local build output differs (`index-Bi1ozfXp.js` / `index-BFlGcATG.css` in the M17 local build).
- Deployment parity and latest M11/M16/M17 UI are NOT VERIFIED live.

## 3. Not Checked

- No authenticated production API calls.
- No production database queries.
- No payment provider calls.
- No support channel test.
- No monitoring-provider delivery test.
- No remote CI run.
- No deployment, rollback or configuration change.

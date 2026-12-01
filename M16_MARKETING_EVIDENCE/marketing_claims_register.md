# M16 Marketing Claims Register

Date: 2026-11-30. Status reflects repository + local verification + M13/M14 evidence. No claim marked verified-live-production unless explicitly evidenced.

| Proposed claim | Supporting implementation/evidence | Verification status | Allowed marketing wording | Restrictions / disclaimers |
|---|---|---|---|---|
| AI-assisted concept 2D floor plan generation | `frontend/src/App.jsx` generate flow, `frontend/src/services/api.js` `/plans/generate`, M13 benchmark report | VERIFIED (local/code/M13) | "Generate AI-assisted concept 2D floor plans from project requirements." | Not construction-ready; professional review required. |
| 3D preview from canonical model | `Model3DView`, cbm scene tests, M13 supported-case evidence | VERIFIED (local/code) | "Review 3D previews derived from the canonical building model." | Concept visualization only; verify dimensions/constructability. |
| BOQ/cost estimation from project data | `getCbmEstimate`, `downloadCbmEstimate`, M7 modules/tests | VERIFIED (local/code) | "Estimate BOQ/cost from project data for planning workflows." | Estimate only; verify before procurement/construction. |
| Drawing/data exports (PDF/DXF/image/project data) | export handlers in `App.jsx`, `api.js`, M6 libs/tests | VERIFIED (local/code) | "Export drawing/data artifacts for review workflows." | Not permit/construction documents; verify before use. |
| Traceable compliance assistance | `evaluateCbmCompliance`, `ComplianceModal`, M8 tests, M13 supported cases | VERIFIED (local/code, supported cases) | "Run traceable bylaw compliance assistance with status/source labels." | Not official approval; authority/professional verification required. |
| Closed testing: 24 one-time credits, 8 credits/generation/variant, no paid purchases | M10 policy, payments router, legal content, BuyCreditsModal | VERIFIED (policy/code) | "During owner-approved closed testing, eligible accounts receive one-time 24 credits; generation/variant costs 8 credits; paid purchases/subscriptions disabled unless separately enabled and verified." | Do not claim active paid checkout. |
| Live production at naksha-ai.vercel.app has latest M11/M16 UI | M14 forensic: old bundle `index-CSagP44z.js`, title `nakashaai` | NOT VERIFIED / CONTRADICTED | "Production deployment parity is pending verification." | Do not market current Vercel root as verified latest build. |
| User counts, testimonials, ratings, outcomes, partnerships | No evidence | NOT VERIFIED | Do not publish. | Prohibited without owner-provided verified evidence. |

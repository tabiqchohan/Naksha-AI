# M8 Execution Plan — Bylaws & Location Support

## Evidence reviewed
- Authoritative scope: `NAKSHA_AI_MASTER_ROADMAP.md:498-521`.
- Approved roadmap: `NAKSHA_AI_FINAL_IMPLEMENTATION_ROADMAP_DRAFT.md:116-125`.
- Current authorization: `prompts/prompts11.md:1-234`.
- M8 extension point: `backend/app/services/bylaws_engine.py:5-185`.
- Existing API: `backend/app/routers/plans.py:496-522`.
- Legacy CBM/geometry compatibility: `backend/app/models/cbm_schemas.py:21-48`, `backend/app/services/constraint_engine.py:22,135-176`, `backend/app/services/geometry_validation.py:53-63`.
- Frontend gap: `frontend/src/App.jsx:147-153,251-270,325-336`, `frontend/src/components/Sidebar.jsx:55,72`, `frontend/src/services/api.js:50-52,174-176`.

## Execution steps
1. Create one authoritative `DEFAULT_SETBACKS` source in `backend/app/bylaws_config.py`; make CBM defaults, deterministic geometry constraints, geometry validation fallbacks, and M8 rule configuration read from it. Preserve M2/M6/M7 geometry values.
2. Add provenance-aware rule models and jurisdiction/rule records in `backend/app/models/bylaw_schemas.py` and `backend/app/bylaws_config.py`. Mark all inherited concept rules as `user_configured_provisional` with no invented official source, URL, or effective date.
3. Extend `BylawsEngine` with deterministic CBM checks for setbacks, coverage, FAR, height, storeys, parking, ventilation, and safety; explicit unsupported/missing-input `NOT_EVALUATED` outcomes; and no fallback to another jurisdiction.
4. Preserve legacy `evaluate()`/`BylawsReport` consumers while enriching `/plans/cbm-compliance` and `/plans/bylaws/packs`.
5. Add web API helper, pure frontend compliance normalizer, tests, sidebar summary, and modal view with explicit disclaimer. Do not mutate the legacy `bylaws_report` shape.
6. Add backend unit/API tests, frontend helper tests, evidence artifacts, and run full backend/frontend/Flutter/lint/build/regression checks.
7. Write `NAKSHA_AI_PHASE8_BYLAWS_FINAL_REPORT.md`, then stop without commit, push, deploy, migration, DB, roadmap, or historical-report changes.

## Risk controls
- No official regulation, source URL, effective date, or approval claim will be invented.
- Unsupported jurisdiction returns `NOT_EVALUATED` with missing-rule identifiers.
- Geometry validation stays separate from legal/bylaw compliance.
- Existing M1–M7 tests and artifacts are not weakened or rewritten.

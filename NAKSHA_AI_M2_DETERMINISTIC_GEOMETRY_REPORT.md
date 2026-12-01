# NAKSHAI M2 Deterministic Geometry Report

## 1. Executive Verdict
PASS.

The 25×45 ft G+1 benchmark and all M2 geometry acceptance criteria are demonstrated by reproducible tests. The full backend suite passes at `108 passed in 39.87s`.

## 2. Implemented Geometry Architecture
- `constraint_engine.py`: bounded `GeometryBrief`, fixed setbacks, buildable-site constraints, explicit `RoomConstraint` catalog, residential/commercial room programs, deterministic stable identifiers, and explicit rejection reasons.
- `layout_optimizer.py`: four bounded candidate strategies, deterministic row/shelf packing, architectural scoring, translation-only repair, and invalid-candidate rejection.
- `geometry_validation.py`: architectural validation facade over the M1 CBM validator; checks containment, non-positive dimensions, wall coverage/shared-wall consistency, stair connectivity and floor alignment, circulation, adjacency, privacy, wet-area grouping, and window/lighting.
- `geometry_engine.py`: single generation pipeline that builds site constraints, builds room constraints, optimizes candidates, creates canonical walls from the legacy-compatible floor-plan shape, rebuilds openings from canonical host walls, validates the CBM, and only then returns generated output.
- `ai_engine.py`: now delegates all generation to `GeometryEngine`; raw-coordinate, percentage-fallback, and LLM generation paths were removed.
- Openings are fitted to actual canonical wall segments before validation, so opening bounds and host-wall ownership are not inferred from stale room-edge offsets.

## 3. Files Created and Modified
Created:
- `backend/app/services/constraint_engine.py`
- `backend/app/services/layout_optimizer.py`
- `backend/app/services/geometry_validation.py`
- `backend/app/services/geometry_engine.py`
- `backend/tests/test_m2_geometry_engine.py`
- `NAKSHA_AI_M2_DETERMINISTIC_GEOMETRY_REPORT.md`

Modified:
- `backend/app/services/ai_engine.py`
- `backend/app/routers/plans.py`
- `backend/app/models/schemas.py`
- `backend/app/services/cbm_adapter.py`
- `backend/app/services/geometry_validator.py`
- `backend/app/models/cbm_schemas.py` remained modified from the prior M1 working tree and was preserved.

`geometry_validator.py` changes were limited to M2 foundation fixes: level-aware wall deduplication and type-specific corridor/bath minimum dimensions.

## 4. Legacy Fallback Paths Replaced
- `AIEngine.generate_floor_plan()` now calls `GeometryEngine.generate_from_request()` only.
- Removed legacy generation helpers from `ai_engine.py`, including rule-based, LLM-based, and layout-repair fallback methods.
- Raw prompt coordinates and percentage instructions are ignored by placement logic; this is asserted by test.
- `GeneratePlanRequest` input fields are bounded for prompt length, plot dimensions, bedrooms, bathrooms, floors, and optional text fields.
- The API returns HTTP 400 with explicit `errors` when deterministic constraints reject a request.

## 5. Benchmark Results: 25×45 ft G+1
Input: plot `25×45 ft`, `5_marla`, `floors=2`, `bedrooms=3`, `bathrooms=2`, `road_facing=east`.

Observed result:
- Validation: valid, `0` errors, score `91.0`.
- Buildable bounds: `(2.5, 5.0, 22.5, 40.0)` with fixed setbacks `front=5`, `rear=5`, `left=2.5`, `right=2.5`.
- Geometry: `13` rooms, `54` walls, `26` openings, `1` stair flight.
- Candidate: `balanced`; rejected candidate count `0`.
- All room polygons are valid, positive-area, and contained in the buildable footprint.
- No same-floor room overlaps were detected.
- All openings fit their canonical host walls and reference valid wall identifiers.
- Ground and first-floor staircase rooms exist; stair flight connects `lvl_0` to `lvl_1`; stair footprints align within `0.05 ft`.
- Shared-wall checks produced no errors.
- Advisory warnings: `3` privacy warnings about stairrooms adjoining public rooms. These are warnings, not geometry failures.

## 6. Test Commands and Actual Results
Run from `backend`:
- `python -m pytest -q tests/test_m2_geometry_engine.py` -> `12 passed in 2.02s`
- `python -m pytest -q` -> `108 passed in 39.87s`
- `python -m compileall -q app tests` -> exit `0`, no output
- `python -m compileall -q app tests` was rerun before final verification with the same successful result.

Run from repository root:
- `git diff --check` -> exit `0`; only LF-to-CRLF working-copy warnings on pre-existing modified files, no whitespace errors.

No repository-supported backend lint command was found in `README.md`; compile and pytest were used as the supported checks.

## 7. Known Limitations and Rejected Constraints
- Candidate packing is deterministic and bounded, but it is not a full architectural design optimizer.
- Advisory architectural warnings (privacy, adjacency, circulation, wet grouping, lighting) do not by themselves make geometry invalid unless they are accompanied by hard geometry failures.
- Bylaw compliance is outside M2 scope and remains deferred to M8.
- Live production verification remains `NOT VERIFIED`; no database, migration, environment, deployment, or external service operation was performed.
- Duplicate/conflicting `0005` migration artifacts remain deferred to M14.
- Impossible footprints, oversized room constraints, invalid polygons, negative/zero dimensions, overlaps, orphaned openings, out-of-wall openings, disconnected stairs, and misaligned stair floors are explicitly rejected with reasons.

## 8. Validation Path Confirmation
Every generation path requires geometry validation:
- API `/api/v1/plans/generate` -> `AIEngine.generate_floor_plan()` -> `GeometryEngine.generate_from_request()` -> `GeometryEngine.generate()` -> `ArchitecturalGeometryValidator.validate()`.
- API `/api/v1/plans/generate-variants` calls `AIEngine.generate_floor_plan()` for each variant and therefore uses the same validated path.
- A test patches `ArchitecturalGeometryValidator.validate` and confirms exactly one validation call for a normal generation request.
- `GeometryEngine.generate()` raises before returning if validation errors exist.

## 9. Git HEAD and Working-Tree Status
- HEAD: `2240d20688c93b7d0c1143f9e091e6c0aeb0320e`
- Branch: `main`
- Working tree: modified/untracked changes remain present; no commit was created.
- Modified tracked backend files: `backend/app/models/cbm_schemas.py`, `backend/app/models/schemas.py`, `backend/app/routers/plans.py`, `backend/app/services/ai_engine.py`, `backend/app/services/cbm_adapter.py`, `backend/app/services/geometry_validator.py`.
- New M2 files are untracked: the four new service modules, `backend/tests/test_m2_geometry_engine.py`, and this report.
- Historical reports and prompts remain untracked and preserved.
- Duplicate migration artifacts remain untracked and were not touched.

## 10. Protected Operations Confirmation
No commit, push, deploy, database migration, database modification, environment-variable change, secret change, historical-report rewrite, destructive cleanup, or migration-artifact execution occurred during M2.

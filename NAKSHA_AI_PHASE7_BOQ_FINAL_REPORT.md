# Naksha AI Phase 7 — Geometry-Based BOQ Implementation Final Report

Date: 2026-11-27  
Phase: M7 only — Geometry-Based BOQ / Quantity Takeoff  
Repository: `D:\Quarter04\home-builder-app`  
Branch: `main`  
Git HEAD during implementation: `2240d20 feat: launch premium Naksha AI website and fix closed-testing generation`  
Verdict: **PASS WITH CONDITIONS**

## 1. Objective and Authorization
- Implemented M7 only from `prompts/prompts10.md`, total 372 lines.
- Owner authorization: “ab prompts10.md file ko read karo aur implement karo”.
- Follow-up authorization: “Continue if you have next steps, or stop and ask for clarification if you are unsure how to proceed.”
- Approved roadmap section: `NAKSHA_AI_FINAL_IMPLEMENTATION_ROADMAP_DRAFT.md:105-114`.
- No M8, M9, or unrelated feature was started.

## 2. Scope Compliance
- Implemented geometry-based quantities for:
  - excavation
  - foundation/PCC
  - concrete
  - cement/sand/aggregate
  - masonry/bricks
  - reinforcing steel allowance
  - plaster
  - flooring
  - paint
  - doors/windows/ventilators/arches
  - roofing
  - electrical and plumbing allowances
  - regional rate profiles
  - manual rate overrides
  - visible assumptions and warnings
  - JSON/CSV downloads
  - versioned snapshots
- Quantity calculation and pricing are separated.
- Rate changes do not change quantities.
- Missing openings are reported as `not_provided`/zero, not fabricated.
- CBM remains the single source of geometry.
- Web and Flutter use the same backend canonical contract.

## 3. Protected Operations
- No commit, amend, push, or PR was created.
- No deploy, Vercel, Render, or remote operation was performed.
- No migration was created, modified, or executed.
- No production or local application DB was modified.
- Only temporary pytest DB `_pytest.db` was used.
- No env/secret changes were made.
- No destructive cleanup was performed.
- No historical report was rewritten, deleted, or renamed.
- No roadmap file was modified.
- No Flutter/mobile source file was modified.

## 4. Implementation Files
- Added:
  - `backend/app/models/boq_schemas.py`
  - `backend/tests/test_m7_boq.py`
  - `frontend/src/lib/m7Estimates.js`
  - `frontend/src/lib/m7Estimates.test.js`
  - `M7_BOQ_EVIDENCE/generate_evidence.py`
  - all files under `M7_BOQ_EVIDENCE/`
- Modified:
  - `backend/app/services/boq_service.py`
  - `backend/app/routers/plans.py`
  - `frontend/src/services/api.js`
  - `frontend/src/App.jsx`
  - `frontend/src/components/MaterialCostModal.jsx`
- No file under `mobile/` was modified.

## 5. Canonical BOQ Engine
- File: `backend/app/services/boq_service.py`.
- Standalone functions:
  - `generate_quantities`
  - `build_estimate`
  - `generate_boq`
  - `build_snapshot`
  - `render_estimate`
- Class wrapper: `BOQService` for backward-compatible imports.
- CBM validation is mandatory through `CBMAdapter.validate_cbm`.
- Geometry fingerprints come from CBM.
- M6 geometry helpers reused:
  - `_deduplicate_walls`
  - `_fingerprint`
  - `_solid_intervals`
  - `_wall_length`
- Shapely polygons are used for room, slab, roof, and site areas.
- Empty geometry fails explicitly:
  - `Cannot calculate a defensible BOQ: CBM has no room polygons or slab geometry.`

## 6. Assumptions and Schemas
- File: `backend/app/models/boq_schemas.py`.
- Constants:
  - `ESTIMATOR_VERSION = "nakshai.boq.v1"`
  - `QUANTITY_SCHEMA_VERSION = "nakshai.boq.quantities.v1"`
  - `ESTIMATE_SCHEMA_VERSION = "nakshai.boq.estimate.v1"`
- Models:
  - `M7Assumptions`
  - `RateProfile`
  - `EstimateRequest`
  - `EstimateSnapshot`
- Rate profiles:
  - `pakistan_user_provided_v1`
  - `international_usd_user_provided_v1`
- Explicit assumptions include foundation depth/width, PCC thickness, slab thickness, concrete mix shares, brick size, wastage, steel kg/cu ft, plaster faces, electrical/plumbing allowances, and USD conversion.
- Rate profiles are user-provided and not market-verified.

## 7. Quantity/Pricing Separation
- Every quantity line item contains:
  - `quantity`
  - `unit`
  - `quantity_source`
  - `formula`
  - `source_entity_ids`
  - `assumption_keys`
  - `rate_key`
- Pricing is applied only after quantities are generated.
- Manual rate overrides validate numeric values and skip invalid entries.
- Measured invariance:
  - PKR vs USD quantities identical: `true`
  - manual-rate quantities identical: `true`
  - manual-rate total changed: `true`
  - snapshot/download quantities identical: `true`

## 8. Backend API
- File: `backend/app/routers/plans.py`.
- Existing routes kept compatible:
  - `/plans/recalculate`
  - `/plans/cbm-update`
  - `/plans/cbm-boq`
- Added routes:
  - `POST /plans/cbm-estimate`
  - `GET /plans/cbm-estimate-versions`
  - `POST /plans/cbm-estimate-download`
- Helper functions:
  - `_owned_project`
  - `_estimate_request_from_payload`
- `_enrich_plan` now preserves an already-calculated estimate instead of overwriting it.
- Legacy `material_estimate` remains available.
- Legacy `rate_per_sqft_pkr` from `/plans/recalculate` is preserved.

## 9. Versioned Snapshots
- Snapshots are stored in existing `Project.floor_plan_data`:
  - `boq_estimate`
  - `boq_versions`
- No schema migration was added.
- `EstimateSnapshot` includes fingerprint, estimator version, quantity schema version, estimate schema version, and created timestamp.
- Snapshot quantities were verified identical to live quantities.

## 10. Web Implementation
- Removed active split-brain estimate path from `frontend/src/App.jsx`.
- New state:
  - `boqEstimate`
  - `rateProfileId`
  - `manualRateOverrides`
  - `estimateVersions`
- New handlers:
  - `handleDownloadEstimate`
  - `handleSaveEstimateSnapshot`
  - `handleLoadEstimateVersions`
- API helpers added to `frontend/src/services/api.js`:
  - `getCbmEstimate`
  - `saveCbmEstimateSnapshot`
  - `listCbmEstimateVersions`
  - `downloadCbmEstimate`
- Frontend helper file: `frontend/src/lib/m7Estimates.js`.
- `planPayload` now carries canonical BOQ and rate metadata.
- Project save persists `boq_versions`.

## 11. Material Cost Modal
- File: `frontend/src/components/MaterialCostModal.jsx`.
- Now consumes canonical `boqEstimate` data.
- Displays:
  - totals
  - PKR/USD equivalents
  - estimator version and fingerprint
  - rate profile selector
  - manual rate adjustment
  - quantity/price/labour line items
  - assumptions and warnings
  - version list with load/save actions
  - JSON/CSV download action
- Active frontend calculation is no longer ratio-only.

## 12. Flutter Compatibility
- Flutter entry points inspected:
  - `/plans/cbm-update`
  - `/plans/cbm-boq`
- No Flutter business calculation was added.
- Legacy response aliases retained so existing Flutter parsing remains compatible.
- Flutter SDK used:
  - Flutter `3.44.6` stable
  - Dart `3.12.2`
- `flutter test` result: **All tests passed** — 40 tests.
- No mobile file was modified.

## 13. Backend Tests
- Focused command:
  - `python -m pytest -q tests/test_m7_boq.py tests/test_boq.py`
  - Workdir: `D:\Quarter04\home-builder-app\backend`
  - Result: `13 passed in 2.84s`
- Full backend suite:
  - `python -m pytest -q`
  - Workdir: `D:\Quarter04\home-builder-app\backend`
  - Result: `166 passed in 35.21s`
- M7 tests cover:
  - deterministic quantities
  - rate-only invariance
  - opening counts/deductions
  - shared wall deduplication
  - visible wall-height assumptions
  - unit conversions
  - missing geometry rejection
  - regional rate profiles
  - Web API contract and snapshot
  - Flutter contract compatibility
  - download/display parity

## 14. Frontend Tests
- Command:
  - `npm test`
  - Workdir: `D:\Quarter04\home-builder-app\frontend`
- Result:
  - `tests 32`
  - `pass 32`
  - `fail 0`
  - `duration_ms 431.9234`
- Added M7 tests verify:
  - request keeps rate profile out of quantities
  - manual overrides are carried
  - download supports JSON/CSV only
  - filenames are deterministic and sanitized
  - download parity compares only quantities

## 15. Lint, Build, Compile, Diff
- `python -m compileall -q app tests` exit `0`.
- `npm run lint` exit `0` with 5 pre-existing warnings:
  - 3 `LandingPage.jsx` unused identifiers
  - 2 `FloorPlan2DCanvas.jsx` `react(set-state-in-effect)` advisories
- `npm run build` succeeded in `1.47s`.
- Build chunk warning remains:
  - `dist/assets/index-BPRf4sWT.js` `979.99 kB` / gzip `265.36 kB`
- `git diff --check` exit `0` with CRLF replacement warnings only.

## 16. Reproducible Evidence
- Generator: `M7_BOQ_EVIDENCE/generate_evidence.py`.
- Regenerate with:
  - `python M7_BOQ_EVIDENCE\generate_evidence.py`
  - Workdir: `D:\Quarter04\home-builder-app`
- Benchmark CBM fingerprint:
  - `dbd4f17b6124f278753cb4edb2f73af9250ef4740439663bbe1d1575cbac5a86`
- Benchmark validation status:
  - `geometry_complete`
- Benchmark warnings:
  - none
- Benchmark totals:
  - PKR: `1522492.87`
  - USD: `5745.37`
  - manual-rate PKR: `1556585.02`
- Quantity signature:
  - `aggregate:187.0714:cu ft|arch:0:nos|bricks:3560:nos|cement:37.4143:bags|door:2:nos|electrical:360.0:sq ft|excavation:57.375:cu ft|flooring:378.0:sq ft|footing_concrete:57.375:cu ft|paint:735.0:sq ft|pcc:9.5625:cu ft|plaster:735.0:sq ft|plumbing:360.0:sq ft|roofing:283.5:sq ft|sand:93.5357:cu ft|slab_concrete:270.0:cu ft|steel:1964.25:kg|ventilator:0:nos|window:1:nos`

## 17. Evidence Files and Hashes
- `M7_BOQ_EVIDENCE/m7_benchmark_quantities.json`
  - bytes `13311`
  - sha256 `e144a51984d8ea901eb4b0acd943c3d0f70ab0651219b6d8a765ff053ae8b096`
- `M7_BOQ_EVIDENCE/m7_benchmark_estimate_pkr.json`
  - bytes `65833`
  - sha256 `db6169c9ff4c5f686004851097609d06b824ac8f6d35b0b9e5a2c061bbb5026f`
- `M7_BOQ_EVIDENCE/m7_benchmark_estimate_usd.json`
  - bytes `65817`
  - sha256 `378e4fa9d8344184e978234d78950c57b2465c1c0b681a53b5093f06bcdf318f`
- `M7_BOQ_EVIDENCE/m7_benchmark_estimate_manual_rates.json`
  - bytes `65730`
  - sha256 `d507128790f3adbd2cb38161e7ae0c129d7ccf359c3b04e3694231476d64d065`
- `M7_BOQ_EVIDENCE/m7_benchmark_snapshot.json`
  - bytes `52688`
  - sha256 `965285056b4bb3dd150fc1e74299ce9c66cf1e3556e8bbed0edd74833e08177b`
- `M7_BOQ_EVIDENCE/m7_rate_change_invariance.json`
  - bytes `1059`
  - sha256 `8e951abf89c186159382d2ee3adb1ef812c6a17ae765f2748301c4c674f39cd4`
- `M7_BOQ_EVIDENCE/m7_benchmark_estimate_download.json`
  - bytes `63725`
  - sha256 `3ab0296420ea313a3a7f20b8ed377e68abb5be18081e78eaf163e687fcb3d733`
- `M7_BOQ_EVIDENCE/m7_benchmark_estimate_download.csv`
  - bytes `8230`
  - sha256 `39f60da439d4cbd125aa762f8951f613c6afb3cd4d16d5bd5910a8b20837b6bf`
- `M7_BOQ_EVIDENCE/m7_benchmark_calculation_table.md`
  - bytes `3666`
  - sha256 `e635b4373c99bb8a7f75f6f2b8c90449ce9a7effc3e6bdb37912e42d60de9708`
- `M7_BOQ_EVIDENCE/m7_evidence_summary.json`

## 18. Benchmark Calculation Table
- Full table: `M7_BOQ_EVIDENCE/m7_benchmark_calculation_table.md`.
- Key measured/derived rows:
  - Foundation excavation: `57.375 cu ft`, PKR `6885.0`
  - Footing/tie-beam concrete: `57.375 cu ft`, PKR `48768.75`
  - PCC: `9.5625 cu ft`, PKR `4303.12`
  - Slab concrete: `270.0 cu ft`, PKR `248400.0`
  - Bricks: `3560 nos`, PKR `56960.0`
  - Steel allowance: `1964.25 kg`, PKR `520526.25`
  - Cement: `37.4143 bags`, PKR `50509.3`
  - Sand: `93.5357 cu ft`, PKR `4209.11`
  - Aggregate: `187.0714 cu ft`, PKR `21513.21`
  - Plaster: `735.0 sq ft`, PKR `40425.0`
  - Flooring: `378.0 sq ft`, PKR `105840.0`
  - Paint: `735.0 sq ft`, PKR `0.0` because the rate profile has no paint rate
  - Doors: `2 nos`, PKR `56000.0`
  - Windows: `1 nos`, PKR `18000.0`
  - Roofing: `283.5 sq ft`, PKR `62370.0`
  - Electrical allowance: `360.0 sq ft`, PKR `50400.0`
  - Plumbing allowance: `360.0 sq ft`, PKR `64800.0`

## 19. Defects Found and Fixed
- Initial focused run failed during import:
  - `ImportError: cannot import name 'BOQService' from 'app.services.boq_service'`
  - Fixed by adding `BOQService` static wrappers.
- Focused run then had 3 failures:
  - `test_quantities_are_deterministic` expected `geometry_complete`, but the test fixture correctly emitted `preliminary` due to wall-height warning.
  - Snapshot test used a generated project ID instead of the API-returned ID.
  - Legacy `/plans/cbm-boq` response lacked top-level `currency`.
  - All three were fixed; focused suite passed `13 passed`.
- Full backend run found legacy `/plans/recalculate` rate regression:
  - expected `4100`, got `3200.0`
  - caused by `_enrich_plan` overwriting an already calculated estimate
  - fixed by preserving non-null `material_estimate`; full backend then passed `166 passed`.

## 20. Final Status, Conditions, and Verdict
- Status immediately before this report:
  - `modified=16`
  - `untracked=180`
  - `total=196`
- Status after this report file is added:
  - `modified=16`
  - `untracked=181`
  - `total=197`
- Git HEAD remains unchanged: `2240d20`.
- Manual/browser verification: **NOT VERIFIED**.
- Market verification of rates: **NOT VERIFIED**; profiles are user-provided only.
- Structural engineering validation remains M8 and was not started.
- Existing lint and bundle warnings remain non-blocking and pre-existing.
- Verdict: **PASS WITH CONDITIONS**.
- Next permitted action: owner review and separate explicit authorization before any M8 work.

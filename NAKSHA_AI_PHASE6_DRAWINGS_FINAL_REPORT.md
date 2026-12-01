# Naksha AI — M6 Drawings and Exports Final Report

## 1. Executive verdict

**PASS WITH CONDITIONS**

M6 is implemented for canonical CBM-derived drawing payloads, multi-sheet PDF export, corrected DXF export, high-resolution PNG export, project-data export, API routes, and frontend export wiring.

Conditions:
- Browser-based and human visual drawing review was not available and is explicitly **NOT VERIFIED**.
- Export determinism was verified programmatically by byte comparison, not by opening files in external CAD/design applications.
- Existing pre-existing lint advisories and the Vite chunk-size warning remain non-blocking.

## 2. Actual implementation architecture

- `ArchitecturalDrawingService` is the canonical M6 drawing authority.
- All public generation methods validate the CBM before producing output and never mutate the CBM.
- Drawing payload schema: `nakshai.drawings.v1`.
- Project export schema: `nakshai.project-export.v1`.
- Sheet size: A3 landscape; drawing scale: `1:100`; geometry tolerance: `0.01 ft`.
- PDF generation uses ReportLab with invariant metadata, uncompressed page streams, sheet headers, title blocks, north arrow, scale, units, revision source, and model fingerprint.
- DXF generation uses ezdxf with fixed metadata for deterministic files, canonical entity coordinates, per-level wall/opening layers, split wall segments, schedule text, elevation/section level lines, boundary/setback layers, roof geometry, and north arrow.
- PNG generation uses Pillow, already present through ReportLab, producing a 3300 x 2550 pixel composite drawing at 300 DPI.
- Project-data export emits deterministic JSON including the serialized CBM and complete drawing payload.
- Frontend export buttons now post the canonical CBM directly instead of the legacy floor-plan shape.

## 3. CBM-to-drawing data flow

1. Frontend `cbm` state is wrapped by `buildCbmExportRequest(cbm)` as `{ cbm }`.
2. Backend routes parse either `{ cbm }` or the existing legacy `FloorPlan` body through compatibility adapters.
3. `CBMAdapter.validate_cbm(cbm)` rejects malformed or invalid models.
4. Optional saved-project metadata is read from the existing `Project` record without modifying it.
5. `generate_drawings_payload(cbm, project_metadata)` produces the canonical drawing payload.
6. PDF, DXF, PNG, and JSON exporters consume that payload and canonical CBM entities directly.

## 4. Drawing types implemented

- A-00: Site boundary and setbacks.
- A-01: Ground-floor plan.
- A-02 and subsequent sheets: Every upper floor.
- A-R: Roof plan.
- A-E: Building elevations.
- A-S: Building sections.
- A-ST: Staircase details.
- A-DS: Door and window schedules.
- A-AR: Room and floor-area schedules.
- Plot boundary, setback polygon, room polygons, canonical walls, openings, slabs, stairs, and roof geometry are all included in the drawing payload.

## 5. DXF/PDF/image/project export evidence

Actual sample files:

- `M6_DRAWINGS_EVIDENCE/m6_benchmark_drawings.pdf` — 38,730 bytes, SHA-256 `4c7d7180484a6a2fc3efb4e74345e9e821ee63d020262d7bf0da7a7c481fa9b7`
- `M6_DRAWINGS_EVIDENCE/m6_benchmark_drawings.dxf` — 26,774 bytes, SHA-256 `f7a9fae35cc1e900a0395b8e1f40df329217cc903db2d3b3895e22e63719e990`
- `M6_DRAWINGS_EVIDENCE/m6_benchmark_drawings.png` — 77,450 bytes, SHA-256 `83a722019388b82129d5b8e94a85f3c7e28bf0b3d9813cc9ed3a0ba410f3c6f4`
- `M6_DRAWINGS_EVIDENCE/m6_benchmark_project_data.json` — 18,124 bytes, SHA-256 `1a0b3d4cd4a5cf951f27d92f176830f756ef057e3aaeee2a766b3b1e4c8dd4b3`
- `M6_DRAWINGS_EVIDENCE/m6_geometry_diff.json` — measured parity, opening checks, sheet list, and file hashes.

PDF assertions verified 9 pages and the expected sheet labels, revisions, dates, scale, and source IDs. PNG assertions verified the PNG signature and 3300 x 2550 dimensions. Project-data assertions verified the serialized CBM, schema, and revision data.

## 6. Geometry parity results and tolerance

Measured benchmark results in `M6_DRAWINGS_EVIDENCE/m6_geometry_diff.json`:

- Tolerance: `0.01 ft`.
- Maximum wall-endpoint deviation: `0.0 ft`.
- Maximum opening-endpoint deviation: `0.0 ft`.
- Parity result: `pass: true`.

Focused tests also verified:
- Payload wall coordinates equal CBM wall coordinates.
- Opening start/end points equal interpolation along the host wall at `offset_from_start` and `offset_from_start + width`.
- CBM deep-equality before and after all generation calls.

## 7. Opening and setback correction evidence

- DXF openings are now generated from canonical wall start/end coordinates and their actual `offset_from_start`, width, and height.
- Host wall IDs are preserved in payload, schedule, and DXF entity metadata.
- Wall solid segments exclude opening spans, so openings are not detached from host walls.
- Duplicate wall records with identical canonical lines collapse to one drawn wall set.
- Setback geometry comes from `site.setbacks` via `site.setbacks.source = "canonical_site.setbacks"`; no hardcoded origin correction remains in the M6 path.
- Evidence checks report all three benchmark openings as `matched: true`.

## 8. Multi-floor and schedule evidence

- Benchmark payload contains `2` levels, `4` wall records, `2` rooms, `3` openings, and `1` stair flight.
- Separate ground and first-floor sheet titles are present in payload and PDF.
- Elevation and section level elevations are `[0.0, 10.0]`.
- Door IDs: `door_ground`, `door_upper`.
- Window IDs: `window_ground`.
- Room IDs: `room_ground`, `room_upper`.
- Total benchmark building area: `360.0 sq ft`.
- Stair detail preserves `riser_count: 18` and source IDs.

## 9. Revision metadata verification

- Benchmark CBM metadata `R7` / `2026-11-27` is rendered into drawing payload and PDF title blocks.
- Missing revision numbers are rendered as `NOT PROVIDED`; no revision history is invented.
- A saved-project test verified that `Project.updated_at` is used as the revision date with source `saved_project_record` when the CBM has no revision metadata.
- Saved project records were read only; they were not modified by export routes.

## 10. Backend and frontend test results

Command: `python -m pytest -q` from `backend/`

```text
155 passed in 32.92s
```

Focused M6 command: `python -m pytest -q tests/test_m6_drawings_exports.py` from `backend/`

```text
8 passed in 3.92s
```

Command: `npm test` from `frontend/`

```text
tests 28
pass 28
fail 0
```

## 11. Lint/build/compile results

Command: `npm run lint` from `frontend/`

- Exit code: `0`
- 5 non-blocking warnings only:
  - 3 pre-existing `LandingPage.jsx` unused-identifier warnings.
  - 2 pre-existing `FloorPlan2DCanvas.jsx` `react(set-state-in-effect)` advisories.

Command: `npm run build` from `frontend/`

```text
✓ 1904 modules transformed.
dist/index.html                   0.45 kB │ gzip:   0.29 kB
dist/assets/index-Te4CcCup.css   55.43 kB │ gzip:   9.44 kB
dist/assets/index-DT80Wk48.js   971.57 kB │ gzip: 263.42 kB
✓ built in 1.81s
```

The existing Vite chunk-size warning remains non-blocking.

Command: `python -m compileall -q app tests` from `backend/`

- No output; exit code `0`.

Command: `git diff --check` from repository root

- Exit code `0`.
- Only LF-to-CRLF working-copy warnings.

## 12. Actual sample export file locations

- `M6_DRAWINGS_EVIDENCE/m6_benchmark_drawings.pdf`
- `M6_DRAWINGS_EVIDENCE/m6_benchmark_drawings.dxf`
- `M6_DRAWINGS_EVIDENCE/m6_benchmark_drawings.png`
- `M6_DRAWINGS_EVIDENCE/m6_benchmark_project_data.json`
- `M6_DRAWINGS_EVIDENCE/m6_geometry_diff.json`
- `M6_DRAWINGS_EVIDENCE/generate_samples.py`

## 13. Manual/browser verification status

**NOT VERIFIED**

No browser interaction, human visual review, external CAD application review, or printed drawing review was performed. Automated structural checks, byte-level determinism checks, DXF entity parsing, PDF text/page checks, PNG header/dimension checks, and JSON assertions were performed.

## 14. Files created and modified

Created:

- `backend/tests/test_m6_drawings_exports.py`
- `frontend/src/lib/m6Exports.js`
- `frontend/src/lib/m6Exports.test.js`
- `M6_DRAWINGS_EVIDENCE/generate_samples.py`
- `M6_DRAWINGS_EVIDENCE/m6_benchmark_drawings.pdf`
- `M6_DRAWINGS_EVIDENCE/m6_benchmark_drawings.dxf`
- `M6_DRAWINGS_EVIDENCE/m6_benchmark_drawings.png`
- `M6_DRAWINGS_EVIDENCE/m6_benchmark_project_data.json`
- `M6_DRAWINGS_EVIDENCE/m6_geometry_diff.json`
- `NAKSHA_AI_PHASE6_DRAWINGS_FINAL_REPORT.md`

Modified:

- `backend/app/services/architectural_drawing_service.py`
- `backend/app/routers/plans.py`
- `frontend/src/services/api.js`
- `frontend/src/App.jsx`
- `frontend/src/components/Header.jsx`

Existing export routes `/plans/export-pdf` and `/plans/export-dxf` were preserved. M6 canonical routes were added or extended:

- `POST /plans/cbm-drawings`
- `POST /plans/cbm-export-pdf`
- `POST /plans/cbm-export-dxf`
- `POST /plans/cbm-export-image`
- `POST /plans/cbm-export-project`

## 15. Known limitations

- Human visual review of A3 sheet layout, CAD rendering, and print output remains outstanding.
- PNG is a composite high-resolution drawing sheet rather than one PNG per CAD sheet.
- Dimension text and labels are present, but no external drafting-standard audit was performed.
- The reportlab/ezdxf dependency set was not changed; Pillow is already a ReportLab dependency.
- Deterministic DXF output relies on ezdxf fixed metadata mode during generation.
- Pre-existing lint and bundle-size advisories remain.

## 16. Git HEAD and working-tree status

HEAD:

```text
2240d20 feat: launch premium Naksha AI website and fix closed-testing generation
```

Final working-tree status summary:

```text
modified=14
untracked=177
total=191
```

M6-related status entries:

```text
 M backend/app/routers/plans.py
 M backend/app/services/architectural_drawing_service.py
 M frontend/src/App.jsx
 M frontend/src/components/Header.jsx
 M frontend/src/services/api.js
?? M6_DRAWINGS_EVIDENCE/
?? NAKSHA_AI_PHASE6_DRAWINGS_FINAL_REPORT.md
?? backend/tests/test_m6_drawings_exports.py
```

All changes remain uncommitted and unstaged by explicit design.

## 17. Protected operations not performed

Confirmed not performed:

- No commit or amend.
- No push to GitHub.
- No Vercel or Render deployment.
- No database migration executed.
- No production or existing local application database data modified; pytest used its temporary `_pytest.db` fixture.
- No environment variable or secret changed.
- No destructive cleanup.
- No historical report deleted, renamed, or rewritten.
- No deferred M14 migration artifact modified or executed.
- Approved roadmaps were not changed.
- M7 or any other milestone was not started.

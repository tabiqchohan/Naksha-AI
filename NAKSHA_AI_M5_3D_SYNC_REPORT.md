# Naksha AI — M5 3D Building & 2D/3D Synchronization Report

## 1. Executive Verdict
**PASS WITH CONDITIONS**

M5 implemented a canonical-CBM-driven 3D scene contract, wall/opening geometry, multi-storey rendering, roof/exterior geometry, viewer interaction controls, and live 2D→3D synchronization. All automated frontend and backend checks pass.

Conditions:
- Browser/manual visual verification was not available; visual behavior is **NOT VERIFIED**.
- No 3D geometry-editing operations were added. Viewer controls are visual-only and were tested to not mutate CBM.
- Existing non-blocking lint advisories and the Vite chunk-size warning remain.

## 2. Implementation Architecture
- CBM remains the single authoritative geometry state in `useCbmEditor.js`.
- `App.jsx` passes the same `cbm` object to `FloorPlan2DCanvas` and `Model3DView`.
- `Model3DView.jsx` derives a scene with `useMemo(() => buildCbmScene(cbm), [cbm])`; it does not maintain independent editable geometry.
- `cbmScene.js` is a deterministic pure CBM→scene converter.
- `cbm_3d_generator.py` provides the backend equivalent canonical scene payload.
- Three.js geometry is grouped by CBM level and updated by visibility/category/material/lighting effects instead of rebuilding on every visual change.

## 3. Canonical CBM-to-3D Scene Contract
Frontend schema: `nakshai.scene.v1` in `frontend/src/lib/cbmScene.js`.

Core fields:
- `site`: plot bounds, projected boundary, center, ground plane and plinth.
- `levels`: stable `levelId`, `index`, `elevation`, `height`, `floorY`, `ceilingY`, `slabThickness`.
- `rooms`: source room ID, level ID, projected polygon, bounds, center, area, color and elevation.
- `walls`: deduplicated canonical wall segments with `sourceIds`, world start/end, direction, length, angle, thickness, height, wall type and material.
- `wallSegments`: actual renderable wall pieces cut around openings.
- `openings`: source ID, host wall, level, type, offset, width, height, sill, world center and frame elevation.
- `slabs` / `ceilings`: polygon panels with elevation and thickness.
- `stairs`: level-to-level flights, riser count, per-step rise, world path and generated steps.
- `furniture`: supported legacy-compatible furniture items from room CBM data.
- `roof`, `exterior`, `counts`, `validation`.

Coordinate convention:
- CBM is `plot_origin_bottom_left`.
- 3D world uses X east, Y up, Z south.
- Projection matches the 2D canvas: `z = plot_length - model_y`.

Stable identifiers:
- Rooms, openings, stairs, slabs and ceilings retain CBM IDs.
- Deduplicated walls use `shared_wall_id` when present, otherwise sorted source wall IDs.
- `sourceIds` and `sourceWallId` preserve traceability to canonical entities.

## 4. Geometry Generation Details
- Site/ground, plinth, slabs and ceilings are generated from CBM site/level/panel data.
- Rooms are used for tint overlays and furniture placement, not as solid-room-box primary geometry.
- Walls are generated from canonical wall segments using exact thickness, height, position and level.
- Stairs are generated between their CBM `level_id` and `target_level_id`; each step elevation is derived from level elevations.
- Furniture is generated only where supported by `room.furniture`.
- The scene contract validates source ownership, counts, opening host walls and stair level references; malformed CBM throws explicit errors.

## 5. Wall and Opening Implementation
- Shared/duplicate wall records collapse by `shared_wall_id` or canonical normalized line key.
- Source wall IDs are remapped to canonical wall IDs so openings keep correct host walls after deduplication.
- Each opening cuts the host wall into:
  - full-height spans before/after the opening;
  - a below-sill span;
  - an above-opening/lintel span.
- Door/windows frames consist of jambs, head rail and sill rail placed at the canonical opening center and elevation.
- Doors receive panels; windows/ventilators receive translucent glass.
- Tests assert no renderable wall segment overlaps an opening's vertical band.

## 6. Multi-Storey and Staircase Behavior
- Every CBM level is rendered with correct elevation and floor-to-floor height.
- Slabs are placed below `floorY`; ceilings are placed at `ceilingY`.
- Stair steps are connected from source level elevation to target level elevation.
- Viewer level controls support All, Active, Ground and Upper modes.
- `activeLevelId` is lifted from the 2D canvas through `App.jsx` so the viewer can focus the same level.

## 7. Roof and Exterior Implementation
- Roof surfaces use CBM roof type, polygon, overhang, pitch and elevation when available.
- Flat/gable/hip/dome and "As per CBM" styles are supported as visual roof presentation.
- Parapets are generated from roof bounds and `parapetHeight`.
- Boundary walls, gate, porch and facade are deterministic presentation defaults where CBM does not store those properties; they are tagged `deterministic_presentation_default` in the contract.
- No structural or engineering validation is claimed for these presentation defaults.

## 8. 2D/3D Synchronization Evidence
- `FloorPlan2DCanvas` commits edits to the canonical CBM via M4 operations.
- `App.jsx` passes that CBM directly into both 2D and 3D components.
- `Model3DView` derives the scene from the current CBM in one state update; no second editable geometry store was introduced.
- Tests verify that `moveRoom()` changes the scene fingerprint and that the same CBM always produces the same scene.
- Visual controls (camera, colors, roof presentation, lighting, visibility, furniture/tint toggles) were tested not to mutate canonical geometry.
- No 3D geometry-to-CBM editing operations were implemented, so criterion 9 is not applicable in this milestone.

## 9. Persistence Evidence
- `App.jsx` continues to persist canonical CBM in `currentPlan.cbm` through the existing project API.
- Loaded projects with `data.cbm` continue to restore CBM into the editor.
- Frontend and backend tests verify JSON/serialization round-trips produce identical scene contracts.
- No database migration or schema change was introduced.

## 10. Test Results
Frontend (`frontend`):
- `npm test` → **25 passed / 25**, 0 failed.
- New coverage: scene contract, wall coordinates/thickness/heights, opening cuts, shared-wall deduplication, multi-level stairs, roof/exterior, 2D→3D sync, save/reload parity, visual-only control safety, malformed CBM rejection and resource disposal.

Backend (`backend`):
- `python -m pytest -q` → **147 passed**, 0 failed, in 49.71s.
- New `test_m5_3d_scene.py` coverage: canonical entity parity, opening cuts, connected stairs, save/reload parity and malformed opening rejection.
- Existing M1–M4 regression tests remain passing.

## 11. Build / Lint / Compile Results
- `npm run lint` → exit `0` with 5 warnings:
  - 3 pre-existing `LandingPage.jsx` unused identifiers.
  - 2 pre-existing `FloorPlan2DCanvas.jsx` `react(set-state-in-effect)` advisories.
- `npm run build` → successful; `dist/assets/index-CQJ7Yd-4.js` 969.59 kB with the existing non-fatal chunk-size warning.
- `python -m compileall -q app tests` → exit `0`, no output.
- `git diff --check` → exit `0`; only existing LF→CRLF working-copy warnings.

## 12. Browser / Manual Verification
**NOT VERIFIED.** No browser automation or manual visual verification was performed. No screenshots were captured.

## 13. Screenshots
None captured.

## 14. Known Limitations
- Visual browser behavior, camera ergonomics and rendered lighting quality were not manually verified.
- No 3D geometry editing is implemented; 3D interaction is visual-only by design in M5.
- Door/window finish selectors are visual presentation controls and do not create new CBM geometry.
- Roof/facade/gate/porch defaults are presentation defaults, not engineering-validated construction data.
- Existing lint advisories and bundle-size warning remain non-blocking.
- Duplicate/conflicting `0005` migration artifacts remain deferred to M14.

## 15. Files Created and Modified
Created:
- `frontend/src/lib/cbmScene.js`
- `frontend/src/lib/cbmScene.test.js`
- `frontend/src/lib/threeDisposal.js`
- `frontend/src/lib/threeDisposal.test.js`
- `backend/tests/test_m5_3d_scene.py`
- `NAKSHA_AI_M5_3D_SYNC_REPORT.md`

Modified:
- `frontend/src/components/Model3DView.jsx`
- `frontend/src/App.jsx`
- `frontend/src/components/FloorPlan2DCanvas.jsx`
- `backend/app/services/cbm_3d_generator.py`

All earlier M1–M4 files, reports and untracked working-tree artifacts were preserved.

## 16. Git HEAD and Working-Tree Status
- HEAD: `2240d20 feat: launch premium Naksha AI website and fix closed-testing generation`
- Tracked working-tree modifications include earlier milestone files plus M5 changes to `Model3DView.jsx`, `App.jsx`, `FloorPlan2DCanvas.jsx` and `cbm_3d_generator.py`.
- Many pre-existing untracked reports, migration artifacts and newly added M5 test/report files remain in the working tree.
- `git diff --check` is clean apart from CRLF conversion warnings.

## 17. Protected Operations Confirmation
Confirmed **not performed**: git commit, git push, deployment, database migration, database modification, environment-variable change, secret change, destructive cleanup, deletion/renaming/rewriting of historical reports, or modification/execution of conflicting migration artifacts.

M5 implementation is complete with the conditions listed above. Stop and wait for explicit authorization before M6.

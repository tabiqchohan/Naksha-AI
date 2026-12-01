# NAKSHA AI — M4 2D EDITOR REPORT

**Milestone:** M4 — professional 2D architectural editor
**Repository:** `D:\Quarter04\home-builder-app`
**Branch / HEAD:** `main` / `2240d20688c93b7d0c1143f9e091e6c0aeb0320e`
**Authorization:** `prompts/prompts7.md` — M4 ONLY
**Date:** 2026-11-27
**Verdict:** **PASS WITH CONDITIONS**

---

## 1. Executive verdict

M4 is **PASS WITH CONDITIONS**. All mandatory automated acceptance criteria passed: canonical CBM geometry renders in the editor, supported room/wall/opening edits are implemented, level-specific editing is isolated, undo/redo restores canonical snapshots, every geometry-changing operation passes through validation, invalid edits are rejected before acceptance, and save/load preserves the CBM envelope. Existing M1/M2/M3 backend regressions, the new M4 backend tests, frontend tests, lint and build all passed.

Conditions: no browser/manual visual verification was performed, the editor requires the validation API to be reachable for accepted edits, and the existing project API has no version/ETag support for preventing overwrite of newer project state. These are documented in section 15; no mandatory automated criterion failed.

---

## 2. Editor architecture

Frontend:

- `frontend/src/App.jsx` owns application-level UI state and project persistence.
- `frontend/src/hooks/useCbmEditor.js` owns canonical editor state, selection, validation status, dirty state and bounded history.
- `frontend/src/lib/cbmEditor.js` is the pure CBM operation/validation/adapter library.
- `frontend/src/components/FloorPlan2DCanvas.jsx` is the interactive SVG-based drawing workspace.
- `frontend/src/services/api.js` provides CBM validation and project save/update calls.

Backend:

- Existing `POST /api/v1/plans/cbm-update`, generation and CBM export contracts were preserved.
- New `POST /api/v1/plans/cbm-validate` accepts a canonical CBM, deserializes it with `CBMAdapter`, and runs `ArchitecturalGeometryValidator`.
- The validation endpoint uses optional authentication: unauthenticated stateless validation is allowed; saved projects are ownership-checked when a user is present.

Execution flow for edits:

1. User action produces a CBM candidate.
2. `validateCbmDraft()` runs locally.
3. `validateCbm()` calls the canonical backend validator.
4. Only a valid candidate is committed to history.
5. Canvas, properties and dirty state refresh from the accepted CBM.

---

## 3. CBM state management approach

- CBM is the authoritative editor state via `useCbmEditor`.
- Room geometry is stored as canonical `RoomPolygon.polygon`, not as independent canvas rectangles.
- Walls are canonical `WallSegment` entities with stable IDs and shared-wall ownership metadata.
- Doors/windows are canonical `Opening` entities with `wall_id` and `level_id`.
- All architectural elements retain level ownership.
- `fromLegacyPlan()` and `toLegacyPlan()` are boundary adapters only.
- `App.jsx` derives legacy `plot`, `rooms`, `doors` and `windows` from CBM with `toLegacyPlan()` for 3D, cost and export compatibility; no separate editable legacy state exists.
- `floor_plan_data` carries both legacy fields and the canonical `cbm` object.
- History snapshots are canonical CBM clones bounded by `HISTORY_LIMIT = 60`.

---

## 4. Canvas rendering implementation

`FloorPlan2DCanvas.jsx` renders from CBM geometry:

- Plot boundary and buildable footprint from `site.boundary` and setbacks.
- Room polygons from canonical `RoomPolygon.polygon`.
- Room names, dimensions and areas from canonical properties/bounds.
- Canonical walls with opening gaps derived from host-wall offsets and widths.
- Door swing/arc symbols and window symbols attached to wall geometry.
- Stair flights and staircase room hatching.
- Level tabs and level-specific visibility.
- Engineering grid, measurement references, dimension lines, north compass and scale bar.
- Zoom, pan, hover, selected and error states.
- Responsive SVG canvas with desktop-oriented toolbars and properties panel.

No decorative approximate room coordinate layer remains in the editor.

---

## 5. Room, wall and opening editing capabilities

Room editing:

- Add room from sidebar template.
- Draw room directly on canvas by dragging.
- Move room by dragging.
- Resize from four corner handles.
- Edit name, room type, width and length in the properties panel.
- Delete room with confirmation.
- Out-of-bound, overlapping and invalid polygons are rejected.

Wall editing:

- Select canonical wall.
- Create partition wall by drawing between snapped points while a room is selected.
- Move wall perpendicular to its axis with room geometry updated canonically.
- Edit endpoints through selection handles.
- Edit thickness and wall type.
- Delete editor-created partitions.
- Shared walls remain canonical and consistently owned.

Opening editing:

- Add door or window by clicking a host wall.
- Select opening.
- Move opening along its host wall by dragging.
- Edit width, height, offset and sill height.
- Change supported opening type.
- Delete opening.
- Host-wall ownership and opening bounds are validated after every edit.

---

## 6. Floor switching

- Level tabs are generated from `cbm.levels`.
- The active level filters rooms, walls, openings and stairs.
- All canvas edit operations pass the selected `level_id`.
- Opening creation and movement stay on the host wall’s level.
- Level-specific tests confirm that editing one level does not mutate another.
- Multi-level CBMs remain subject to M2 staircase-room and stair-connection validation.

---

## 7. Snapping and precision behavior

- Grid snapping uses a 1 ft internal step.
- Endpoint snapping targets nearby canonical wall endpoints.
- Wall creation and endpoint editing snap to model points.
- Room movement and resizing snap coordinates before candidate creation.
- Opening movement snaps along the host wall axis.
- Geometry is clamped to the buildable footprint before validation.
- Snapping cannot bypass validation; invalid candidates are rejected.
- Internal units remain feet and compatible with M1/M2 conventions.

Keyboard support:

- `Escape`: safe deselection and tool reset.
- `Delete` / `Backspace`: delete selected supported element.
- `Ctrl+Z` / `Cmd+Z`: undo.
- `Ctrl+Shift+Z` / `Cmd+Shift+Z`: redo.

---

## 8. Undo/redo implementation

- `createHistory()`, `commitHistory()`, `undoHistory()` and `redoHistory()` manage `{ past, present, future }` canonical snapshots.
- Undo/redo restore full CBM state, not visual-only canvas state.
- Invalid edits never enter history.
- Failed API validation leaves current canonical state and history unchanged.
- History is bounded to 60 snapshots.
- Undo/redo buttons are disabled when no history exists.
- Loading a project resets history and clears selection/validation/dirty state.

---

## 9. Validation enforcement

Every geometry-changing path calls `useCbmEditor.commit()`:

- Canvas room/wall/opening drag and resize.
- Canvas room/wall/opening creation and deletion.
- Sidebar room template creation.
- Sidebar plot-size changes.

Validation layers:

1. Pure frontend validation in `validateCbmDraft()`.
2. Canonical deserialization through `CBMAdapter.deserialize()`.
3. M2 `ArchitecturalGeometryValidator.validate()`.
4. Explicit hard-error rejection with clear feedback.
5. Advisory warnings displayed separately from errors.

Prevented conditions include invalid polygons, zero/negative dimensions, room overlap, out-of-bound rooms, missing or inconsistent walls, orphaned openings, openings outside host walls, invalid level ownership and broken staircase relationships.

---

## 10. Persistence and API integration

Loading:

- `getProject(project_id)` loads saved `floor_plan_data`.
- `data.cbm` is preferred when present.
- Legacy-only saved data is adapted with `fromLegacyPlan()` as a compatibility fallback.
- `applyPlan()` resets editor history and loads the canonical CBM.

Saving:

- `saveProject()` is used for new projects.
- `updateProject(project_id, payload)` is used when a saved project ID is known.
- `floor_plan_data` includes legacy fields plus the canonical `cbm`.
- `saveState` exposes `idle`, `saving`, `saved` and `error` states.
- `dirty` is cleared only after a successful save.
- API failures do not replace or discard unsaved editor state.

No database migration was introduced. The project API has no version/ETag field, so overwrite protection for newer concurrent project state could not be implemented in M4.

---

## 11. Files created and modified

Created for M4:

- `frontend/src/lib/cbmEditor.js`
- `frontend/src/lib/cbmEditor.test.js`
- `frontend/src/hooks/useCbmEditor.js`
- `backend/tests/test_m4_editor_validation.py`
- `NAKSHA_AI_M4_2D_EDITOR_REPORT.md`

Modified for M4:

- `frontend/src/App.jsx`
- `frontend/src/components/FloorPlan2DCanvas.jsx`
- `frontend/src/services/api.js`
- `frontend/package.json`
- `backend/app/routers/plans.py`

Preserved M1/M2/M3 working-tree changes, reports and migration artifacts were not deleted, renamed or rewritten.

---

## 12. Automated test results

Run from `frontend`:

| Command | Result |
|---|---|
| `npm test` | `14 passed`, `0 failed` |
| `npm run lint` | exit `0`; warnings only |
| `npm run build` | successful Vite production build |

Frontend tests cover adapter round-trip, room create/name/type/move/resize/delete, site-dimension scaling, shared walls, wall editing, opening creation/movement/resize/bounds, invalid geometry, level isolation and history undo/redo.

Run from `backend`:

| Command | Result |
|---|---|
| `python -m pytest -q tests/test_m4_editor_validation.py` | `5 passed in 4.06s` |
| `python -m pytest -q` | `140 passed in 32.36s` |
| `python -m compileall -q app tests` | exit `0`, no output |

Backend suites were run sequentially to avoid the known shared SQLite pytest fixture cleanup race.

---

## 13. Build/lint/type-check results

- `npm run lint` completed with exit `0`.
- Lint warnings remain in `LandingPage.jsx` (pre-existing unused imports/variable) and two React `set-state-in-effect` advisories in local input components in `FloorPlan2DCanvas.jsx`.
- `npm run build` completed successfully.
- Vite reported a non-fatal chunk-size warning for the existing single large application bundle.
- No TypeScript typecheck script is configured in this repository.
- `git diff --check` exited `0`; only LF-to-CRLF working-copy warnings were emitted.

---

## 14. Browser/manual verification evidence

No browser, visual, pointer-interaction or manual QA verification was performed during M4. No claim of browser-verified behavior is made. Evidence in this report is limited to automated tests, lint, build, compile and diff checks actually executed.

---

## 15. Known limitations

- Browser/manual visual verification remains `NOT VERIFIED`.
- Live production verification remains `NOT VERIFIED`.
- Editing requires the CBM validation API to be reachable; API failure rejects the candidate edit and preserves unsaved state.
- Existing project persistence has no version/ETag support, so newer concurrent project state cannot be detected before overwrite.
- The sidebar floor-count control remains a generation input; it is not a CBM level-creation/deletion tool. Level switching and level-specific editing use the levels already present in CBM.
- Plot-size changes scale canonical geometry through `updateSiteDimensions()`; a dedicated interactive site-boundary vertex editor is not included.
- Advisory architectural warnings are informative and do not block valid edits.
- Lint advisories listed in section 13 remain non-blocking.
- Duplicate/conflicting `0005` migration artifacts remain deferred to M14.

---

## 16. Git HEAD and working-tree status

- HEAD: `2240d20688c93b7d0c1143f9e091e6c0aeb0320e`
- Branch: `main`
- No commit was created.
- Tracked modifications: M1/M2/M3 backend files plus M4 changes in `plans.py`, `App.jsx`, `FloorPlan2DCanvas.jsx`, `api.js` and `package.json`.
- New M4 files are listed in section 11.
- Pre-existing untracked reports, migration artifacts and roadmap files remain present and preserved.
- No destructive cleanup, delete, rename or historical-report modification was performed.

---

## 17. Confirmation of protected operations not performed

Confirmed: no commit, push, deploy, Vercel/Render operation, database migration, database modification, environment-variable change, secret change, historical-report rewrite/delete/rename, destructive cleanup, or migration-artifact modification/execution occurred during M4.

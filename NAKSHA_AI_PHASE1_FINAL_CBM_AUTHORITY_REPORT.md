# NAKSHA AI — PHASE 1 FINAL CBM AUTHORITY REPORT

**Milestone:** M1 — Canonical Building Model (CBM) Authority
**Repository:** `D:\Quarter04\home-builder-app`
**Branch / HEAD:** `main` / `2240d20688c93b7d0c1143f9e091e6c0aeb0320e`
**Authorization:** `prompts/prompts4.md` — M1 ONLY
**Date:** 2026-11-27
**Verdict:** **PASS**

---

## 1. Executive verdict

M1 acceptance criteria are satisfied. CBM now has a complete versioned schema, deterministic stable IDs, enforced level/host ownership, wall-centric openings, shared-wall canonicalization, and an explicit legacy compatibility mechanism. The legacy adapter no longer relies on stubs, random wall IDs, hardcoded room names, hardcoded wall directions or a default wall. All CBM API paths validate canonical data before use, and `cbm-update` returns canonical serialization.

Evidence: full backend suite `96 passed`; targeted authority suite `14 passed`; compile check exit `0`; no M2+ work started.

---

## 2. Exact files changed

| File | Change |
|---|---|
| `backend/app/models/cbm_schemas.py` | Extended CBM schema with version constants, materials, site identity/boundary/orientation/road metadata, level metadata, wall height/material/shared relationships, room dimensions/furniture/metadata, opening metadata, slabs, ceilings, stair parameters/connections, roof geometry/material, unit/coordinate conventions and supported-version validation. |
| `backend/app/services/cbm_adapter.py` | Replaced lossy adapter with deterministic ID generation, canonical collinear wall splitting/deduplication, stable shared-wall ownership, host-wall resolution from real room edges, explicit legacy compatibility metadata, versioned serialize/deserialize and comprehensive structural validation. |
| `backend/app/services/geometry_validator.py` | Added opening level/host consistency check and positive-width validation. |
| `backend/app/routers/plans.py` | Added `_require_valid_cbm`, applied it to all CBM routes, changed `cbm-update` to return canonical serialization with empty warnings, and used `CBMAdapter.deserialize` for raw CBM payloads. |
| `backend/tests/test_cbm_authority.py` | New schema, adapter, shared-wall, versioning and API test suite (14 tests). |
| `NAKSHA_AI_PHASE1_FINAL_CBM_AUTHORITY_REPORT.md` | New M1 completion report. |

No migration file was created, modified or executed. No historical report was overwritten. No environment, deployment, auth, payment or Flutter file was changed.

---

## 3. CBM entities implemented

`backend/app/models/cbm_schemas.py`:

| Requirement | Implementation | Evidence |
|---|---|---|
| Site | `site_id`, plot dimensions, unit, `boundary`, orientation, `road_access`, setbacks and metadata | `cbm_schemas.py:21-49` |
| Levels | `level_id`, index, name, elevation, height, `floor_to_floor_height`, slab thickness and metadata | `cbm_schemas.py:51-66` |
| Rooms | Stable ID, name/type, polygon, level ownership, area, dimensions, furniture and metadata | `cbm_schemas.py:85-97` |
| Walls | Stable ID, level, start/end, thickness, height, type, material reference, owner/shared relationships and metadata | `cbm_schemas.py:68-83` |
| Openings | Stable ID, wall-centric `wall_id`, level, type, offset, width/height/sill, swing and metadata | `cbm_schemas.py:99-110` |
| Slabs and ceilings | `FloorSlab` and `CeilingPanel` with stable IDs, level, polygon, thickness, material reference and metadata | `cbm_schemas.py:112-130` |
| Staircases | Stable ID, start/target levels, geometry, width, rise/run/treads, `connected_level_ids`, `connection_id` and metadata | `cbm_schemas.py:132-146` |
| Roof | Stable ID, type, overhang/pitch, elevation, polygon, dimensions, material reference and metadata | `cbm_schemas.py:148-159` |
| Materials/metadata | Reusable `MaterialReference` registry with stable IDs and valid references; extensible metadata on every entity | `cbm_schemas.py:13-19,161-177` |
| Versioning | `CBM_SCHEMA_VERSION = "1.1.0"`; supported versions `1.0.0`, `1.1.0`; unsupported versions rejected | `cbm_schemas.py:7-8,162,182-188` |

---

## 4. Stable ID and ownership implementation

- `_stable_id(prefix, *parts)` uses SHA-1 over deterministic JSON parts, so IDs are reproducible and do not change during ordinary serialization/deserialization (`cbm_adapter.py:27-30`).
- Site, wall, slab, ceiling, stair, connection, roof and material IDs are derived from project/level/geometry inputs, not random UUIDs (`cbm_adapter.py:27,55,64,246-566`).
- Room and opening IDs are preserved from legacy input instead of being regenerated (`cbm_adapter.py:246-566`).
- Level IDs are derived from `floor_level` by the `lvl_<index>` convention; opening levels are derived from the matching host room, not hardcoded to `lvl_0` (`cbm_adapter.py:32-35,246-566`).
- `validate_cbm` rejects duplicate IDs in every scope, invalid level ownership for rooms/walls/openings/slabs/ceilings/stairs, invalid material references, invalid shared-room references and mismatched opening/wall levels (`cbm_adapter.py:710-814`).
- Stairs must connect two distinct existing levels and all `connected_level_ids` must exist (`cbm_adapter.py:776-790`).
- Test evidence: `test_stable_ids_survive_serialization_and_conversion`, `test_duplicate_identifiers_rejected`, `test_invalid_level_ownership_rejected` (`test_cbm_authority.py:64,71,134`).

---

## 5. Adapter defects fixed

| Defect from M0 baseline | Fix | Evidence |
|---|---|---|
| Random `uuid4` wall IDs | Replaced with deterministic hash IDs and canonical wall keys | `cbm_adapter.py:27-30,64-144` |
| `pass` stub in `from_cbm` wall-to-room mapping | Removed; host rooms are resolved from legacy metadata, wall owner or shared rooms | `cbm_adapter.py:566-709` |
| Hardcoded `room_name="Living Room"` and `wall_dir="north"` | Removed; values come from `opening.metadata.legacy` or are inferred from actual wall geometry | `cbm_adapter.py:566-709`; `test_cbm_authority.py:147-164` |
| Hardcoded opening level `lvl_0` | Opening level now derives from the matched host room floor | `cbm_adapter.py:246-566` |
| Default fallback wall | Removed; unmapped openings are explicitly warned and skipped instead of being silently attached to an invented wall | `cbm_adapter.py:246-566`; `test_cbm_authority.py:165-176` |
| Furniture loss | Room furniture is stored in `RoomPolygon.furniture` and restored | `cbm_adapter.py:246-566,566-709`; `test_cbm_authority.py:106-133` |
| Legacy `bylaws_report`, `vastu_report`, `impact_summary`, `version`, `disclaimer` loss | Stored in `metadata["legacy_compatibility"]` and restored only as non-canonical fields | `cbm_adapter.py:23,246-566,566-709`; `test_cbm_authority.py:106-133` |
| Stubbed/absent slabs, ceilings, stairs, roof and materials | Generated from levels/site/room geometry with deterministic IDs and material references | `cbm_adapter.py:246-566` |
| Irregular polygons silently approximated | `from_cbm` emits an explicit warning when a legacy bounding rectangle is used | `cbm_adapter.py:566-709` |

Round-trip evidence: `test_legacy_to_cbm_to_legacy_preserves_supported_data` verifies room geometry/type/name/level, furniture, door/window IDs, host-room names, wall directions, positions, widths, warnings and unsupported legacy fields (`test_cbm_authority.py:106-133`).

---

## 6. Shared-wall and opening behavior

- Room and plot boundary edges are first collected as raw segments, then `_canonicalize_wall_records` splits collinear overlapping segments at every shared breakpoint (`cbm_adapter.py:64-144`). This prevents one room's full edge and an adjacent room's partial edge from remaining as two duplicate wall representations.
- Each canonical wall gets a deterministic ID from its level/orientation/line/interval.
- Ownership is deterministic: `owner_room_id` is the first sorted room ID; `shared_with_room_ids` contains the remaining room IDs; `shared_wall_id` equals the wall ID when shared; `is_shared` reflects the relationship (`cbm_adapter.py:310-334`).
- Openings are attached to a real canonical wall segment that contains the opening span; `_find_host_wall` never invents a default wall (`cbm_adapter.py:146-167,246-566`).
- Validation rejects missing hosts, offsets outside the wall, non-positive widths, zero-length walls and host/level mismatches (`cbm_adapter.py:710-814`; `geometry_validator.py:185-212`).
- Test evidence: `test_shared_walls_are_deduplicated_with_stable_identity` and `test_opening_must_fit_host_wall` (`test_cbm_authority.py:94-104,178-201`).

---

## 7. Versioning and serialization design

- Current schema version: `1.1.0`; supported versions: `1.0.0`, `1.1.0` (`cbm_schemas.py:7-8`).
- `CBMAdapter.serialize` emits deterministic JSON-compatible dictionaries via `model_dump(mode="json")` (`cbm_adapter.py:816-818`).
- `CBMAdapter.deserialize` checks the declared version before Pydantic parsing, raises a clear `ValueError` for unsupported versions, constructs the model, and optionally runs full validation (`cbm_adapter.py:820-836`).
- Version `1.0.0` payloads remain accepted; new optional fields are filled by schema defaults and stable IDs/relationships are preserved (`test_cbm_authority.py:203-216`).
- Unsupported future versions are rejected with `Unsupported CBM schema version` (`test_cbm_authority.py:213-216`).
- Compatibility mechanism: a full legacy snapshot is stored under `metadata["legacy_compatibility"]`; only non-canonical fields are restored to legacy output, so stale snapshot values cannot override canonical CBM room/wall/opening data (`cbm_adapter.py:23,246-566,566-709`).
- No destructive migration is performed; legacy projects remain readable through the adapter.

---

## 8. API-level authority changes

`backend/app/routers/plans.py`:

- `_require_valid_cbm` returns HTTP 400 with structured errors from `CBMAdapter.validate_cbm` (`plans.py:49-53`).
- Applied to `cbm-drawings`, `cbm-export-pdf`, `cbm-export-dxf`, `cbm-update`, `cbm-boq` and `cbm-compliance` (`plans.py:176-285`).
- `cbm-update` now returns `"status": "success"`, `"warnings": []`, canonical `CBMAdapter.serialize(cbm)` and the derived legacy plan/estimate (`plans.py:231-250`).
- `cbm-compliance` deserializes raw payloads through `CBMAdapter.deserialize`, converting malformed/unsupported CBM payloads into HTTP 400 (`plans.py:272-292`).
- Existing legacy contracts (`generate`, `recalculate`, `validate-layout`, PDF/DXF legacy exports, project CRUD) were not changed.
- Test evidence: `test_api_accepts_valid_cbm_and_returns_canonical_serialization`, `test_api_rejects_invalid_cbm` (`test_cbm_authority.py:218-236`), plus existing API tests (`test_cbm_editor.py`, `test_boq.py`, `test_bylaws.py`, `test_architectural_drawings.py`).

---

## 9. Tests executed and exact results

| Command | Result |
|---|---|
| `python -m pytest -q tests/test_cbm.py tests/test_cbm_validation.py tests/test_cbm_editor.py tests/test_cbm_3d.py tests/test_architectural_drawings.py tests/test_boq.py tests/test_bylaws.py tests/test_plans.py` | `40 passed in 11.26s` |
| `python -m pytest -q tests/test_cbm_authority.py` | `14 passed in 2.04s` |
| `python -m pytest -q` | `96 passed in 34.43s` |
| `python -m compileall -q app tests` | exit `0`, no output |
| `git diff --check` | exit `0`; only CRLF normalization warnings |
| Backend lint/type config search | No `pyproject.toml`, `setup.cfg`, `mypy.ini`, `.flake8` or `ruff.toml` found under `backend/`; no configured lint/type command run |

No existing test was weakened, skipped or deleted.

---

## 10. Remaining limitations

- M1 establishes CBM authority in schema, adapter and API paths. The web UI still renders/edits legacy state; web editor migration belongs to M4.
- Persisted projects still use `projects.floor_plan_data` legacy JSON; no separate CBM DB column was added. CBM is reconstructible via the adapter and canonical serialization is available through the API. A persistence redesign is not required for M1 and would exceed the approved scope.
- Flutter still has partial CBM helpers and legacy local state; synchronization belongs to M11.
- Deterministic geometry generation, LLM bypass removal, 2D editor, 3D viewer redesign, BOQ implementation, bylaws implementation and credit/payment changes were not started.
- No live production verification was performed.
- Unresolved M0 migration artifacts remain untouched and are deferred to M14.

---

## 11. Database migration requirement

**None for M1.** All M1 changes are application-level schema/adapter/API changes. No SQLAlchemy model, Alembic version, database object, migration history or Neon state was modified. The unresolved duplicate `0005` artifacts from M0 were not resolved, renamed, stamped, executed or deleted.

---

## 12. Confirmation that no M2+ work was started

Confirmed. No geometry candidate generator, constraint optimizer, AI generation algorithm, 2D editor, 3D viewer, landing page, BOQ, bylaws, subscription/payment/auth or Flutter change was made. `geometry_validator.py` was changed only to add M1 opening ownership/width validation, not to implement M2 geometry generation.

---

## 13. Confirmation of Git/deploy/database safety and final status

Confirmed: no commit, push, Vercel/Render deployment, database migration, Neon change, environment-variable change, secret rotation or destructive cleanup occurred. All pre-existing untracked files were preserved.

Final HEAD: `2240d20688c93b7d0c1143f9e091e6c0aeb0320e`

Tracked changes:

```text
 M backend/app/models/cbm_schemas.py
 M backend/app/routers/plans.py
 M backend/app/services/cbm_adapter.py
 M backend/app/services/geometry_validator.py
```

New files:

```text
?? backend/tests/test_cbm_authority.py
?? NAKSHA_AI_PHASE1_FINAL_CBM_AUTHORITY_REPORT.md
```

**M1: PASS — CLOSED. STOP. M2 requires separate authorization.**

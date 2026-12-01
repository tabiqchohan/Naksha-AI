# NAKSHA AI — M3 AI ORCHESTRATION REPORT

**Milestone:** M3 — AI orchestration with mandatory geometry validation
**Repository:** `D:\Quarter04\home-builder-app`
**Branch / HEAD:** `main` / `2240d20688c93b7d0c1143f9e091e6c0aeb0320e`
**Authorization:** `prompts/prompts6.md` — M3 ONLY
**Date:** 2026-11-27
**Verdict:** **PASS**

---

## 1. Executive verdict

M3 acceptance criteria are satisfied. Natural-language requirements are interpreted into a bounded, versioned structured brief; the brief is validated before deterministic geometry generation; generated CBM is validated before any successful response. LLM output has no authority over coordinates, walls, openings, stairs, or CBM geometry.

Evidence: full backend suite `135 passed`; M3 suite `27 passed`; M1 regression `14 passed`; M2 regression `12 passed`; compile check exit `0`; `git diff --check` exit `0` with only pre-existing CRLF warnings.

Live Gemini/Groq connectivity, quota and production cost were not verified; all provider tests use mocked providers.

---

## 2. AI orchestration architecture

Implementation: `backend/app/services/ai_orchestration.py`.

Execution path:

1. `POST /api/v1/plans/generate` or `/api/v1/plans/generate-variants`.
2. `AIEngine.generate_floor_plan()` calls `RequirementsInterpreter.interpret()`.
3. Interpreter treats the user prompt as untrusted input, sanitizes it, detects injection attempts, and produces `ArchitecturalBrief`.
4. `ArchitecturalBrief.to_geometry_brief()` converts only supported fields into the M2 `GeometryBrief`.
5. `GeometryEngine.generate()` remains the sole geometry authority.
6. `ArchitecturalGeometryValidator.validate()` runs before any result is returned.
7. Validated CBM is serialized into the API response as `FloorPlan.cbm`; trace metadata is added as `FloorPlan.request_id` and `FloorPlan.orchestration`.

Architecture rule enforced:

- LLM interprets requirements only.
- Deterministic geometry engine generates all coordinates.
- CBM remains canonical source of truth.
- Geometry validator remains mandatory final authority.

---

## 3. Structured architectural brief schema

Model: `ArchitecturalBrief`, schema version `m3.brief.v1`.

Supported requirement fields:

- `plot_width`, `plot_length`, `plot_category`, `unit`
- `road_facing`, `building_type`, `floors`
- `bedrooms`, `bathrooms`, `living_rooms`, `dining`
- `kitchen_type`, `parking`
- `room_preferences`, `privacy_requirements`, `circulation_preferences`, `site_constraints`
- `additional_instructions`, `style`
- trace fields: `request_id`, `source`, `provider_model`, `warnings`, `conflicts`, `unsupported_requirements`, `missing_fields`, `usage`

Validation controls:

- `extra="forbid"` rejects arbitrary fields.
- Explicit numeric bounds on dimensions, counts and list sizes.
- Required `plot_width` and `plot_length`.
- Missing essential plot dimensions return a clarification error.
- Conflicting plot category/dimensions return an explicit contradiction error.
- Unsupported room requirements such as basement, elevator or swimming pool return clarification errors.
- Stable JSON serialization is covered by tests.

No competing architectural brief model was introduced. The provider response is parsed into the same bounded schema contract; a separate provider DTO was not added.

---

## 4. AI provider integration details

Existing configuration was reused without modification:

- `backend/app/config.py`: `GEMINI_API_KEY`, `GROQ_API_KEY`, `GEMINI_MODEL`, `GROQ_MODEL`.
- Existing SDK dependencies: `google-generativeai==0.4.1`, `groq==0.5.0`.
- No new provider dependency, environment variable, secret, or production configuration was added.

Provider behavior:

- `auto`: Gemini then Groq, when keys are configured.
- Explicit `gemini` or `groq`: that provider only.
- JSON-only system prompt forbids geometry fields.
- Response parsing strips Markdown fences and requires a JSON object.
- Recursive forbidden-key scan rejects coordinates, rooms, walls, openings, polygons, CBM and similar fields.
- Bounded retries: `2` attempts per provider.
- Timeout: `8` seconds via `asyncio.wait_for`.
- Usage/token counts are captured when the SDK exposes them.
- Request IDs are generated and logged without prompt text, keys, or secrets.
- Provider failure is reported as a warning and an explicit `deterministic_fallback` source; no attempt is presented as successful provider interpretation.

No live provider call was made during M3 verification.

---

## 5. Requirements interpretation behavior

`RequirementsInterpreter` supports:

- Normalizing plot presets such as `3 marla`, `5 marla`, `1 kanal`.
- Normalizing `25x45`, `25 by 45`, and metric dimensions to feet.
- Rejecting unsupported units such as yards and inches.
- Extracting road-facing direction, building type, floors, bedrooms, bathrooms, kitchen type, parking, living/dining, room preferences, privacy, circulation and site constraints.
- Detecting contradictory plot dimension/category requirements.
- Detecting prompt injection patterns such as `ignore previous`, `system prompt`, and coordinate assignments.
- Rejecting unsupported structural requirements with clarification messages.

API clarification responses use the existing `detail` convention:

```json
{
  "detail": {
    "errors": ["..."],
    "code": "BRIEF_CLARIFICATION_REQUIRED",
    "request_id": "..."
  }
}
```

---

## 6. GeometryEngine integration

`AIEngine.generate_floor_plan()` now performs:

```text
Interpret request → validate ArchitecturalBrief → to GeometryBrief → GeometryEngine.generate()
→ CBM validation → serialize CBM → FloorPlan response
```

The M2 `GeometryEngine.generate()` path is unchanged in authority:

- build site constraints
- build room constraints
- optimize deterministic candidates
- build canonical walls and openings
- run `ArchitecturalGeometryValidator.validate()`
- reject invalid CBM
- attach generation/validation metadata

`GeometryBrief` still receives only bounded requirement values. Prompt text is carried as descriptive context and never as coordinates.

---

## 7. Proof that LLM coordinates cannot control final geometry

Evidence:

- `ArchitecturalBrief` forbids arbitrary fields; `x`, `y`, `coordinates`, `rooms`, `walls` cannot enter the brief.
- `_parse_provider_json()` recursively rejects forbidden geometry keys before a provider output can be accepted.
- `test_brief_rejects_unsupported_fields` asserts Pydantic rejects geometry fields.
- `test_provider_forbidden_geometry_fields_are_rejected` asserts provider output with `rooms`/`x` is rejected.
- `test_ai_provider_coordinates_cannot_control_geometry` injects coordinates through a mocked provider and confirms fallback plus identical deterministic geometry.
- `test_prompt_injection_is_ignored_and_reported` confirms coordinate-bearing prompt injection produces a warning and does not change room geometry.
- Existing M2 test `test_generation_is_deterministic_and_ignores_raw_coordinate_prompts` still passes.

No LLM-generated coordinate reaches the CBM.

---

## 8. Proof that geometry validation cannot be bypassed

Evidence:

- `AIEngine` has no path that returns a plan without `GeometryEngine.generate()`.
- `GeometryEngine.generate()` raises `GeometryConstraintError` when validation errors exist.
- `test_validation_cannot_be_bypassed` patches the validator and confirms exactly one validation call on the M3 path.
- `test_invalid_geometry_is_rejected` injects an invalid validation result and confirms `GeometryConstraintError`.
- `test_successful_response_contains_validated_cbm` confirms every successful plan has valid serialized CBM.
- `test_variant_generation_uses_same_mandatory_pipeline` confirms all three variants pass through `RequirementsInterpreter` and return validated CBM.
- API routes convert `GeometryConstraintError` and `AIOrchestrationError` into HTTP 400 responses; credits are deducted only after successful generation.

---

## 9. API compatibility results

Preserved:

- `/api/v1/plans/generate`
- `/api/v1/plans/generate-variants`
- Existing `FloorPlan`, `Room`, `Plot` and CBM serialization contracts.
- Existing authentication, ownership, credit check and enrichment behavior.
- Existing M2 geometry tests.
- Existing M1 CBM compatibility.

Added optional response fields:

- `request_id`
- `orchestration`
- `cbm`

These fields are additive and do not break existing clients or export/recalculate endpoints; regression tests pass.

New explicit 400 errors:

- `BRIEF_CLARIFICATION_REQUIRED`
- `AI_PROVIDER_ERROR`

---

## 10. Files created and modified

Created:

- `backend/app/services/ai_orchestration.py`
- `backend/tests/test_m3_ai_orchestration.py`
- `NAKSHA_AI_M3_AI_ORCHESTRATION_REPORT.md`

Modified:

- `backend/app/services/ai_engine.py`
- `backend/app/models/schemas.py`
- `backend/app/routers/plans.py`

Preserved from M1/M2 without M3 rewrite:

- `backend/app/models/cbm_schemas.py`
- `backend/app/services/cbm_adapter.py`
- `backend/app/services/geometry_validator.py`
- `backend/app/services/constraint_engine.py`
- `backend/app/services/layout_optimizer.py`
- `backend/app/services/geometry_validation.py`
- `backend/app/services/geometry_engine.py`
- `backend/tests/test_cbm_authority.py`
- `backend/tests/test_m2_geometry_engine.py`

Untouched:

- `backend/app/config.py`
- `backend/requirements.txt`
- `backend/.env`
- `backend/.env.example`
- Alembic versions and all migration artifacts
- Historical reports and prompts

---

## 11. Test commands and actual results

Run from `backend`:

| Command | Result |
|---|---|
| `python -m pytest -q tests/test_m3_ai_orchestration.py` | `27 passed in 2.65s` |
| `python -m pytest -q` | `135 passed in 28.23s` |
| `python -m compileall -q app tests` | exit `0`, no output |

Run from repository root:

| Command | Result |
|---|---|
| `git diff --check` | exit `0`; only LF-to-CRLF working-copy warnings, no whitespace errors |

Targeted suites were run sequentially to avoid the shared pytest SQLite fixture cleanup race seen when separate targeted suites were launched in parallel.

---

## 12. M1 and M2 regression results

Run sequentially from `backend`:

| Command | Result |
|---|---|
| `python -m pytest -q tests/test_cbm_authority.py` | `14 passed in 2.04s` |
| `python -m pytest -q tests/test_m2_geometry_engine.py` | `12 passed in 2.06s` |

M1 CBM authority and M2 deterministic geometry behavior remain intact.

---

## 13. Known limitations

- Live Gemini/Groq connectivity, quota, model behavior and cost remain `NOT VERIFIED`; standard tests use mocked providers.
- Provider failure currently falls back to the deterministic requirements interpreter with explicit warnings and `deterministic_fallback` source; this is not presented as provider success.
- The deterministic interpreter supports a bounded subset of architectural language; unsupported structural requirements return clarification errors.
- Kitchen, parking, privacy and circulation preferences are captured in the brief, but final room realization remains governed by the M2 deterministic room program.
- Advisory architectural warnings from M2 remain warnings, not hard validation failures.
- Live production verification remains `NOT VERIFIED`.
- Duplicate/conflicting `0005` migration artifacts remain deferred to M14.

---

## 14. Git HEAD and working-tree status

- HEAD: `2240d20688c93b7d0c1143f9e091e6c0aeb0320e`
- Branch: `main`
- No commit was created.

Modified tracked files:

- `backend/app/models/cbm_schemas.py`
- `backend/app/models/schemas.py`
- `backend/app/routers/plans.py`
- `backend/app/services/ai_engine.py`
- `backend/app/services/cbm_adapter.py`
- `backend/app/services/geometry_validator.py`

New M3 files:

- `backend/app/services/ai_orchestration.py`
- `backend/tests/test_m3_ai_orchestration.py`
- `NAKSHA_AI_M3_AI_ORCHESTRATION_REPORT.md`

Pre-existing M2 files and all historical reports remain present and preserved. No clean-up, deletion or rename was performed.

---

## 15. Confirmation of protected operations not performed

Confirmed: no commit, push, deploy, Vercel/Render operation, database migration, database modification, environment-variable change, production secret change, historical-report rewrite, destructive cleanup, or migration-artifact modification/execution occurred during M3.

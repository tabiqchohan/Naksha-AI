# Naksha AI — M8 Bylaws & Location Support Final Report

## 1. Executive verdict

**PASS WITH CONDITIONS**

M8 is implemented and automated verification passes. The conditions are that all active rule values remain **provisional / NOT VERIFIED** because no authoritative government or authority source and effective date were inspected, and browser/manual UI verification was **NOT VERIFIED**.

## 2. Exact scope implemented

Implemented **M8 only — Bylaws & Location Support** from `prompts/prompts11.md`, within `D:\Quarter04\home-builder-app`.

Implemented scope:

- Unified authoritative setback/jurisdiction configuration.
- Source-backed rule database with rule IDs, provenance, source reference, document identifier, rule version, and effective-date status.
- Explicit distinction between unverified provisional rules and verified source-backed rules.
- Deterministic CBM-based compliance evaluation for setbacks, ground coverage, FAR, height, storeys, parking, ventilation, stairs, and habitable-room door access.
- Unsupported-jurisdiction behavior with `NOT_EVALUATED`, missing rule IDs, and no fallback rules.
- Missing-input behavior with explicit `NOT_EVALUATED` checks.
- Backend API integration through the existing CBM compliance route plus a new jurisdictions route.
- Frontend compliance trace modal, sidebar summary panel, disclaimer, persistence, and stale-result handling.
- Focused M8 backend/API/frontend tests and traceability evidence.
- Preservation of M0–M7 behavior, verified by full regression suites.

Not implemented:

- No M9 work.
- No live regulatory verification.
- No official approval, certification, or legal-compliance claim.
- No mobile/Flutter M8 UI feature; existing Flutter suite was regression-tested only.

## 3. Files added and modified

### Added

- `backend/app/bylaws_config.py`
- `backend/app/models/bylaw_schemas.py`
- `backend/tests/test_m8_bylaws.py`
- `frontend/src/components/ComplianceModal.jsx`
- `frontend/src/lib/m8Compliance.js`
- `frontend/src/lib/m8Compliance.test.js`
- `M8_EXECUTION_PLAN.md`
- `M8_BYLAWS_EVIDENCE/generate_evidence.py`
- `M8_BYLAWS_EVIDENCE/m8_supported_report.json`
- `M8_BYLAWS_EVIDENCE/m8_known_violation_report.json`
- `M8_BYLAWS_EVIDENCE/m8_unsupported_report.json`
- `M8_BYLAWS_EVIDENCE/m8_missing_input_report.json`
- `M8_BYLAWS_EVIDENCE/m8_setback_consolidation.json`
- `M8_BYLAWS_EVIDENCE/m8_rule_traceability.json`
- `M8_BYLAWS_EVIDENCE/m8_rule_traceability_table.md`
- `M8_BYLAWS_EVIDENCE/m8_evidence_summary.json`
- `NAKSHA_AI_PHASE8_BYLAWS_FINAL_REPORT.md`

### Modified for M8

- `backend/app/models/cbm_schemas.py`
- `backend/app/services/constraint_engine.py`
- `backend/app/services/geometry_validation.py`
- `backend/app/services/bylaws_engine.py`
- `backend/app/routers/plans.py`
- `frontend/src/App.jsx`
- `frontend/src/components/Sidebar.jsx`
- `frontend/src/components/LandingPage.jsx`
- `frontend/src/services/api.js`

Other modified/untracked files already present from M0–M7 were preserved and not repurposed.

## 4. Jurisdiction and rule architecture

### Configuration

- `backend/app/bylaws_config.py` is the single M8 configuration module.
- Constants:
  - `CONFIG_VERSION = "nakshai.bylaws.config.v1"`
  - `RULE_SET_VERSION = "nakshai.bylaws.rules.v1"`
  - `DEFAULT_JURISDICTION_ID = "pakistan_generic"`
  - `DEFAULT_SETBACKS = {"front": 5.0, "rear": 5.0, "left": 2.5, "right": 2.5}`
- Provenance:
  - `SOURCE_TYPE = "unverified_concept_baseline"`
  - `DOCUMENT_IDENTIFIER = "NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS"`
  - `PROVENANCE = "user_configured_provisional"`
  - `effective_date = "NOT VERIFIED"`

### Supported jurisdiction IDs

- `pakistan_generic`
- `dha_lahore`
- `lda_lahore`
- `cda_islamabad`
- `sbca_karachi`

### Rule IDs

- `M8-SETBACK-FRONT`
- `M8-SETBACK-REAR`
- `M8-SETBACK-LEFT`
- `M8-SETBACK-RIGHT`
- `M8-COVERAGE-GROUND`
- `M8-FAR-MAX`
- `M8-HEIGHT-MAX`
- `M8-STOREYS-MAX`
- `M8-PARKING-PROVISION`
- `M8-VENT-HABITABLE-OPENING`
- `M8-SAFETY-STAIR`
- `M8-SAFETY-ROOM-DOOR`

### Models

`backend/app/models/bylaw_schemas.py` defines:

- `BylawProvenance`
- `ComplianceStatus`
- `BylawRule`
- `JurisdictionRules`
- `ComplianceResult`
- `ComplianceReport`

`ComplianceReport` carries jurisdiction identifiers/status, rule-set version, overall status, checks, missing rules, notes, disclaimer, `compliance_determinable`, `verified_source_backed`, and `legal_approval_claimed=False`. `verified_source_backed` is true only when every evaluated result has `provenance = "verified_source_backed"`; all current reports are false.

## 5. Setback consolidation evidence

Authoritative source: `backend/app/bylaws_config.py::DEFAULT_SETBACKS`.

Active consumers:

- `backend/app/models/cbm_schemas.py::SiteGeometry.setbacks`
- `backend/app/services/constraint_engine.py::SETBACKS`
- `backend/app/services/constraint_engine.py::build_site_constraints`
- `backend/app/services/geometry_validation.py::ArchitecturalGeometryValidator.buildable_bounds`
- `backend/app/bylaws_config.py::JURISDICTIONS`

Evidence artifact: `M8_BYLAWS_EVIDENCE/m8_setback_consolidation.json`

Recorded result:

- `authoritative_source`: `backend/app/bylaws_config.py::DEFAULT_SETBACKS`
- `values`: front `5.0`, rear `5.0`, left `2.5`, right `2.5`
- `runtime_constraint_engine_values`: same values
- `single_source_values_match`: `true`

Pre-M8 conflicting active constants in `SiteGeometry`, `constraint_engine.py`, and `geometry_validation.py` were replaced with imports from the single configuration module. Legacy jurisdiction variants are defined only within the same configuration module as provisional values.

## 6. Rule traceability table

Full machine-readable evidence: `M8_BYLAWS_EVIDENCE/m8_rule_traceability.json` and `M8_BYLAWS_EVIDENCE/m8_rule_traceability_table.md`.

| Rule ID | Jurisdiction | Requirement | Source/reference | Effective date | Implementation location | Test evidence |
|---|---|---|---|---|---|---|
| M8-SETBACK-FRONT | pakistan_generic | >= 5.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-REAR | pakistan_generic | >= 5.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-LEFT | pakistan_generic | >= 3.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-RIGHT | pakistan_generic | >= 3.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-COVERAGE-GROUND | pakistan_generic | <= 75.0% | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-FAR-MAX | pakistan_generic | <= 2.0 | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-HEIGHT-MAX | pakistan_generic | <= 35.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-STOREYS-MAX | pakistan_generic | <= 2 storeys | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-PARKING-PROVISION | pakistan_generic | No parking provision required by provisional baseline | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-VENT-HABITABLE-OPENING | pakistan_generic | Each countable habitable room has at least one window or ventilator opening | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SAFETY-STAIR | pakistan_generic | At least one canonical stair flight when more than one storey is present | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SAFETY-ROOM-DOOR | pakistan_generic | Each countable habitable room has at least one door opening | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-FRONT | dha_lahore | >= 5.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-REAR | dha_lahore | >= 5.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-LEFT | dha_lahore | >= 5.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-RIGHT | dha_lahore | >= 5.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-COVERAGE-GROUND | dha_lahore | <= 70.0% | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-FAR-MAX | dha_lahore | <= 1.8 | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-HEIGHT-MAX | dha_lahore | <= 38.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-STOREYS-MAX | dha_lahore | <= 2 storeys | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-PARKING-PROVISION | dha_lahore | At least one explicit parking/garage area | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-VENT-HABITABLE-OPENING | dha_lahore | Each countable habitable room has at least one window or ventilator opening | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SAFETY-STAIR | dha_lahore | At least one canonical stair flight when more than one storey is present | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SAFETY-ROOM-DOOR | dha_lahore | Each countable habitable room has at least one door opening | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-FRONT | lda_lahore | >= 5.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-REAR | lda_lahore | >= 5.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-LEFT | lda_lahore | >= 5.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-RIGHT | lda_lahore | >= 5.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-COVERAGE-GROUND | lda_lahore | <= 72.0% | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-FAR-MAX | lda_lahore | <= 2.0 | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-HEIGHT-MAX | lda_lahore | <= 35.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-STOREYS-MAX | lda_lahore | <= 2 storeys | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-PARKING-PROVISION | lda_lahore | At least one explicit parking/garage area | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-VENT-HABITABLE-OPENING | lda_lahore | Each countable habitable room has at least one window or ventilator opening | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SAFETY-STAIR | lda_lahore | At least one canonical stair flight when more than one storey is present | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SAFETY-ROOM-DOOR | lda_lahore | Each countable habitable room has at least one door opening | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-FRONT | cda_islamabad | >= 10.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-REAR | cda_islamabad | >= 10.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-LEFT | cda_islamabad | >= 5.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-RIGHT | cda_islamabad | >= 5.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-COVERAGE-GROUND | cda_islamabad | <= 65.0% | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-FAR-MAX | cda_islamabad | <= 1.5 | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-HEIGHT-MAX | cda_islamabad | <= 32.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-STOREYS-MAX | cda_islamabad | <= 2 storeys | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-PARKING-PROVISION | cda_islamabad | At least one explicit parking/garage area | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-VENT-HABITABLE-OPENING | cda_islamabad | Each countable habitable room has at least one window or ventilator opening | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SAFETY-STAIR | cda_islamabad | At least one canonical stair flight when more than one storey is present | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SAFETY-ROOM-DOOR | cda_islamabad | Each countable habitable room has at least one door opening | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-FRONT | sbca_karachi | >= 5.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-REAR | sbca_karachi | >= 5.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-LEFT | sbca_karachi | >= 3.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SETBACK-RIGHT | sbca_karachi | >= 3.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-COVERAGE-GROUND | sbca_karachi | <= 70.0% | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-FAR-MAX | sbca_karachi | <= 2.2 | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-HEIGHT-MAX | sbca_karachi | <= 40.0 ft | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-STOREYS-MAX | sbca_karachi | <= 3 storeys | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-PARKING-PROVISION | sbca_karachi | At least one explicit parking/garage area | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-VENT-HABITABLE-OPENING | sbca_karachi | Each countable habitable room has at least one window or ventilator opening | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SAFETY-STAIR | sbca_karachi | At least one canonical stair flight when more than one storey is present | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |
| M8-SAFETY-ROOM-DOOR | sbca_karachi | Each countable habitable room has at least one door opening | UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; no authoritative government or authority source was inspected. (NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS) | NOT VERIFIED | backend/app/services/bylaws_engine.py::evaluate_cbm | backend/tests/test_m8_bylaws.py |

## 7. CBM compliance-engine behavior

`backend/app/services/bylaws_engine.py::BylawsEngine.evaluate_cbm()` operates on `CanonicalBuildingModel`.

Behavior:

- Deterministic calculations from CBM site, levels, rooms, walls, and openings.
- Statuses are `PASS`, `FAIL`, `WARNING`, and `NOT_EVALUATED`.
- Geometry validation remains separate from legal/bylaw compliance.
- Every check carries rule ID, jurisdiction, requirement, measured value, status, source reference, effective date, provenance, and notes.
- Missing CBM inputs produce `NOT_EVALUATED` for affected checks rather than guessed values.
- Unsupported jurisdictions produce no checks and no fallback.
- All active rules are provisional, so supported reports use:
  - `overall_status = "NOT_DETERMINED"`
  - `compliance_determinable = false`
  - `verified_source_backed = false`
  - `legal_approval_claimed = false`
  - explicit disclaimer.
- No supported or unsupported result displays an overall `COMPLIANT` claim.

Evidence outcomes from `M8_BYLAWS_EVIDENCE/m8_evidence_summary.json`:

- `supported_check_count = 12`
- `supported_overall_status = NOT_DETERMINED`
- `violation_overall_status = NOT_DETERMINED`
- Known-violation statuses:
  - `M8-COVERAGE-GROUND`: `FAIL`
  - `M8-HEIGHT-MAX`: `FAIL`
  - `M8-STOREYS-MAX`: `FAIL`
  - `M8-PARKING-PROVISION`: `PASS`
  - `M8-SAFETY-ROOM-DOOR`: `FAIL`
  - `M8-SAFETY-STAIR`: `FAIL`
  - all four setbacks: `WARNING`
  - `M8-VENT-HABITABLE-OPENING`: `FAIL`
  - `M8-FAR-MAX`: `PASS`
- `unsupported_overall_status = NOT_EVALUATED`
- `unsupported_missing_rule_count = 12`
- `missing_input_not_evaluated_count = 8`

## 8. Unsupported-jurisdiction behavior

For an unconfigured jurisdiction:

- `jurisdiction_status = "UNSUPPORTED"`
- `overall_status = "NOT_EVALUATED"`
- `checks = []`
- `missing_rules` contains all 12 canonical rule IDs.
- No other jurisdiction's rules are applied.
- No fallback pack is used.
- Frontend normalizes this to `NOT EVALUATED` and displays an explicit unsupported message.

Evidence: `M8_BYLAWS_EVIDENCE/m8_unsupported_report.json`.

## 9. API and frontend integration

### Backend API

- Existing `POST /api/v1/plans/cbm-compliance` now returns the rewritten `ComplianceReport`.
- Added `GET /api/v1/plans/bylaws/jurisdictions` returning `BylawsEngine.jurisdictions()`.
- Existing `GET /api/v1/plans/bylaws/packs` preserved through enriched `BylawsEngine.packs()`.
- Legacy `/plans/bylaws-packs` behavior preserved for M0–M7 compatibility.

### Frontend

- `frontend/src/services/api.js`
  - `evaluateCbmCompliance(cbm, jurisdictionId)`
  - `getComplianceJurisdictions()`
- `frontend/src/lib/m8Compliance.js`
  - request builder, status normalizer, report normalizer, summary, and claim-suppression helpers.
- `frontend/src/components/ComplianceModal.jsx`
  - displays disclaimer, jurisdiction, rule counts, source/effective date/provenance table, unsupported message, missing rules, notes, and re-run action.
- `frontend/src/components/Sidebar.jsx`
  - displays compliance summary, trace action, check action, and disclaimer.
- `frontend/src/App.jsx`
  - stores compliance reports, opens the modal, checks compliance with authentication, clears stale results after successful CBM commits, and persists compliance data in saved plans.
- `frontend/src/components/LandingPage.jsx`
  - removed misleading `100% Compliant` marketing claim and replaced it with traceable/provisional wording.

## 10. Exact test commands and results

Commands were run from the repository root unless a working directory is stated.

| Command | Working directory | Result |
|---|---|---|
| `python M8_BYLAWS_EVIDENCE\generate_evidence.py` | repository root | exit `0`; generated 7 evidence artifacts plus summary |
| `python -m compileall -q app tests; if ($?) { python -m pytest -q }` | `backend` | `175 passed in 37.76s` |
| `python -m pytest -q tests/test_bylaws.py tests/test_m2_geometry_engine.py` | `backend` | `16 passed in 2.76s` |
| `python -m pytest -q tests/test_m8_bylaws.py tests/test_bylaws.py` | `backend` | `13 passed in 2.68s` |
| `npm test` | `frontend` | `tests 37`, `pass 37`, `fail 0`, `duration_ms 731.2267` |
| `npm run lint; if ($?) { npm run build }` | `frontend` | lint exit `0` with 5 pre-existing warnings; Vite build succeeded in `913ms` with chunk-size warning |
| `flutter test` | `mobile` | `All tests passed!` — 40 tests |
| `git diff --check` | repository root | exit `0`; CRLF replacement warnings only |

Generated evidence hashes are recorded in `M8_BYLAWS_EVIDENCE/m8_evidence_summary.json`.

## 11. M1–M7 regression results

- Full backend suite: `175 passed in 37.76s`, covering M1–M7 and new M8 tests.
- Legacy bylaw + M2 geometry focused suite: `16 passed in 2.76s`.
- Frontend Node tests: `37 pass / 0 fail`, including M1–M7 boundary, CBM, editor, 3D, drawings, BOQ, and new M8 helper tests.
- Frontend production build succeeded.
- Flutter test suite: 40 tests passed.
- M6/M7 evidence directories preserved.
- `NAKSHA_AI_PHASE7_BOQ_FINAL_REPORT.md` preserved.
- No M1–M7 test was deleted, skipped, weakened, or modified to obtain a passing result.

## 12. Manual/browser verification status

**NOT VERIFIED**

No browser/manual workflow review was performed. Automated tests and a successful production build were completed, but they do not prove visual or production behavior.

No live regulatory verification was performed. No authoritative government/authority source or effective date was inspected.

## 13. Known limitations and unresolved conditions

- All rule values are provisional and marked `NOT VERIFIED`; they are not official bylaws.
- No source URL was invented or used.
- Effective dates are unknown, so no rule can be presented as currently verified law.
- Overall status is `NOT_DETERMINED` even when individual checks pass or fail.
- Parking, ventilation, stair, and door rules are simplified canonical-CBM proxies, not complete code review.
- Unsupported jurisdictions intentionally cannot be evaluated.
- Browser/manual UI verification remains outstanding.
- API integration was exercised through tests, not a deployed live environment.
- The existing chunk-size warning in `npm run build` remains pre-existing and non-blocking.
- Lint warnings remain pre-existing in `LandingPage.jsx` and `FloorPlan2DCanvas.jsx`; no new M8 lint warning remains.

## 14. Explicit confirmation that protected operations were not performed

Confirmed:

- No Git commit or amend.
- No Git push.
- No pull request.
- No Vercel or Render deployment.
- No migration executed or modified.
- No production database data or schema change.
- No environment variable or secret change.
- No destructive cleanup.
- No historical report deleted, renamed, overwritten, or rewritten.
- No approved roadmap modification.
- No M9 implementation.
- No migration artifact modification, including conflicting `0005` files.
- No mobile/Flutter source modification for M8.

## 15. Git HEAD and working-tree status

- Git HEAD: `2240d20688c93b7d0c1143f9e091e6c0aeb0320e`
- Working tree:
  - modified files: `19`
  - untracked entries: `188`
  - total changed entries: `207`
- No commit was made.
- `git diff --check` reported CRLF replacement warnings only.

## Final stop condition

M8 implementation, verification, evidence generation, and reporting are complete. Per `prompts/prompts11.md`, implementation work stops here. M9 is not started. Wait for separate explicit owner authorization before any further milestone work.

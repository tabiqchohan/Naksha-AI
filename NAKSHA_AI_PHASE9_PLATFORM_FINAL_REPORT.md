# Naksha AI — M9 Platform Security, Project Revisions & Collaboration Final Report

## 1. Executive verdict

**PASS WITH CONDITIONS**

All M9 acceptance criteria were implemented and verified with automated tests. Conditions: browser/manual multi-user verification was **NOT VERIFIED** in this environment, and automated tests are not proof of live production security.

## 2. Exact scope implemented

Implemented **M9 only — Platform Security, Project Revisions & Collaboration** from `prompts/prompts12.md`, within `D:\Quarter04\home-builder-app`.

Implemented scope:

- Authenticated identity derivation from validated JWT credentials only.
- Owner-derived profile update and user credit usage history.
- Server-side project ownership enforcement for project CRUD, revision history, restore, duplicate, CBM/BOQ/compliance/export references, and WebSocket access.
- Versioned CBM persistence with revision counter, metadata, snapshots, history, restore, duplicate, and conflict detection.
- Revision-aware web save/update flow with server-confirmed revision state and explicit stale-session cleanup.
- Authenticated WebSocket collaboration with project ownership checks, message validation, revision conflicts, broadcast authorization, and disconnect cleanup.
- Administrative account/access and project moderation actions with immutable audit records.
- Auditable administrative credit adjustments through the existing credit ledger.
- Focused M9 backend/frontend tests and machine-readable evidence.
- Preservation of M0–M8 behavior, verified by full regression suites.

Not implemented:

- No M10 work.
- No credit-generation ledger rewiring, pricing, plan, subscription, or credit-cost changes.
- No migrations, production DB changes, environment changes, deploy, commit, push, or PR.
- No live production or browser/manual multi-user verification.

## 3. Files added and modified

### Added for M9

- `backend/app/services/project_revision_service.py`
- `backend/tests/test_m9_platform.py`
- `frontend/src/lib/m9Platform.js`
- `frontend/src/lib/m9Platform.test.js`
- `M9_EXECUTION_PLAN.md`
- `M9_PLATFORM_EVIDENCE/generate_evidence.py`
- `M9_PLATFORM_EVIDENCE/m9_source_manifest.json`
- `M9_PLATFORM_EVIDENCE/m9_acceptance_matrix.json`
- `M9_PLATFORM_EVIDENCE/m9_acceptance_matrix.md`
- `M9_PLATFORM_EVIDENCE/m9_evidence_summary.json`
- `NAKSHA_AI_PHASE9_PLATFORM_FINAL_REPORT.md`

### Modified for M9

- `backend/app/models/auth_schemas.py`
- `backend/app/routers/auth.py`
- `backend/app/routers/projects.py`
- `backend/app/routers/plans.py`
- `backend/app/routers/collaboration.py`
- `backend/app/routers/admin.py`
- `frontend/src/App.jsx`
- `frontend/src/services/api.js`

Other modified and untracked files from M0–M8 were preserved and not repurposed.

## 4. Authentication and authorization changes

- `backend/app/auth/dependencies.py` and `backend/app/auth/auth_utils.py` remain the authoritative identity sources.
- Project and admin routes derive identity from validated JWT `sub`; no client-supplied user ID is accepted as ownership proof.
- Added `PATCH /api/v1/auth/me`:
  - requires current password;
  - validates email/username uniqueness case-insensitively;
  - updates `full_name`;
  - resets verification and issues a new verification token when email changes.
- Added `GET /api/v1/auth/me/credits/history`:
  - authenticated user only;
  - returns `balance`, `ledger`, and `usages` filtered by `current_user.id`.
- Added frontend stale-session cleanup:
  - invalid/expired token responses clear `nakshai_token` and `nakshai_user`;
  - startup `GET /auth/me` clears stale local auth state on failure;
  - `401` responses reopen authentication UI.

Evidence: `M9_PLATFORM_EVIDENCE/m9_acceptance_matrix.md`, criterion 1; `backend/tests/test_m9_platform.py::test_m9_authentication_and_profile_security`.

## 5. Project ownership audit

Ownership is enforced at the backend service/API boundary through `_owned_project`, `_authorize_project_reference`, and explicit admin authorization.

Audited M9 project access paths:

- `POST /api/v1/projects/save` — authenticated owner only.
- `GET /api/v1/projects/list` — filtered by `Project.user_id == current_user.id`.
- `GET /api/v1/projects/{project_id}` — owner-only `404` when not found for user.
- `PUT /api/v1/projects/{project_id}` — owner-only, revision-checked.
- `GET /api/v1/projects/{project_id}/revisions` — owner-only.
- `GET /api/v1/projects/{project_id}/revisions/{revision}` — owner-only.
- `POST /api/v1/projects/{project_id}/revisions/{revision}/restore` — owner-only.
- `POST /api/v1/projects/{project_id}/duplicate` — owner-only.
- `DELETE /api/v1/projects/{project_id}` — owner-only.
- `plans.py` saved-project references for CBM updates, validation, estimates, downloads, BOQ, compliance, and exports now resolve to explicit `401`/`403` decisions where an authenticated or anonymous caller supplies a saved project ID.
- Export metadata rejects cross-user saved-project references.
- WebSocket connections require authentication and reject cross-user project access with close code `4403`.
- Admin project moderation is explicitly admin-only and audited.

Cross-user retrieval, modification, deletion, revision-history access, duplication, and export access are covered by `backend/tests/test_m9_platform.py::test_m9_project_ownership_and_idor_protection`.

## 6. CBM persistence and revision architecture

Implemented in `backend/app/services/project_revision_service.py` without a schema change.

- Revision state is stored in existing `Project.floor_plan_data` JSON:
  - `revision`
  - `revisions`
  - `last_saved_at`
  - `last_actor`
- `INITIAL_REVISION = 1`.
- Every successful create, update, restore, duplicate, or WebSocket CBM save receives a server-generated revision.
- `validate_payload_cbm()` validates canonical CBM through `CanonicalBuildingModel` and `CBMAdapter.validate_cbm()` when CBM data is present.
- `assert_expected_revision()` rejects stale updates with `409` and structured detail:
  - `message`
  - `expected_revision`
  - `current_revision`
- `prepare_saved_payload()` strips prior revision arrays before snapshotting, preventing nested history growth.
- `revision_snapshot()` reproduces the stored canonical payload for the requested revision.
- Revision metadata records revision number, project ID, actor, timestamp, and change metadata.
- Failed saves do not increment revision because persistence happens only after validation and conflict checks.

Evidence: `backend/tests/test_m9_platform.py::test_m9_revision_conflict_history_restore_and_duplicate`.

## 7. Web update endpoint/client integration

- Backend:
  - `PUT /api/v1/projects/{project_id}` accepts `expected_revision`.
  - Successful updates return server-confirmed `project_id` and `revision`.
  - Stale revisions return `409`.
  - Invalid CBM returns `400` and leaves the current revision unchanged.
- Frontend:
  - `frontend/src/services/api.js` adds revision-aware project helpers:
    - `getProjectRevisions`
    - `getProjectRevision`
    - `restoreProjectRevision`
    - `duplicateProject`
    - `getMyCreditHistory`
  - API errors now carry HTTP status.
  - `frontend/src/App.jsx` tracks `projectRevision`, sends `expected_revision`, accepts only responses with a confirmed positive revision, handles `409` with an explicit conflict message, and does not mark saves as successful on failure.
  - Reloading a project restores server revision state.
  - Legacy save payload fields and CBM state are preserved through `buildRevisionAwareSavePayload()`.

Evidence: `frontend/src/lib/m9Platform.test.js`; `backend/tests/test_m9_platform.py`.

## 8. WebSocket security and collaboration behavior

`backend/app/routers/collaboration.py` was hardened.

- Validated token sources:
  - `Authorization: Bearer <token>`
  - `Sec-WebSocket-Protocol` with `bearer` or `access_token`
  - query `token`
- No client user ID is trusted.
- Unauthenticated or invalid-token connections close with `4401`.
- Missing project or cross-user project connections close with `4403`.
- Accepted message types:
  - `ping`
  - `presence`
  - `cbm_update`
- Messages are size-limited, JSON-validated, and object-validated.
- `cbm_update` requires `expected_revision`.
- Every update rechecks project ownership before persistence.
- Successful updates persist through `prepare_saved_payload()`, return a confirmed revision to the sender, and broadcast sanitized JSON only to authorized project connections.
- Disconnected and stale sockets are removed by `ConnectionManager`.

Evidence: `backend/tests/test_m9_platform.py::test_m9_websocket_authentication_and_cross_user_rejection` and `test_m9_websocket_revision_aware_updates_and_cleanup`.

## 9. Conflict and reconnection handling

- HTTP stale updates return `409` with expected/current revisions.
- WebSocket stale updates return `_message_error("REVISION_CONFLICT", ...)` with `current_revision` and `expected_revision`.
- WebSocket updates without `expected_revision` return `REVISION_REQUIRED`.
- Invalid CBM updates are rejected and do not modify project state.
- Reconnection does not grant a fresh baseline: a stale `expected_revision` after reconnect produces `REVISION_CONFLICT` and cannot overwrite the newer revision.
- Frontend conflict handling prevents false success state.

Evidence: `backend/tests/test_m9_platform.py::test_m9_revision_conflict_history_restore_and_duplicate` and `test_m9_websocket_revision_aware_updates_and_cleanup`.

## 10. Administrative audit implementation

- `get_current_admin_user()` protects all admin routes used in M9.
- `log_admin_action()` supports optional idempotent request IDs and rejects reused audit references with `409`.
- Added audited administrative operations:
  - `POST /api/v1/admin/users/{user_id}/access` → `UPDATE_ACCOUNT_ACCESS`
  - `POST /api/v1/admin/projects/{project_id}/moderate` → `MODERATE_PROJECT`
  - existing `POST /api/v1/admin/users/{user_id}/adjust-credits` → `ADMIN_CREDIT_ADJUSTMENT`
- Audit records contain actor ID, action type, target, previous/new values, reason, request ID, and timestamp.
- `AdminAuditLog` immutability hooks remain unchanged.
- No passwords, secrets, or tokens are written to audit records.

Evidence: `backend/tests/test_m9_platform.py::test_m9_admin_audit_and_credit_adjustment`.

## 11. Credit history and adjustment implementation

- `GET /api/v1/auth/me/credits/history` returns the authenticated user's ledger and usage records.
- `GET /api/v1/admin/users/{user_id}/credits` now exposes enriched ledger/usage fields for authorized administrators.
- Administrative adjustments continue through `CreditService.admin_adjustment()`:
  - admin-only endpoint;
  - actor ID embedded in ledger description;
  - reason required;
  - reference ID idempotency enforced by existing immutable `CreditLedger` entry;
  - matching `AdminAuditLog` record created.
- No pricing, credit costs, subscription plans, closed-testing policy, or generation ledger wiring was changed.

Evidence: `backend/tests/test_m9_platform.py::test_m9_admin_audit_and_credit_adjustment`.

## 12. Database/migration safety statement

- No migration was created, modified, stamped, executed, deleted, or renamed.
- No production database schema or data was changed.
- No Neon/production database was accessed or modified.
- No environment variable or secret was changed.
- Revision history uses existing `Project.floor_plan_data` JSON, avoiding schema changes.
- Existing conflicting historical `0005` migration artifacts were left untouched.

## 13. Security test matrix and outcomes

Machine-readable evidence: `M9_PLATFORM_EVIDENCE/m9_acceptance_matrix.json` and `M9_PLATFORM_EVIDENCE/m9_acceptance_matrix.md`.

| # | Requirement | Outcome |
|---|---|---|
| 1 | Protected account and profile operations enforce authentication | PASS |
| 2 | All project operations enforce ownership/authorization | PASS |
| 3 | Cross-user project access is denied | PASS |
| 4 | Unauthenticated WebSocket connections are rejected | PASS |
| 5 | Cross-user WebSocket project access is rejected | PASS |
| 6 | Unauthorized collaboration messages cannot modify or expose project state | PASS |
| 7 | Every successful project save increments its revision | PASS |
| 8 | Reloading a saved revision restores identical canonical CBM data | PASS |
| 9 | Stale concurrent updates are rejected or handled explicitly | PASS |
| 10 | Reconnection cannot silently overwrite newer revisions | PASS |
| 11 | Administrative audit records are protected and attributable | PASS |
| 12 | Credit usage history is consistent with the existing ledger | PASS |
| 13 | Administrative credit adjustments require authorization and produce audit records | PASS |
| 14 | Existing M1–M8 functionality remains regression-tested | PASS |

## 14. Full M1–M8 regression results

- Backend full suite: `181 passed` — includes all existing M1–M8 backend tests plus 6 new M9 tests.
- Frontend suite: `41 tests`, `41 pass`, `0 fail` — includes M6/M7/M8 test suites plus 4 new M9 helper tests.
- Flutter suite: `39 tests passed` — API compatibility regression.
- Frontend lint: exit `0`; 5 pre-existing warnings remain, no M9 warnings.
- Frontend production build: successful; only pre-existing chunk-size warning.
- Backend compile: successful.
- `git diff --check`: exit `0`; only LF/CRLF replacement warnings.

## 15. Exact test commands and results

| Command | Working directory | Result |
|---|---|---|
| `python -m compileall -q app tests` | `backend` | PASS; no output |
| `python -m pytest -q tests/test_m9_platform.py` | `backend` | PASS; `6 passed in 8.37s` |
| `python -m pytest -q` | `backend` | PASS; `181 passed in 44.95s` |
| `npm test` | `frontend` | PASS; `41 tests`, `41 pass`, `0 fail` |
| `npm run lint` | `frontend` | PASS; exit `0`, 5 pre-existing warnings |
| `npm run build` | `frontend` | PASS; built in `1.73s`, chunk-size warning |
| `flutter test` | `mobile` | PASS; `39 tests passed` |
| `python M9_PLATFORM_EVIDENCE\generate_evidence.py` | repository root | PASS; evidence summary generated |
| `git diff --check` | repository root | PASS; exit `0`, CRLF warnings only |

## 16. Manual/browser verification status

**NOT VERIFIED**

Not performed in this environment:

- live User A vs User B project access in browser;
- live multi-user collaboration session;
- live browser restore/reload of a saved revision;
- live concurrent browser updates;
- live credit-history UI verification;
- live admin UI audit verification;
- live production database or deployed API verification.

Automated tests demonstrate API/service/contract behavior only.

## 17. Remaining limitations and conditions

- Browser/manual multi-user verification remains `NOT VERIFIED`.
- Revision history is stored in `Project.floor_plan_data` JSON, not a dedicated relational table, because migrations are prohibited in M9.
- Legacy callers that omit `expected_revision` still receive the legacy increment behavior; revised web clients always send it.
- WebSocket authorization is project-bound; no separate project-room subscription protocol was introduced.
- Credit-generation ledger wiring remains M10 scope and was intentionally not changed.
- Automated tests are not proof of live production security.

## 18. Git HEAD and working-tree status

- Git HEAD: `2240d20688c93b7d0c1143f9e091e6c0aeb0320e`
- Working tree after this report: modified `24`, untracked `193`, total `217`.
- Uncommitted M0–M8 and repository artifacts were preserved.

## 19. Explicit confirmation of protected operations not performed

No protected operations were performed:

- no commit or amend;
- no push;
- no pull request;
- no Vercel/Render deploy;
- no migration creation, modification, stamping, or execution;
- no production database or environment/secret changes;
- no destructive cleanup;
- no deletion, rename, or rewrite of historical reports or approved roadmaps;
- no pricing, credit-cost, subscription, or closed-testing policy changes;
- no M10 or later milestone implementation.

Evidence-linked completion presented. Implementation stops here pending separate explicit owner authorization.

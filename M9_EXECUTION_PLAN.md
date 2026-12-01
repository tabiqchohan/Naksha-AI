# Naksha AI — M9 Evidence-Based Execution Plan

## Authoritative scope

- `prompts/prompts12.md:1-362`
- `NAKSHA_AI_MASTER_ROADMAP.md:525-586`
- `NAKSHA_AI_FINAL_IMPLEMENTATION_ROADMAP_DRAFT.md:127-136`

## Evidence baseline

- Auth/JWT/profile:
  - `backend/app/auth/dependencies.py:13-40`, `backend/app/auth/auth_utils.py:10-62`, `backend/app/routers/auth.py:82-192`.
  - Owner identity is derived from validated JWT `sub`; no client owner ID is accepted by project routes.
  - Gaps: no profile update, no invalid/expired-token regression coverage, no global stale-session cleanup.
- Project persistence:
  - `backend/app/models/project_models.py:7-25`, `backend/app/routers/projects.py:31-89`.
  - CRUD ownership is present, but there is no revision field, history, conflict response, duplicate endpoint, restore path, or CBM validation on save.
- CBM/BOQ/compliance/export:
  - `backend/app/routers/plans.py:77-99,274-536`.
  - Most saved-project operations check ownership, but several paths only check conditionally and can process client-supplied project IDs without a definitive authorization decision.
- WebSocket:
  - `backend/app/routers/collaboration.py:1-43`.
  - Fully unauthenticated; raw project ID room; unvalidated raw-message broadcast; no ownership, revision, conflict, reconnection, or cleanup policy.
- Admin/audit:
  - `backend/app/routers/admin.py:18-299`, `backend/app/models/monetization_models.py:122-145`.
  - Existing admin gate, audit model, plan-update and credit-adjustment audit entries.
  - Gaps: no account/access/project/permission administrative actions with audit.
- Credits:
  - `backend/app/services/credit_service.py:11-210`, `backend/app/routers/admin.py:160-208`.
  - Ledger and adjustment idempotency exist; no user-facing credit usage history.
  - Generation ledger wiring is explicitly M10 scope (`NAKSHA_AI_FINAL_IMPLEMENTATION_ROADMAP_DRAFT.md:138-147`) and will not be changed in M9.

## Implementation sequence

1. **Revision persistence without schema migration**
   - Store revision state inside existing `Project.floor_plan_data` JSON: `revision`, `revisions`, `last_saved_at`, `last_actor`.
   - Add `backend/app/services/project_revision_service.py` for normalization, increment, history records, conflict checks, and restoration copies.
   - Preserve legacy `floor_plan_data` that lacks revision fields.

2. **Project endpoint hardening**
   - Extend `backend/app/routers/projects.py`:
     - return server-confirmed `revision`;
     - accept `expected_revision` and return `409` on stale updates;
     - validate canonical CBM when present;
     - add revision history/retrieve/restore and duplicate endpoints;
     - keep all project ownership checks server-side.

3. **CBM/export/BOQ/compliance ownership tightening**
   - Extend existing `plans.py` ownership helpers so any saved `project_id` presented by an authenticated or anonymous caller resolves to a definitive 401/403/404 decision.
   - Preserve legitimate stateless operations on unsaved CBM payloads.

4. **Web client integration**
   - Add revision-aware API helpers to `frontend/src/services/api.js`.
   - Track server revision in `frontend/src/App.jsx`; send `expected_revision`; handle `409`; only mark saved after a confirmed revision.
   - Clear stale web auth state on invalid/expired-token responses.

5. **WebSocket security**
   - Replace `backend/app/routers/collaboration.py` with authenticated, ownership-checked connection handling.
   - Accept only validated JWTs from Authorization header, WebSocket subprotocol, or `token` query parameter; never accept a client user ID as identity.
   - Validate JSON message schemas, enforce per-message authorization and revision checks, broadcast only sanitized authorized messages, and clean up dead/disconnected sockets.
   - Reject stale reconnection updates with explicit conflict responses.

6. **Profile, admin audit, and credit history**
   - Add owner-derived `PATCH /auth/me` for profile updates.
   - Add admin account/access and project administrative actions with `AdminAuditLog` entries.
   - Add `GET /auth/me/credits/history` backed by `CreditLedger` and `CreditUsage` only.
   - Preserve pricing, plans, subscription policy, credit costs, and closed-testing controls.

7. **Tests and evidence**
   - Add focused M9 backend tests for auth/profile, cross-user project access, revisions/conflicts, duplicate/history/restore, WebSocket security, admin audit, and credit history.
   - Add frontend tests for revision-aware save-state helpers and stale-session cleanup.
   - Run full backend, frontend, Flutter, lint, build, compile, and diff checks.
   - Generate `NAKSHA_AI_PHASE9_PLATFORM_FINAL_REPORT.md` and stop.

## Safety constraints

- No migration creation/execution/modification.
- No production DB or env changes.
- No destructive cleanup.
- No historical report/roadmap changes.
- No pricing/credit-cost/subscription-policy changes.
- No commit, push, PR, deploy, or M10 work.

# NAKSHA AI — FINAL IMPLEMENTATION ROADMAP DRAFT

**Status:** APPROVED — implementation roadmap. Owner approval is recorded in `prompts/prompts3.md`; M0 closure is recorded in `NAKSHA_AI_M0_BASELINE_CLOSURE_REPORT.md`. The existing filename is preserved by instruction.
**Scope baseline:** `NAKSHA_AI_MASTER_ROADMAP.md` remains the authoritative approved scope baseline; this document does not replace it.
**Basis:** `NAKSHA_AI_MASTER_ROADMAP.md` (approved baseline), `NAKSHA_AI_COMPLETE_FORENSIC_AUDIT_REPORT.md`, `NAKSHA_AI_ROADMAP_RECONCILIATION_REPORT.md`, and verified repository state at HEAD `2240d20`
**Direction (owner-approved):** web-first premium platform; Flutter companion on the same CBM and geometry engine; LLM interprets requirements, deterministic geometry/validation enforces constraints; CBM is the single source of truth for 2D, 3D, editing, validation, BOQ, drawings and exports.
**Approved / M0 closed:** 2026-11-27

## Scope control

- Milestone IDs M0–M17 map **one-to-one to original Phases 0–17**. No new product phase is introduced.
- **Approved M0 correction:** M0 does not repeat the broad forensic audit. The 12 findings in `NAKSHA_AI_ROADMAP_RECONCILIATION_REPORT.md` §2 are the implementation baseline evidence; M0 closes by recording them, not by re-auditing.
- **Approved evidence-preservation rule:** historical reports and contradictory claims remain preserved as historical records. No old report is deleted, renamed, overwritten or rewritten to make its claims agree with current evidence; contradictions are indexed, not erased.
- **Approved migration-artifact rule:** conflicting migration artifacts are only inventoried and assessed. No migration or database artifact may be deleted, renamed, stamped, executed or modified under this milestone.
- Preserve working systems: JWT auth, FastAPI routers, health/CORS/security headers/rate limiting, project CRUD, payment/webhook scaffolding, admin APIs, Shapely CBM validator, credit ledger engine, Three.js lighting/camera work, React component structure, Flutter secure-storage/auth flows.
- Do not rewrite React/Vite, FastAPI, SQLAlchemy/Alembic, Three.js, Flutter or payment providers.
- No commit, push, deploy, migration execution, environment change or production data operation is authorized by this document.
- Each milestone ends with a PASS / PASS WITH CONDITIONS / FAIL decision and an evidence-linked report, per roadmap §22.

## Dependency order at a glance

`M0 → M1 → M2 → M3 → {M4, M8} → M5 → M6 → M7 → M9 → M10 → M11 → M12 → M13 → M14 → M15 → M16 → M17`

M4 and M8 share M1–M3 as prerequisites and can run in parallel after M3. M15–M17 are business-operations workstreams that may prepare in parallel but close only after M14.

---

## M0 — Baseline closure (original Phase 0) — CLOSED: PASS

- **Objective:** Close M0 using the existing forensic audit and roadmap reconciliation evidence. Do not repeat the broad audit; the 12 verified findings are the implementation baseline.
- **Exact scope:** Record the approved scope and milestone sequence; adopt the 12 reconciliation findings as baseline; document production-verification gaps; inventory (only) migration-artifact risks and safe next steps; state M1 acceptance criteria and dependencies; mark this roadmap approved; preserve all historical reports and untracked work. No feature work, no source/config/DB/env changes.
- **Dependencies:** None beyond existing approved evidence (`prompts/prompts3.md` authorizes closure). M1 remains blocked until a separate instruction is received.
- **Relevant files/modules:** `NAKSHA_AI_MASTER_ROADMAP.md`, `NAKSHA_AI_COMPLETE_FORENSIC_AUDIT_REPORT.md`, `NAKSHA_AI_ROADMAP_RECONCILIATION_REPORT.md`, this approved roadmap, root `NAKSHA_AI_PRODUCTION_DATABASE_*` artifacts (inventory only).
- **Implementation sequence (completed):** (1) read and preserve the three authoritative documents; (2) apply the three approved corrections above; (3) mark the roadmap approved while keeping the original filename and master roadmap authoritative; (4) write `NAKSHA_AI_M0_BASELINE_CLOSURE_REPORT.md`; (5) run read-only verification checks.
- **Measurable acceptance criteria:** Closure report documents all five required items; all 12 baseline findings are carried forward without re-audit; historical reports and untracked files are unchanged; no migration/database/env/source modification; master roadmap unchanged; M1 acceptance criteria and dependencies stated; verdict PASS.
- **Automated and manual tests:** Read-only checks only — `git status --short --untracked-files=no`, `git rev-parse HEAD`, file-existence checks. Prior audit command outputs remain the recorded evidence and were not re-run.
- **Completion evidence:** `NAKSHA_AI_M0_BASELINE_CLOSURE_REPORT.md` (this milestone's sole new evidence document).

## M1 — CBM authority (original Phase 1)

- **Objective:** Make the Canonical Building Model the single authoritative representation and repair the lossy adapter.
- **Exact scope:** Complete CBM entities (site, levels, room polygons, walls, slabs, ceilings, stairs, roof, openings, materials, metadata); stable IDs; wall-centric openings; level ownership; lossless legacy compatibility; versioning/migration strategy; no duplicate shared walls.
- **Dependencies:** M0.
- **Relevant files/modules:** `backend/app/models/cbm_schemas.py:4-88`, `backend/app/services/cbm_adapter.py:16-276`, `backend/app/services/geometry_validator.py:91-307`, `backend/app/routers/plans.py:169-288`, `backend/tests/test_cbm*.py`.
- **Implementation sequence:** (1) extend schema for slabs/stairs/levels; (2) replace `pass` stub and hardcoded `room_name="Living Room"` / `wall="north"` / `lvl_0` in adapter; (3) implement wall dedup and shared-wall logic; (4) implement versioned serialization and migration from legacy blobs; (5) tests.
- **Measurable acceptance criteria:** Round-trip legacy→CBM→legacy preserves room, wall, level and opening binding with zero loss; every wall/room/opening belongs to a valid level; every opening fits its host wall; no duplicate shared walls; adapter no longer contains stub/hardcoded mapping.
- **Automated and manual tests:** Backend round-trip tests, level/opening validation tests, legacy project migration tests; `python -m pytest -q`.
- **Completion evidence:** `NAKSHA_AI_PHASE1_FINAL_CBM_AUTHORITY_REPORT.md` + test output proving authority at API boundary.

## M2 — Deterministic geometry and constraint engine (original Phase 2)

- **Objective:** Eliminate percentage-based fallback and raw LLM coordinates; generate and validate layouts deterministically.
- **Exact scope:** Plot/buildable footprint and setbacks; room constraints and adjacency/privacy/wet-area grouping; corridor and ventilation/light rules; staircase placement; polygon validity, overlap, shared walls, opening bounds, floor alignment; candidate generation, scoring, repair and rejection; Shapely as geometry authority.
- **Dependencies:** M1.
- **Relevant files/modules:** `backend/app/services/geometry_validator.py` (reuse full validator), `backend/app/services/ai_engine.py:236-467` (replace fallbacks), `backend/app/models/schemas.py:94-123` (bounded fields), roadmap-named `constraint_engine.py`, `geometry_engine.py`, `layout_optimizer.py`, `geometry_validation.py`.
- **Implementation sequence:** (1) site engine; (2) constraint model; (3) validator service wiring; (4) candidate generator/scorer/repairer; (5) replace fallback paths; (6) regression fixtures including 5 Marla G+1; (7) tests.
- **Measurable acceptance criteria:** For 25×45 ft, floors=2: all rooms inside plot, no negative dimension, no overlap, upper stair present, openings within host walls, setbacks enforced; invalid candidates rejected with reasons; no generation path can skip validation.
- **Automated and manual tests:** Geometry unit tests, adversarial coordinate tests, bounded-input API tests, benchmark fixture test, `python -m pytest -q`.
- **Completion evidence:** `NAKSHA_AI_PHASE2_GEOMETRY_ENGINE_FINAL_REPORT.md` + runtime output diff against the reproduced failure in reconciliation report §2 finding 2.

## M3 — AI orchestration with mandatory validation (original Phase 3)

- **Objective:** Connect requirement interpretation to M2 without allowing LLM bypass.
- **Exact scope:** Structured architectural brief schema; provider routing; timeouts, retry limits, provider fallback, malformed-response handling, usage/token tracking, request IDs, clear user errors; explanation and alternative comparison; final validation gate.
- **Dependencies:** M2.
- **Relevant files/modules:** `backend/app/services/ai_engine.py:52-233,470-538`, `backend/app/config.py:14-18`, `backend/app/routers/plans.py:49-85`, `backend/app/services/design_advisor.py`.
- **Implementation sequence:** (1) define brief/response Pydantic schemas; (2) route prompts to structured brief; (3) pass brief to M2; (4) add timeout/retry/fallback/trace; (5) enforce validation before response; (6) tests with stubbed providers.
- **Measurable acceptance criteria:** No raw LLM coordinate reaches the response without M2 validation; malformed provider output yields a deterministic valid plan or a clear error; test demonstrates provider failure → fallback → valid plan; request ID present in logs/response metadata.
- **Automated and manual tests:** Provider-stub tests, malformed JSON tests, retry/fallback tests, end-to-end generate integration test.
- **Completion evidence:** `NAKSHA_AI_PHASE3_AI_ORCHESTRATION_FINAL_REPORT.md` + test log showing validation gate hit on every generation.

## M4 — CBM-backed 2D editor (original Phase 4)

- **Objective:** Provide professional, editable 2D plans that mutate CBM only.
- **Exact scope:** Render CBM polygons, unique walls, doors/windows with swing/position, room names/dimensions/areas, plot/setbacks, corridors/stairs, floor-specific plans, dimension lines; editing for rooms/walls/openings with undo/redo, snapping, grid measurement, validation feedback; delete cleanup.
- **Dependencies:** M1, M2, M3.
- **Relevant files/modules:** `frontend/src/components/FloorPlan2DCanvas.jsx:1-268`, `frontend/src/App.jsx:41-58,390-401`, `frontend/src/services/api.js:29-129`, `backend/app/routers/plans.py:169-288`.
- **Implementation sequence:** (1) expose canonical CBM to web client; (2) replace rectangle props with CBM polygons/walls/openings; (3) add level tabs; (4) implement selection/move/resize/wall/opening editing with constraint checks; (5) undo/redo and snapping; (6) live validation; (7) tests.
- **Measurable acceptance criteria:** Every 2D edit produces a CBM update; invalid edits rejected with feedback; undo/redo exact; deleting a room removes or reassigns dependent openings; areas/dimensions match CBM; no second geometry representation in the client.
- **Automated and manual tests:** Frontend component tests (new), API CBM-update integration tests, browser manual edit session at desktop and mobile sizes.
- **Completion evidence:** `NAKSHA_AI_PHASE4_2D_EDITOR_FINAL_REPORT.md` + screenshots and CBM before/after JSON showing single-model edits.

## M5 — CBM-backed 3D and synchronization (original Phase 5)

- **Objective:** Render one connected multi-storey building from the same CBM and keep 2D/3D synchronized.
- **Exact scope:** Site/ground, plinth, slabs/ceilings, exterior/interior walls with real openings, doors/frames, windows/frames, connected stairs, complete roof, parapets/boundary, porch/facade, furniture/fixtures, lighting/materials; orbit/zoom/pan, floor visibility, interior/exterior views, material/lighting controls; bidirectional sync and persistence.
- **Dependencies:** M1, M2, M4 (shared canonical edits).
- **Relevant files/modules:** `frontend/src/components/Model3DView.jsx:1-506`, `backend/app/services/cbm_3d_generator.py:6-117` (add real route/consumer), `backend/app/routers/plans.py:169-288`, `frontend/src/App.jsx:390-401`.
- **Implementation sequence:** (1) define canonical scene payload from CBM; (2) replace per-room boxes with wall graph and real opening cuts; (3) slabs/ceilings/connected stairs/roof; (4) floor visibility and camera UX; (5) 2D→CBM→3D propagation and persisted revisions; (6) performance/disposal fixes; (7) tests.
- **Measurable acceptance criteria:** All rooms/walls/openings/slabs/stairs in 3D match CBM coordinates and counts; no floating openings or duplicated shared walls; 2D edit reflects in 3D within one state update; multi-storey renders all levels with connected stair; no hardcoded door/window/stair geometry remains.
- **Automated and manual tests:** CBM→scene contract tests, geometry parity tests, visual regression screenshots, browser manual multi-storey walkthrough.
- **Completion evidence:** `NAKSHA_AI_PHASE5_3D_SYNC_FINAL_REPORT.md` + parity test output and desktop/mobile screenshots.

## M6 — Drawings and exports (original Phase 6)

- **Objective:** Produce drawing sets and exports that match the validated CBM exactly.
- **Exact scope:** Ground/upper/roof plans, elevations, sections, stair details, door/window/area schedules, plot/setback information; PDF, DXF, high-resolution images, project data; consistent scale/line weights/labels/north/title block/revisions.
- **Dependencies:** M1, M2, M5.
- **Relevant files/modules:** `backend/app/routers/plans.py:147-227`, `backend/app/services/architectural_drawing_service.py:16-533`, `backend/app/services/export_service.py`, `frontend/src/services/api.js:107-113`.
- **Implementation sequence:** (1) draw from canonical walls/openings; (2) fix origin-based DXF openings and uniform setback logic (`architectural_drawing_service.py:498-517`); (3) multi-level sheets and schedules; (4) title/revision/date metadata; (5) parity tests.
- **Measurable acceptance criteria:** Drawing geometry equals CBM within 0.01 ft; openings drawn at actual wall offsets; all floors present; revision metadata matches saved model; no geometry differs from app preview.
- **Automated and manual tests:** Geometry-diff tests between CBM and DXF entities, PDF text/label tests, manual drawing review.
- **Completion evidence:** `NAKSHA_AI_PHASE6_DRAWINGS_FINAL_REPORT.md` + sample exported files and diff results.

## M7 — Geometry-based BOQ (original Phase 7)

- **Objective:** One reproducible, canonical estimator replacing the split-brain estimates.
- **Exact scope:** Excavation/foundation/concrete/cement/sand/aggregate/masonry/steel/plaster/flooring/paint/doors/windows/roofing/electrical/plumbing assumptions; regional rates; quantities separated from prices; assumptions visible; manual rate adjustment; downloadable versioned estimates.
- **Dependencies:** M1, M2, M6.
- **Relevant files/modules:** `backend/app/services/boq_service.py:13-205`, `backend/app/services/material_estimator.py:7-72`, `frontend/src/App.jsx:176-182`, `frontend/src/components/MaterialCostModal.jsx:18-23`.
- **Implementation sequence:** (1) derive quantities from CBM walls/slabs/openings; (2) retire ratio-only path from the user flow; (3) fix opening-type counting and assumed wall height (`boq_service.py:144-156,200`); (4) rate profiles and versioning; (5) tests.
- **Measurable acceptance criteria:** Same CBM always yields identical quantities; one estimator serves web and Flutter; boq line items trace to CBM entities; manual rate changes do not alter quantities.
- **Automated and manual tests:** Quantity regression tests for 5 Marla and other scenarios, API tests, manual estimate review.
- **Completion evidence:** `NAKSHA_AI_PHASE7_BOQ_FINAL_REPORT.md` + reproducible calculation table.

## M8 — Bylaws and location support (original Phase 8)

- **Objective:** Source-backed, traceable compliance assistance checked against CBM.
- **Exact scope:** Jurisdictions; rule database with source/effective date; setbacks, coverage, FAR, height/floor limits, parking/ventilation, safety rules; CBM checks; violation/warning display with input and rule provenance; explicit unsupported-jurisdiction messaging.
- **Dependencies:** M1, M2, M3. Can proceed in parallel with M4/M5 after M3.
- **Relevant files/modules:** `backend/app/services/bylaws_engine.py:5-101`, `backend/app/routers/plans.py:49-56`, `backend/app/models/cbm_schemas.py:10-13`, `frontend/src/components/FloorPlan2DCanvas.jsx:5-7`.
- **Implementation sequence:** (1) unify the three conflicting setback definitions into one configured source; (2) rule records with provenance; (3) CBM-based checks; (4) UI result and disclaimer; (5) tests.
- **Measurable acceptance criteria:** Every result cites jurisdiction, rule source and effective date; unsupported jurisdictions never claim compliance; checks run on CBM, not advisory post-processing; no conflicting setback constants remain.
- **Automated and manual tests:** Rule-engine unit tests, known-violation fixtures, unsupported-jurisdiction tests, manual UI review.
- **Completion evidence:** `NAKSHA_AI_PHASE8_BYLAWS_FINAL_REPORT.md` + rule trace table.

## M9 — Platform completion, security and revisions (original Phase 9)

- **Objective:** Reliable account-to-project-to-export journey with correct permissions and revision history.
- **Exact scope:** Email verification/profile/session hardening; project create/save/load/rename/duplicate/delete/history/revisions/export; create web project-update capability; collaboration auth + ownership + reconnection/conflict handling; admin audit logging; credit usage history and admin adjustments.
- **Dependencies:** M1, M2, M7.
- **Relevant files/modules:** `backend/app/routers/projects.py:31-79`, `backend/app/routers/collaboration.py:1-43`, `backend/app/routers/admin.py:18-281`, `backend/app/models/project_models.py:19`, `frontend/src/services/api.js:115-129`, `frontend/src/components/ProjectsModal.jsx`.
- **Implementation sequence:** (1) add ownership dependency to WebSocket and CBM endpoints; (2) CBM-based project persistence with incrementing version; (3) web update endpoint and client call; (4) collaboration permission/conflict handling; (5) admin/credit audit trails; (6) tests.
- **Measurable acceptance criteria:** No unauthenticated WebSocket connection; cross-user project/CBM access returns 403/close; every save increments revision and reloads identical CBM; conflict/reconnection tests pass.
- **Automated and manual tests:** Authorization tests, WebSocket negative tests, save/reload/revision tests, `python -m pytest -q`.
- **Completion evidence:** `NAKSHA_AI_PHASE9_PLATFORM_FINAL_REPORT.md` + authorization test log.

## M10 — Credits, subscriptions and payments (original Phase 10)

- **Objective:** Correct server-side accounting with controlled closed-testing behavior and verified provider workflows.
- **Exact scope:** Wire `CreditService.reserve_credits` into generation/variants at roadmap cost 8; idempotency, failed-request refunds, abuse prevention; plan entitlements; purchase/subscription flows; webhook signature/idempotency; explicit owner decision on `SUBSCRIPTIONS_ENABLED` and any external quota for the disabled state.
- **Dependencies:** M9, owner policy decision, live provider credentials for final verification.
- **Relevant files/modules:** `backend/app/auth/dependencies.py:43-62`, `backend/app/services/credit_service.py:11-107`, `backend/app/routers/plans.py:59-85`, `backend/app/routers/payments.py:70-567`, `backend/app/config.py:28`, `render.yaml:11-65`, mobile wallet screens.
- **Implementation sequence:** (1) owner decision recorded; (2) replace direct `deduct_credit`; (3) add reservation/refund/idempotency to generate and variants; (4) align prices with UI; (5) enforce flag consistently; (6) sandbox tests; (7) live verification with approval.
- **Measurable acceptance criteria:** Every generation creates one ledger/usage record; 8 credits reserved atomically; duplicate request idempotent; failed generation refunded; with flag false, a documented quota prevents unbounded usage; prices match frontend/Flutter.
- **Automated and manual tests:** Credit concurrency/idempotency tests, flag-on and flag-off behavior tests, payment sandbox webhook tests, manual purchase/refund check.
- **Completion evidence:** `NAKSHA_AI_PHASE10_MONETIZATION_FINAL_REPORT.md` + owner decision record + sandbox logs.

## M11 — Premium web UI and Flutter companion (original Phase 11)

- **Objective:** Integrate the premium experience end-to-end and align Flutter to the same canonical pathway.
- **Exact scope:** Wire `LandingPage` into entry/routing with auth/dashboard handoff; dashboard, new-project, requirements, generation progress, editor/viewer, exports, cost, credits, profile; responsive/touch layouts; loading/error/empty states; Flutter consumes same CBM and geometry endpoints; remove inert/decorative claims; fix broken links and unused code; reproducible signed release configuration.
- **Dependencies:** M4, M5, M10.
- **Relevant files/modules:** `frontend/src/main.jsx:1-10`, `frontend/src/App.jsx:1-439`, `frontend/src/components/LandingPage.jsx:1-236`, `frontend/src/components/Header.jsx`, `frontend/src/components/Sidebar.jsx`, `mobile/lib/screens/floor_plan_editor_screen.dart`, `mobile/lib/screens/viewer3d_screen.dart`, `mobile/android/app/build.gradle.kts:9-50`, `.github/workflows/ci.yml:40-57`.
- **Implementation sequence:** (1) route/state integration and props; (2) journey polish and states; (3) responsive/touch pass; (4) Flutter canonical CBM payload and viewer contract; (5) keystore path from environment/CI secrets (no secrets in repo); (6) cleanup; (7) browser/device tests.
- **Measurable acceptance criteria:** Live Vercel root renders premium landing page and reaches studio after auth; no decorative figures presented as data; Flutter and web produce identical CBM for the same brief; `flutter analyze` exit 0; release build reproducible outside the owner's machine with provided secrets.
- **Automated and manual tests:** `npm run lint && npm run build`; `flutter analyze && flutter test`; browser E2E desktop/tablet/mobile; signed release build with CI secrets; device smoke test.
- **Completion evidence:** `NAKSHA_AI_PHASE11_UI_MOBILE_FINAL_REPORT.md` + live screenshots + analyzer/test outputs.

## M12 — Security, reliability and performance (original Phase 12)

- **Objective:** Close critical security issues and validate reliability/performance gates.
- **Exact scope:** Input bounds; ownership checks; API timeout/retry/fallback limits; DB connection management; WebSocket recovery; error monitoring; backups/restore; AI request tracing; code splitting and 3D resource disposal; dependency review; CORS/CSRF/XSS review.
- **Dependencies:** M1–M11.
- **Relevant files/modules:** `backend/app/main.py:26-109`, `backend/app/services/ai_engine.py:192-205`, `frontend/src/components/Model3DView.jsx:369-394`, `frontend/package.json:6-11`, `backend/requirements*.txt`.
- **Implementation sequence:** (1) close authorization/input gaps; (2) reliability handling; (3) performance fixes; (4) monitoring/backup procedure; (5) security review and tests.
- **Measurable acceptance criteria:** No unresolved critical security issue; all AI calls bounded by timeout/retry; production build chunking warning addressed; backup restoration exercised; health endpoint verified live.
- **Automated and manual tests:** Security tests, timeout/fallback tests, dependency audit, load/performance test, backup restore drill.
- **Completion evidence:** `NAKSHA_AI_PHASE12_SECURITY_RELIABILITY_FINAL_REPORT.md` + scan and drill outputs.

## M13 — Final architectural quality benchmarks (original Phase 13)

- **Objective:** Prove the complete product against executable design scenarios.
- **Exact scope:** Primary 5 Marla double-storey plus 3/7/10 Marla, 1 Kanal, single/multi-storey, commercial, irregular plot, user-edited, invalid/partial inputs; each with expected inputs, validation results, screenshots/artifacts, 2D/3D output, export validation, regression test.
- **Dependencies:** M2–M7, M11, M12.
- **Relevant files/modules:** `backend/tests/` fixtures, `backend/app/services/ai_engine.py`, `frontend/src/components/`, `mobile/test/`.
- **Implementation sequence:** (1) define expected room program and geometry for each scenario; (2) create fixtures and assertions; (3) capture artifacts; (4) run full regression; (5) document gate.
- **Measurable acceptance criteria:** 25×45 G+1 produces in-bounds, non-overlapping, connected rooms with upper stair; every scenario has expected inputs + validation + 2D + 3D + exports + regression test; zero critical geometry/connectivity/data-loss defect.
- **Automated and manual tests:** Executable benchmark suite, visual artifact review, full backend/frontend/mobile regression.
- **Completion evidence:** `NAKSHA_AI_PHASE13_BENCHMARK_FINAL_REPORT.md` + fixture files and generated artifacts.

## M14 — Production readiness and release verification (original Phase 14)

- **Objective:** Verify real production configuration before any public release.
- **Exact scope:** Production env vars (without exposing values), API URLs, CORS, database migrations and live schema, AI keys, payment credentials, email, health, logs, backups, DNS/SSL, monitoring, rollback, release notes; reconcile tracked vs untracked migration artifacts; no stamping or destructive DB action.
- **Dependencies:** M12, M13, live access approval.
- **Relevant files/modules:** `render.yaml`, `Procfile`, `frontend/vercel.json`, `backend/alembic/versions/0005_prod_reconciliation.py`, root `NAKSHA_AI_PRODUCTION_DATABASE_*` artifacts, `.github/workflows/ci.yml:59-81`.
- **Implementation sequence:** (1) resolve artifact conflict with a reviewed plan; (2) live read-only verification of revision/schema; (3) verify deploy commit/root/build output; (4) health and workflow check; (5) rollback rehearsal; (6) release gates.
- **Measurable acceptance criteria:** Live `alembic_version` matches a revision present in the tracked chain; no duplicate branch head; deployed frontend commit matches approved source and renders premium landing; health endpoints OK; rollback procedure documented and rehearsed.
- **Automated and manual tests:** Live read-only checks, CI run inspection, Uptime/health check, rollback rehearsal.
- **Completion evidence:** `NAKSHA_AI_PHASE14_PRODUCTION_READINESS_REPORT.md` with live evidence (otherwise NOT VERIFIED).

## M15 — Legal, business and customer operations (original Phase 15)

- **Objective:** Publish required policies and operational processes.
- **Exact scope:** Terms, privacy, billing/refund/credit/acceptable-use policies, AI and engineering disclaimers, data retention/deletion; support contact/help/FAQ/bug/feedback; revenue, AI cost, churn, refund/chargeback reconciliation.
- **Dependencies:** M10 for billing facts; close after M14.
- **Relevant files/modules:** `frontend/src/components/PrivacyPolicyModal.jsx`, `TermsModal.jsx`, `App.jsx:430-435`, `LandingPage.jsx:229-230`, `payments.py`.
- **Implementation sequence:** (1) draft from actual behavior; (2) legal review; (3) publish links correctly in both web and Flutter; (4) operational processes.
- **Measurable acceptance criteria:** Every required policy from roadmap `:903-913` published and reachable; pricing/disclaimer text matches backend; support channel operational.
- **Automated and manual tests:** Link checks, content review, manual purchase/refund process walkthrough.
- **Completion evidence:** `NAKSHA_AI_PHASE15_LEGAL_OPERATIONS_REPORT.md`.

## M16 — Marketing and customer acquisition (original Phase 16)

- **Objective:** Make acquisition measurable without unverified claims.
- **Exact scope:** Brand/visual assets from real screens; technical SEO/sitemap/robots/analytics; demonstrations from verified benchmarks; content and social channels; controlled paid campaigns with conversion tracking; partnerships; launch feedback.
- **Dependencies:** M13, M14 for accurate screenshots/claims.
- **Relevant files/modules:** `frontend/index.html:7`, `frontend/public/`, `image/`, verified benchmark artifacts.
- **Implementation sequence:** (1) capture verified assets; (2) SEO/analytics setup; (3) content and landing experiments; (4) controlled campaigns; (5) measurement.
- **Measurable acceptance criteria:** Analytics records visitors/signups/first-plan/first-export; no marketing claim contradicts verified capability; page metadata and sitemap present.
- **Automated and manual tests:** Metadata/link checks, analytics event verification, manual campaign review.
- **Completion evidence:** `NAKSHA_AI_PHASE16_MARKETING_REPORT.md` + analytics evidence.

## M17 — Post-launch operations (original Phase 17)

- **Objective:** Keep the platform stable and profitable after release.
- **Exact scope:** Daily/weekly monitoring of uptime, generation success, validation failures, payments, credits, DB health, error rates, support volume; business metrics; incident ownership; security alerts; backup verification; regression maintenance; no unapproved scope.
- **Dependencies:** Launch after M14; M15, M16 for support/business processes.
- **Relevant files/modules:** `render.yaml`, `.github/workflows/ci.yml`, monitoring/analytics providers (live, NV).
- **Implementation sequence:** (1) dashboards and alerts; (2) ownership rota; (3) incident/support procedures; (4) weekly review cadence.
- **Measurable acceptance criteria:** Documented owner for each alert; backup verification logged; generation-failure and payment-failure metrics available; no scope expansion without approval.
- **Automated and manual tests:** Alert tests, restore verification, incident drill.
- **Completion evidence:** `NAKSHA_AI_PHASE17_OPERATIONS_REPORT.md`.

---

## Owner approval checkpoint summary

| Checkpoint | Decision required before proceeding |
|---|---|
| M0 | **CLOSED — PASS** on 2026-11-27; approval recorded, 12 findings adopted as baseline; no tracking/DB action taken |
| Before M10 | Choose production credit policy: flag enabled, or disabled with documented external quota |
| Before M14 | Authorize live read-only verification and migration-artifact resolution (no stamping, no destructive DB action) |
| Before M17 | Approve public release after all §21 gates pass with live evidence |

## What must not be rebuilt unnecessarily

Authentication/JWT, FastAPI router structure, health/CORS/security/rate-limit setup, project CRUD, payment/webhook scaffolding, admin APIs, Shapely CBM validator, credit ledger engine, React/Vite/Tailwind/Three.js stack, Flutter secure storage and auth flows. Work is limited to integration, canonical data flow, validation, editor/viewer fidelity, accounting and verification.

## Approval status

This roadmap is **approved** for use as the implementation plan. `NAKSHA_AI_MASTER_ROADMAP.md` remains the authoritative scope baseline. The original filename is preserved. M0 is closed; M1 begins only on a separate instruction. Nothing in this document authorizes implementation of M1+, deployment, migration, environment changes or any expansion beyond the approved scope.

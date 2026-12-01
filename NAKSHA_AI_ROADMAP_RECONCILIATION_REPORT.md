# NAKSHA AI — ROADMAP RECONCILIATION REPORT

**Type:** Read-only reconciliation of the original approved roadmap against the forensic audit and actual repository state
**Repository:** `D:\Quarter04\home-builder-app`
**Branch / HEAD:** `main` / `2240d20688c93b7d0c1143f9e091e6c0aeb0320e`
**Tracked working tree:** clean; all pre-existing untracked reports and migration artifacts preserved
**Companion document:** `NAKSHA_AI_FINAL_IMPLEMENTATION_ROADMAP_DRAFT.md` (draft for owner approval; not a replacement for the original roadmap)
**Date:** 2026-11-27

## Verification legend

- **S** = source-code verified with file:line evidence
- **T** = automated-test verified by a command executed in this or the immediately preceding audit
- **R** = local runtime verified by a command executed in this or the immediately preceding audit
- **P** = live production verified (Vercel / Render / Neon / live LLM / providers) — none performed
- **D** = physical-device verified — none performed

---

# 1. Authoritative documents inspected

| Document | Present | State | Notes |
|---|---|---|---|
| `NAKSHA_AI_MASTER_ROADMAP.md` | Yes | **Untracked** in git | 1,191 lines; approved scope-frozen baseline; read in full |
| `NAKSHA_AI_COMPLETE_FORENSIC_AUDIT_REPORT.md` | Yes | Untracked | Created in the preceding read-only audit; 525 lines; read as the audit input |
| PRD / product requirements document | **Missing** | — | Glob `**/*PRD*` returned no files; not recreated |
| `NAKSHA_AI_ARCHITECTURAL_ENGINE_DESIGN.md` | Yes | Untracked | Architecture/design specification, `:1-25` read; aspirational CBM/constraint design, not implementation |
| `NAKSHA_AI_CURRENT_ARCHITECTURE_AUDIT.md`, `NAKSHA_AI_CBM_SCHEMA_REFERENCE.md`, `NAKSHA_AI_TECHNOLOGY_RECOMMENDATIONS.md` | Yes | Untracked | Supporting architecture reports; claims verified only where cited below |
| Phase/release reports (`NAKSHA_AI_PHASE*_*.md`, `NAKSHA_AI_FINAL_*.md`, `NAKSHA_AI_FLUTTER_*.md`) | Yes (~165 files) | Untracked | Completion claims treated as unverified until source/runtime checked |

No authoritative document was modified, recreated or replaced.

---

# 2. Verification of the 12 specified findings

| # | Finding to verify | Status | Evidence and conclusion |
|---|---|---|---|
| 1 | Landing page integrated? | **FAILED** | Repo-wide grep in `frontend/src` finds `LandingPage` only at its definition `frontend/src/components/LandingPage.jsx:4`. `main.jsx:1-10` imports only `index.css`/`App.jsx`; `App.jsx:1-27,336-402` has no import, route or state transition. `git show --stat 2240d20` added only the component file. [S] |
| 2 | 25×45 ft double-storey geometry failure | **FAILED** | Reproduced with keys blanked and no DB: `AIEngine.generate_floor_plan(25×45, floors=2)` output `BATH x=27..32`, `KITCHEN x=35, width=-12`, `FIRST FLOOR BED 3 x=27, width=-2`, `FIRST FLOOR BATH x=27..32`; first-floor bath overlaps first-floor bed 3; no upper stair. Root: `ai_engine.py:326,330-331,341-342` and clamp-only `geometry_validator.py:41-46` (checks `x+w>w` but never `x>plot.width` or negative width). [S, R] |
| 3 | CBM authoritative or legacy active? | **FAILED** | Web generation returns legacy `FloorPlan` (`plans.py:59-65`), state is legacy `plot/rooms/doors/windows` (`App.jsx:41-58,390-401`), API client has zero CBM calls (`api.js:29-129`), 2D takes legacy props (`FloorPlan2DCanvas.jsx:4`), 3D takes legacy props (`Model3DView.jsx:6`). CBM exists only as opt-in endpoints (`plans.py:169-288`) and a mobile sync helper (`floor_plan_editor_screen.dart:117-151`). [S] |
| 4 | 2D editor capabilities/gaps | **PARTIALLY COMPLETE** | Room click/drag/delete and button zoom exist (`FloorPlan2DCanvas.jsx:19-70,122-127`); walls, door/window editing, undo/redo, snapping, level tabs, live validation and touch controls are absent (`:4,200-255`; no history stack). Openings are `pointer-events-none` (`:221,250`). [S] |
| 5 | 3D viewer real architectural geometry? | **PARTIALLY COMPLETE** | Real Three.js lighting/camera exists (`Model3DView.jsx:20-84`), but walls are per-room solid boxes (`:142-155`), doors/windows are floating meshes on solid walls (`:157-177`), stairs are 12 hardcoded boxes (`:218-233`), all rooms render at one elevation (`:128-139`), no slabs/openings/CBM. [S] |
| 6 | Flutter same canonical model/pathway? | **PARTIALLY COMPLETE** | Flutter has CBM Dart models and `/plans/cbm-update` helpers (`api_service.dart:160-181`; `floor_plan_editor_screen.dart:117-151`), but local state is legacy (`:245-251,327`), `toCbm()` emits `walls: []` (`:70`), and the 3D screen is a WebView/concept fallback (`viewer3d_screen.dart:33-39,117`). Web has no CBM path at all, so the two platforms do not share a canonical pathway. [S, T] |
| 7 | Credit-ledger bypass / unlimited generation | **FAILED** | `credit_service.py:11-23,36-107` implements reservation/locking/idempotency/ledger at 8 credits; generation calls `deduct_credit` directly at `plans.py:64,84`. `SUBSCRIPTIONS_ENABLED` defaults false (`config.py:28`), `render.yaml:11-65` does not override, and `check_credits` returns the user before the insufficient-credit check (`dependencies.py:43-53`); `deduct_credit` clamps to 0 (`:56-62`). Therefore free authenticated users can generate without limit at zero balance. Conftest forces the flag true (`backend/tests/conftest.py:16`), so local tests do not cover the production default. [S] |
| 8 | WebSocket auth / ownership | **FAILED** | `collaboration.py:35-43` accepts any project WebSocket, calls `manager.connect(project_id, websocket)` with no dependency, token, user or ownership check; `:24-31` broadcasts to all connections on the project id. [S] |
| 9 | Duplicate `0005` migration artifacts vs applied migration | **NOT VERIFIED (live) / FAILED (repo consistency)** | Tracked `backend/alembic/versions/0005_prod_reconciliation.py:3,11-12` revises `0004_m3_subscription_rollover`. Two untracked root scripts declare revision `0005_production_schema_reconciliation` with the same down revision (`NAKSHA_AI_PRODUCTION_DATABASE_RECONCILIATION_MIGRATION.py:3,11-12`; `NAKSHA_AI_PRODUCTION_DATABASE_FINAL_CORRECTED_MIGRATION.py:3,11-12`), and untracked SQL stamps `alembic_version` to that non-tracked ID (`NAKSHA_AI_PRODUCTION_DATABASE_RECONCILIATION.sql:148-149`). Earlier live report at commit `1b36798` recorded live head `0004_m3_subscription_rollover` and missing monetization tables (`NAKSHA_AI_FINAL_NEON_PRODUCTION_SCHEMA_VERIFICATION.md:6,84`); a later preflight claims tracked `0005` reconciles Neon (`NAKSHA_AI_FINAL_GIT_DEPLOYMENT_PREFLIGHT_REPORT.md:39`). Current live revision is **NOT VERIFIED** — no Neon access used. No migration was altered or stamped. [S / P] |
| 10 | Flutter analyzer: four issues vs earlier clean result | **FAILED (current state); earlier claims stale** | Re-executed `flutter analyze` in `mobile/`: exit 1, 4 issues — unused `_ensureAuth` (`buy_credits_screen.dart:50`), unused `_verify` (`:72`), unused import `../login_screen.dart` (`subscription_wallet_screen.dart:4`), `prefer_final_fields` (`:20`). Earlier reports claim 0 issues (`NAKSHA_AI_FLUTTER_A2_7_FINAL_QA_AUDIT.md:15`, `NAKSHA_AI_FINAL_APK_GITHUB_READINESS_REPORT.md:37`). Git history shows commit `b465e09` modified both files and introduced the current unused elements/import; earlier clean results predate that code state. `flutter test` still passes 39/39. [S, T] |
| 11 | Android external keystore safety | **PARTIALLY COMPLETE** | `build.gradle.kts:9-13` loads `key.properties` from `user.home` (outside repo — no secrets committed) and `:46-50` fails the release build if absent. However `storeFile` is hardcoded to `C:/Users/dell/NakshaAI-Keys/naksha-ai-upload-keystore.jks` at `:36`, so release builds only work on that machine; CI builds debug only (`ci.yml:40-57`). [S] |
| 12 | Production verification distinction | **NOT VERIFIED** | Local source (S), automated tests (T) and local runtime (R) were exercised; no Vercel/Render/Neon/live-LLM/payment-live or device evidence exists. The preflight report's "fully integrated" claim (`NAKSHA_AI_FINAL_GIT_DEPLOYMENT_PREFLIGHT_REPORT.md:30`) is contradicted by source (finding 1). [P, D] |

**Independently confirmed from the previous audit:** findings 1, 2, 3, 7, 8, 9 (repo-side), 10 and 11. Findings 4, 5 and 6 were re-checked against the same source locations and stand as previously reported. Nothing in this reconciliation contradicts the forensic report's primary conclusions.

---

# 3. Requirement reconciliation matrix

Statuses used strictly: `VERIFIED COMPLETE`, `PARTIALLY COMPLETE`, `NOT IMPLEMENTED`, `FAILED`, `NOT VERIFIED`.

## 3.1 Final product capabilities (roadmap §1, lines 21–45)

| Original requirement | Phase / milestone | Status | Evidence | Remaining gap | Dependencies | Acceptance criteria |
|---|---|---|---|---|---|---|
| AI architectural consultation | Phase 3 / 11 | PARTIALLY COMPLETE | `design_advisor.py:6-31,43-65`; `LandingPage.jsx:1-236` unreachable | Real advisory UX; AI interpretation of brief | Deterministic engine, UI integration | Structured brief → explained alternatives, no bypass of validation |
| Plot and site configuration | Phase 0/2 | PARTIALLY COMPLETE | `Sidebar.jsx:5-12,55-65`; `ai_engine.py:174-188` | Setbacks/orientation/road not captured or enforced | Constraint engine | Buildable footprint generated and enforced |
| Accurate 2D floor-plan generation | Phase 2/4 | FAILED | §2 runtime output: out-of-plot/negative rooms; `FloorPlan2DCanvas.jsx:175-198` | Entire deterministic generation path | M2, M3 | Non-overlapping, in-boundary, dimensionally valid rooms |
| Constraint-based room layout/optimization | Phase 2 | NOT IMPLEMENTED | No `constraint_engine.py` / `layout_optimizer.py` in services | All deliverables at roadmap `:230-234` | M1 | Candidates validated, scored, repaired or rejected |
| Multi-storey planning | Phase 2/3 | FAILED | `ai_engine.py:293-350`; §2 runtime output | Valid upper floors, upper stair, aligned openings | M2 | Both floors valid per benchmark |
| Doors, windows and wall connectivity | Phase 1/4 | PARTIALLY COMPLETE | `cbm_adapter.py:61-97`; `FloorPlan2DCanvas.jsx:200-255` | Wall-centric openings, deduped shared walls, editing | M1, M4 | Every opening fits host wall; no duplicate shared walls |
| Complete 3D house visualization | Phase 5 | PARTIALLY COMPLETE | `Model3DView.jsx:20-84,128-367` | Connected walls/slabs/openings/stairs, floor views | M1, M2, M4 | One connected building from CBM |
| Exterior elevations and roof design | Phase 5/6 | PARTIALLY COMPLETE | `Model3DView.jsx:236-273`; `architectural_drawing_service.py` | CBM-driven elevations, complete roof | M1, M5 | Drawings match model |
| Interior furniture and fixtures | Phase 4/5 | PARTIALLY COMPLETE | `geometry_validator.py:51-88`; `Model3DView.jsx:180-214` | CBM-linked furniture, clearance checks | M1 | Furniture from canonical room geometry |
| Interactive 2D editing | Phase 4 | PARTIALLY COMPLETE | `FloorPlan2DCanvas.jsx:19-70` | Walls/openings/undo/snap/levels | M1, M4 | Full roadmap §7:312-323 toolset |
| Synchronized 2D and 3D views | Phase 5 | PARTIALLY COMPLETE | `App.jsx:390-401`; `Model3DView.jsx:394` (legacy state only) | CBM-based bidirectional sync and persistence | M1, M4, M5 | Both views consume one CBM; edits propagate |
| Architectural drawings and exports | Phase 6 | PARTIALLY COMPLETE | `plans.py:147-227`; drawing service `:498-517` | Drawing fidelity; DXF openings/offsets | M1, M2 | Exports match validated CBM |
| Material and construction cost estimation | Phase 7 | PARTIALLY COMPLETE | `material_estimator.py:7-72`; `boq_service.py:70-98,144-156` | Single geometry-derived BOQ | M1, M2 | Reproducible quantities with assumptions |
| Local building-bylaw assistance | Phase 8 | PARTIALLY COMPLETE | `bylaws_engine.py:74-101` | Source-backed CBM checks; traceability | M1, M2 | Every result traceable to rule/jurisdiction |
| Project save, load and management | Phase 9 | PARTIALLY COMPLETE | `projects.py:31-48,65-79`; `App.jsx:296-334` | CBM persistence, revisions, web update call | M1 | Save/reload/revision without data loss |
| Credits and AI usage tracking | Phase 9/10 | PARTIALLY COMPLETE | `credit_service.py:36-107`; `plans.py:64` bypass | Mandatory ledger, 8-credit cost, idempotency | Owner decision, M9 | All usages recorded atomically |
| Subscription plans and credit packages | Phase 10 | PARTIALLY COMPLETE | `payments.py:61-64`; `config.py:28`; mobile wallet UI | Production flag decision, verified renewals | Owner decision, live providers | Entitlements enforced server-side |
| Secure online payments | Phase 10 | PARTIALLY COMPLETE | `payments.py:70-73,368-567` | Live provider/webhook verification | Live credentials | Signed, idempotent, reconciled payments |
| Admin dashboard and business management | Phase 9 | PARTIALLY COMPLETE | `admin.py:18-281` | UI and live analytics not verified | Live env | Roadmap §12:571-584 features operational |
| Marketing, analytics and customer support | Phase 16/17 | NOT VERIFIED | No live analytics/support evidence | All of roadmap §16/§19 | Live production | Tracking and campaigns measurable |
| Mobile-friendly web + mobile app readiness | Phase 11 | PARTIALLY COMPLETE | `Sidebar.jsx:45`; `FloorPlan2DCanvas.jsx:116-118`; `ci.yml:40-57` | Touch UI, canonical mobile path, signed release | M4, M5, M11 | Core journeys on desktop/tablet/mobile |

## 3.2 Phase milestones (roadmap §§3–20, lines 80–1082)

| Original requirement | Phase / milestone | Status | Evidence | Remaining gap | Dependencies | Acceptance criteria |
|---|---|---|---|---|---|---|
| Phase 0 baseline audit | Phase 0 | PARTIALLY COMPLETE | Forensic report exists; roadmap untracked; reports contradict source | Track baseline; reconcile report claims | Owner approval | Source/test-based status established (roadmap `:123`) |
| Phase 1 CBM authority | Phase 1 | PARTIALLY COMPLETE | `cbm_schemas.py:4-88`; `cbm_adapter.py:208-238` lossy | Authoritative CBM, stable IDs, slabs/stairs, lossless adapter | M0 | Roadmap `:168` met |
| Phase 2 geometry/constraint engine | Phase 2 | FAILED | Named files absent; validator unused; §2 failure | Implement constraint, geometry, optimizer, validation services | M1 | Roadmap `:236` met |
| Phase 3 AI orchestration | Phase 3 | PARTIALLY COMPLETE | `ai_engine.py:192-216,470-538` | Structured brief, timeouts/retries, mandatory engine call | M2 | Roadmap `:296` met |
| Phase 4 complete 2D engine | Phase 4 | PARTIALLY COMPLETE | `FloorPlan2DCanvas.jsx:1-268` | CBM-backed editing toolset | M1-M3 | Roadmap `:336` met |
| Phase 5 complete 3D engine | Phase 5 | PARTIALLY COMPLETE | `Model3DView.jsx:1-506` | Real openings, slabs, stairs, sync | M1, M2, M4 | Roadmap `:406` met |
| Phase 6 drawings/exports | Phase 6 | PARTIALLY COMPLETE | `plans.py:147-227` | CBM-derived drawing set with revisions | M1-M5 | Roadmap `:450` met |
| Phase 7 BOQ | Phase 7 | PARTIALLY COMPLETE | `boq_service.py:13-205` | Geometry-derived quantities, one estimator | M1, M2 | Roadmap `:494` met |
| Phase 8 bylaws | Phase 8 | PARTIALLY COMPLETE | `bylaws_engine.py:74-101` | Rule source/jurisdiction tracing against CBM | M1, M2 | Roadmap `:521` met |
| Phase 9 platform completion | Phase 9 | PARTIALLY COMPLETE | `projects.py`, `admin.py`, `collaboration.py:35-43` | Revisions, WS auth, credits | M1, M2 | Roadmap `:586` met |
| Phase 10 monetization | Phase 10 | PARTIALLY COMPLETE | `payments.py`, `credit_service.py` | Ledger wire-up, flag decision, provider verification | M9, owner, live | Roadmap `:676` met |
| Phase 11 UI/UX, website, mobile | Phase 11 | FAILED | `LandingPage.jsx:4` unreferenced; mobile fallback | Premium web integration, responsive/touch, canonical mobile | M4, M5, M10 | Roadmap `:726` met |
| Phase 12 security/reliability/performance | Phase 12 | PARTIALLY COMPLETE | `main.py:26-72`; no AI timeout/retry; 902.8 kB bundle | Critical issues and performance gates | M1-M11 | Roadmap `:790` met |
| Phase 13 quality benchmark | Phase 13 | FAILED | §2 reproduced invalid G+1 plan; no executable fixture | All benchmark scenarios with artifacts | M2-M7, M11 | Roadmap `:843` met |
| Phase 14 production readiness | Phase 14 | NOT VERIFIED | No live evidence | All deployment/env/health checks | Live access | Roadmap `:895` met |
| Phase 15 legal/business ops | Phase 15 | PARTIALLY COMPLETE | Privacy/Terms modals (`App.jsx:430-435`) | Policies, billing terms, support processes | Owner/legal | Roadmap `:938` met |
| Phase 16 marketing/acquisition | Phase 16 | NOT VERIFIED | No analytics evidence | SEO, tracking, campaigns | Live production | Roadmap `:1036` met |
| Phase 17 post-launch operations | Phase 17 | NOT VERIFIED | No operational evidence | Monitoring/ownership/incident procedures | Launch | Roadmap `:1082` met |

## 3.3 Final release gates (roadmap §21, lines 1086–1113)

| Original requirement | Phase / milestone | Status | Evidence | Remaining gap | Dependencies | Acceptance criteria |
|---|---|---|---|---|---|---|
| Architecture: CBM authoritative | Gate §21 | FAILED | `api.js:29-129`; `App.jsx:390-401` | Web canonical adoption | M1 | Gate pass |
| Geometry: validated layouts | Gate §21 | FAILED | §2 runtime output | Mandatory validation | M2, M3 | Gate pass |
| AI: structured workflow | Gate §21 | PARTIALLY COMPLETE | `ai_engine.py:478-531` | Structured schemas | M3 | Gate pass |
| 2D: accurate editable plans | Gate §21 | PARTIALLY COMPLETE | `FloorPlan2DCanvas.jsx` | Full editor | M4 | Gate pass |
| 3D: complete connected building | Gate §21 | PARTIALLY COMPLETE | `Model3DView.jsx` | Canonical geometry | M5 | Gate pass |
| Synchronization: same model | Gate §21 | FAILED | No web CBM calls | CBM-based sync | M1, M4, M5 | Gate pass |
| Drawings: correct PDF/DXF | Gate §21 | PARTIALLY COMPLETE | `architectural_drawing_service.py:498-517` | Fidelity tests | M6 | Gate pass |
| Estimation: geometry quantities | Gate §21 | PARTIALLY COMPLETE | two estimators | Single BOQ | M7 | Gate pass |
| Bylaws: source-backed rules | Gate §21 | PARTIALLY COMPLETE | `bylaws_engine.py:74-101` | CBM checks | M8 | Gate pass |
| Projects: reliable save/load | Gate §21 | PARTIALLY COMPLETE | `projects.py:31-48` | Revisions/CBM | M1, M9 | Gate pass |
| Accounts: secure auth/permissions | Gate §21 | PARTIALLY COMPLETE | `collaboration.py:35-43` | WS auth | M9 | Gate pass |
| Credits: correct accounting | Gate §21 | FAILED | `plans.py:64` bypass | Ledger wire-up | M10 | Gate pass |
| Payments: verified providers | Gate §21 | NOT VERIFIED | no live checks | Live verification | Live | Gate pass |
| Subscriptions: entitlements | Gate §21 | PARTIALLY COMPLETE | `config.py:28` default false | Owner decision | Live | Gate pass |
| Mobile: core workflows | Gate §21 | PARTIALLY COMPLETE | 39 tests; WebView 3D | Canonical path + device proof | M11, D | Gate pass |
| Security: no critical issue | Gate §21 | FAILED | unauthenticated WS | Security fix + scan | M12 | Gate pass |
| Performance: benchmark | Gate §21 | NOT VERIFIED | bundle warning only | Performance test | M12, M13 | Gate pass |
| Operations: monitoring/backups | Gate §21 | NOT VERIFIED | no evidence | Operational setup | M17 | Gate pass |
| Legal: policies published | Gate §21 | PARTIALLY COMPLETE | modals only | Full policy set | M15 | Gate pass |
| Marketing: analytics/campaigns | Gate §21 | NOT VERIFIED | no evidence | Live setup | M16 | Gate pass |

## 3.4 Final completion definition (roadmap §23, lines 1166–1191)

| Original requirement | Phase / milestone | Status | Evidence | Remaining gap | Dependencies | Acceptance criteria |
|---|---|---|---|---|---|---|
| Register/login | §23:1170 | VERIFIED COMPLETE | `auth.py` routes; `AuthModal.jsx:24-73`; 82 backend tests pass | None for this item | None | User can register/login |
| Configure plot/requirements | §23:1171 | PARTIALLY COMPLETE | `Sidebar.jsx:5-12,55-65`; `App.jsx:228-229` hardcoded | Structured brief capture | M11 | Full brief accepted |
| AI interprets requirements | §23:1172 | PARTIALLY COMPLETE | `ai_engine.py:192-216` | Structured brief output | M3 | Brief produced and consumed |
| Geometry generates valid layout | §23:1173 | FAILED | §2 runtime output | Deterministic engine | M2, M3 | Valid layout for benchmark |
| Edit 2D plan | §23:1174 | PARTIALLY COMPLETE | `FloorPlan2DCanvas.jsx` | Full editor | M4 | Roadmap §7 tools |
| 3D renders complete building | §23:1175 | PARTIALLY COMPLETE | `Model3DView.jsx` | Canonical 3D | M5 | Roadmap §8 acceptance |
| Floors/stairs/walls/openings/roof connect | §23:1176 | FAILED | `Model3DView.jsx:142-273`; `cbm_adapter.py:158-171` | Real connections and CBM entities | M1, M2, M5 | Connected model verified |
| 2D/3D synchronized | §23:1177 | PARTIALLY COMPLETE | legacy-state re-render only | CBM sync + persistence | M1, M4, M5 | Canonical round-trip |
| Save/reopen projects | §23:1178 | PARTIALLY COMPLETE | `projects.py:31-48,65-79` | CBM/revisions, web update call | M1, M9 | Reliable reload |
| Professional drawing exports | §23:1179 | PARTIALLY COMPLETE | `plans.py:147-227` | Drawing fidelity | M6 | Match validated CBM |
| Geometry-based estimate | §23:1180 | PARTIALLY COMPLETE | `boq_service.py` | Single canonical BOQ | M7 | Reproducible |
| Supported bylaws checked | §23:1181 | PARTIALLY COMPLETE | `bylaws_engine.py` | CBM rule checks | M8 | Traceable result |
| Credits accounted correctly | §23:1182 | FAILED | `plans.py:64,84` | Ledger mandatory | M10 | Atomic usage records |
| Purchase subscriptions/credits | §23:1183 | PARTIALLY COMPLETE | `payments.py`; flag false | Flag decision/provider proof | Owner, live | Verified purchase |
| Payment/renewal verified | §23:1184 | NOT VERIFIED | no live evidence | Live sandbox + production | Live | Verified workflows |
| Admin manages business | §23:1185 | PARTIALLY COMPLETE | `admin.py` | UI/live proof | Live | Admin journeys |
| Mobile experience works | §23:1186 | PARTIALLY COMPLETE | 39 local tests | Device proof, canonical path | M11, D | Device-verified |
| Security/performance/reliability gates | §23:1187 | FAILED | WS auth; §2; bundle | Fixes + tests | M12, M13 | All gates pass |
| Legal/support ready | §23:1188 | PARTIALLY COMPLETE | modals | Policies/support ops | M15 | Published |
| Analytics/launch campaigns | §23:1189 | NOT VERIFIED | no evidence | Live setup | M16 | Measurable |

---

# 4. Contradictions and unverified claims

| Prior claim | Verified reality | Evidence |
|---|---|---|
| Landing page integrated and visitors land on it (`NAKSHA_AI_PREMIUM_WEBSITE_TRANSFORMATION_REPORT.md:4-5,22`; `NAKSHA_AI_FINAL_PRE_RELEASE_QUALITY_REPORT.md:13`) | Component unreferenced; only definition exists | `LandingPage.jsx:4`; `main.jsx:1-10`; `App.jsx:1-27`; grep |
| "Zero desync", both views derive from CBM (`NAKSHA_AI_PHASE5_2D_3D_SYNC_REPORT.md:4-13`) | Web never calls CBM; 3D ignores doors/windows/levels | `api.js:29-129`; `FloorPlan2DCanvas.jsx:4`; `Model3DView.jsx:6,128-215` |
| Geometry validates overlap/polygons; bylaws enforce setbacks before finalizing; ledger secures generation (`NAKSHA_AI_COMPLETE_BUILDING_GENERATION_CAPABILITY_AUDIT.md:8-42`) | Live generation uses clamp-only validator; bylaws advisory; ledger bypassed | `geometry_validator.py:29-49`; `plans.py:49-65`; `credit_service.py:36-107` |
| 5 Marla G+1 PASS (`NAKSHA_AI_PHASE8_5MARLA_BENCHMARK_REPORT.md:4-17`) | Runtime reproduction produced out-of-plot/negative rooms | §2 finding 2 |
| Flutter analyzer clean 0 issues (`NAKSHA_AI_FLUTTER_A2_7_FINAL_QA_AUDIT.md:15`; `NAKSHA_AI_FINAL_APK_GITHUB_READINESS_REPORT.md:37`) | Current HEAD: exit 1, 4 issues; earlier claims predate `b465e09` | `flutter analyze` result; git log `-S` |
| Credit enforcement remains intact with subscriptions disabled (`NAKSHA_AI_CLOSED_TESTING_SUBSCRIPTION_DISABLE_REPORT.md:6`) | Insufficient-credit check is intentionally bypassed when flag false | `dependencies.py:43-53`; `config.py:28` |
| "Standard Alembic execution, no manual version tampering" (`NAKSHA_AI_PRODUCTION_DATABASE_FINAL_CORRECTED_RISK_AUDIT.md:15`) | Untracked SQL manually stamps `alembic_version` to an ID absent from the tracked chain | `...RECONCILIATION.sql:148-149`; `0005_prod_reconciliation.py:11` |
| "Keystore securely outside repo with safe build-time failure handling" (`NAKSHA_AI_PRE_COMMIT_SAFETY_REPORT.md:5`) | True for properties file, but `storeFile` path is machine-specific absolute | `build.gradle.kts:10,36,46-50` |

**NOT VERIFIED:** live Vercel/Render/Neon state, live LLM/provider behavior, CI run history, live analytics, physical device, signed release. No claim in this report asserts live production verification.

---

# 5. Executive summary

1. **What is genuinely complete:** JWT authentication and core FastAPI routers, health/CORS/security/rate-limit configuration, project CRUD, export endpoints, admin APIs, payment scaffolding and webhook handlers; the React studio shell with real API wiring; the 2D SVG canvas and Three.js viewer as functional UI components; Flutter client with secure storage, API helpers and 39 passing tests; a capable Shapely CBM validator and credit ledger engine **in code**. Local verification: 82 backend tests passed, frontend lint/build passed, Flutter tests 39/39 passed.

2. **What is broken or incomplete:** premium landing page integration; 25×45 G+1 geometry (out-of-plot, negative widths, overlap, no upper stair); deterministic constraint engine (absent); LLM validation bypass; CBM authority in web; 2D wall/opening/undo/snap/level editing; 3D real openings/slabs/connected floors; credit ledger bypass and unbounded generation under default flag; unauthenticated collaboration WebSocket; duplicate `0005` migration artifacts; machine-specific Android release signing; current Flutter analyzer exit 1 with four issues.

3. **Independently confirmed from the previous audit:** landing page dead code; reproduced invalid double-storey geometry; legacy `FloorPlan` active instead of CBM; credit flag/ledger findings; WebSocket auth gap; migration artifact conflict; Flutter analyzer regression; Android signing limitation.

4. **Contradictions/unverified claims:** eight material prior claims are contradicted by source or current commands (§4). Live production, provider, device and operational claims remain NOT VERIFIED; no live evidence was collected.

5. **Recommended implementation sequence:** re-baseline (Phase 0) → CBM authority (Phase 1) → constraint/geometry engine (Phase 2) → AI orchestration with mandatory validation (Phase 3) → CBM-backed 2D (Phase 4) → CBM-backed 3D (Phase 5) → drawings/exports (Phase 6) → BOQ (Phase 7) → bylaws (Phase 8) → platform/security/credits (Phases 9–10) → web+mobile UX integration (Phase 11) → security/performance (Phase 12) → executable benchmarks (Phase 13) → production verification (Phase 14) → legal/marketing/operations (Phases 15–17). Details in `NAKSHA_AI_FINAL_IMPLEMENTATION_ROADMAP_DRAFT.md`.

6. **Ready for owner approval:** **Yes** — the companion draft is a dependency-ordered, evidence-linked draft for approval. It does not replace the original approved roadmap, does not add new product scope, and does not authorize implementation.

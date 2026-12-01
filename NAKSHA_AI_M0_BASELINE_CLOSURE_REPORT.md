# NAKSHA AI — M0 BASELINE CLOSURE REPORT

**Milestone:** M0 — Baseline closure (original Phase 0)
**Repository:** `D:\Quarter04\home-builder-app`
**Branch / HEAD:** `main` / `2240d20688c93b7d0c1143f9e091e6c0aeb0320e`
**Closure date:** 2026-11-27
**Authorization:** `prompts/prompts3.md` (owner-approved instruction to begin and close M0 only)
**Verdict:** **M0 ACCEPTANCE CRITERIA SATISFIED — PASS**
**Stop condition:** M1 is not started; a separate instruction is required.

---

# 1. Approved scope and milestone sequence

## 1.1 Scope baseline and authority

- `NAKSHA_AI_MASTER_ROADMAP.md` remains the **authoritative approved scope baseline** and was not modified.
- `NAKSHA_AI_FINAL_IMPLEMENTATION_ROADMAP_DRAFT.md` is now marked **APPROVED**; its existing filename was preserved as instructed.
- No new product feature, phase, architecture stack or scope item was added. Milestone IDs M0–M17 map one-to-one to original Phases 0–17.
- Historical reports and contradictory claims are preserved as historical records. No old report was deleted, renamed, overwritten or rewritten to make earlier claims agree with current evidence. Contradictions stay indexed in `NAKSHA_AI_ROADMAP_RECONCILIATION_REPORT.md` §4.

## 1.2 Approved dependency-ordered sequence

`M0 → M1 → M2 → M3 → {M4, M8} → M5 → M6 → M7 → M9 → M10 → M11 → M12 → M13 → M14 → M15 → M16 → M17`

| Milestone | Original phase | Focus |
|---|---|---|
| M0 | Phase 0 | Baseline closure (this report) |
| M1 | Phase 1 | CBM authority; lossless adapter |
| M2 | Phase 2 | Deterministic constraint/geometry engine |
| M3 | Phase 3 | AI orchestration with mandatory validation |
| M4 | Phase 4 | CBM-backed 2D editor |
| M5 | Phase 5 | CBM-backed 3D and synchronization |
| M6 | Phase 6 | Drawings and exports |
| M7 | Phase 7 | Geometry-based BOQ |
| M8 | Phase 8 | Bylaws and location support |
| M9 | Phase 9 | Platform completion, security and revisions |
| M10 | Phase 10 | Credits, subscriptions and payments |
| M11 | Phase 11 | Premium web UI and Flutter companion |
| M12 | Phase 12 | Security, reliability and performance |
| M13 | Phase 13 | Executable quality benchmarks |
| M14 | Phase 14 | Production readiness and release verification |
| M15 | Phase 15 | Legal, business and customer operations |
| M16 | Phase 16 | Marketing and customer acquisition |
| M17 | Phase 17 | Post-launch operations |

Owner checkpoints retained: before M10 (credit policy decision), before M14 (live read-only verification and migration-artifact resolution), before M17 (public release approval). M0 checkpoint is closed by this report.

# 2. Existing 12 verified findings — implementation baseline

These findings are adopted as the baseline evidence for M1+. **No broad forensic audit was repeated for M0.** Full detail is in `NAKSHA_AI_ROADMAP_RECONCILIATION_REPORT.md` §2.

| # | Baseline finding | Status | Implementation target |
|---|---|---|---|
| 1 | Landing page never integrated; `LandingPage.jsx:4` unreferenced | FAILED | M11 |
| 2 | 25×45 ft G+1 generation reproduced out-of-plot and negative-width rooms; overlap; no upper stair | FAILED | M1, M2, M13 |
| 3 | Legacy `FloorPlan` active in web; CBM not authoritative | FAILED | M1, M4, M5, M9 |
| 4 | 2D editor supports room selection/drag/delete and button zoom only; no walls, openings, undo/redo, snapping, levels | PARTIALLY COMPLETE | M4 |
| 5 | 3D viewer uses per-room boxes, floating openings, decorative stairs; no level connections or CBM | PARTIALLY COMPLETE | M5 |
| 6 | Flutter has CBM helpers but legacy local state, `walls: []`, WebView 3D; no shared canonical pathway with web | PARTIALLY COMPLETE | M1, M5, M11 |
| 7 | Credit ledger bypassed; `SUBSCRIPTIONS_ENABLED=false` default permits unbounded generation at zero credits; tests force flag true | FAILED | M10 |
| 8 | Collaboration WebSocket has no authentication or project ownership enforcement | FAILED | M9 |
| 9 | Duplicate/conflicting `0005` migration artifacts; live revision not verified | FAILED (repo) / NOT VERIFIED (live) | M14 (inventory only at M0) |
| 10 | Current `flutter analyze` exits 1 with four issues; earlier clean claims predate commit `b465e09`; tests 39/39 pass | FAILED (current state) | M11 |
| 11 | Android release signing uses external properties file but hardcoded `C:/Users/dell/...` keystore path; CI debug only | PARTIALLY COMPLETE | M11 |
| 12 | No live production verification; preflight "fully integrated" claim contradicted by source | NOT VERIFIED | M14 |

Baseline command evidence already on record: backend `python -m pytest -q` → 82 passed; frontend `npm run lint` → 3 warnings in dead landing component, `npm run build` → success (902.8 kB bundle warning); Flutter `flutter analyze` → exit 1, 4 issues; `flutter test` → 39 passed; deterministic generator run → invalid 25×45 G+1 geometry. These were **not re-run** during M0.

# 3. Known production-verification gaps

All items below remain **NOT VERIFIED** in this closure; M0 did not collect live evidence.

| Area | Gap | Evidence status |
|---|---|---|
| Vercel | Live rendered page, deployed commit, root directory, build output at desktop/mobile | No browser/dashboard access [P] |
| Render | Live health, logs, runtime flags, actual `SUBSCRIPTIONS_ENABLED` | No dashboard access [P] |
| Neon | Live schema, applied `alembic_version`, monetization tables, backups | No live DB access [P] |
| LLM providers | Live Gemini/Groq connectivity, quota, model behavior, cost | No live calls [P] |
| Payments | Live Stripe/JazzCash/Easypaisa webhooks, renewals, refunds | No provider access [P] |
| CI/CD | Workflow run history and deploy-hook outcomes | No CI access [P] |
| Mobile | Physical device, signed APK, Play Console | No device/store access [D/P] |
| Operations | Monitoring, error reporting, restore drills, incident process | No evidence [P] |
| PRD | No product requirements document exists (`**/*PRD*` returned none) | Missing authoritative doc; not recreated |

M0 only distinguishes local source (S), automated tests (T) and local runtime (R) from genuinely verified live behavior. No live claim is made.

# 4. Migration-artifact risks and safe next steps

## 4.1 Inventory only (no action taken)

| Artifact | Observation | Evidence |
|---|---|---|
| `backend/alembic/versions/0005_prod_reconciliation.py` | Tracked revision `0005_prod_reconciliation`, down revision `0004_m3_subscription_rollover` | `:3,11-12` |
| `NAKSHA_AI_PRODUCTION_DATABASE_RECONCILIATION_MIGRATION.py` | Untracked root script declares revision `0005_production_schema_reconciliation`, same down revision | `:3,11-12` |
| `NAKSHA_AI_PRODUCTION_DATABASE_FINAL_CORRECTED_MIGRATION.py` | Untracked root script declares the same non-tracked revision ID | `:3,11-12` |
| `NAKSHA_AI_PRODUCTION_DATABASE_RECONCILIATION.sql` | Manually stamps `alembic_version` to `0005_production_schema_reconciliation` | `:148-149` |
| `NAKSHA_AI_FINAL_NEON_PRODUCTION_SCHEMA_VERIFICATION.md` | Earlier live report at `1b36798` recorded head `0004_m3_subscription_rollover` and missing monetization tables | `:6,84` |
| `NAKSHA_AI_FINAL_GIT_DEPLOYMENT_PREFLIGHT_REPORT.md` | Later claim that tracked `0005` reconciles Neon | `:39` |

## 4.2 Risks

- Two distinct revision IDs contend for the same `0004` down revision; if both ever enter the Alembic directory, the chain can branch or conflict.
- Stamping a revision ID absent from the tracked chain can leave Alembic unable to resolve history (`Can't locate revision`) on a future upgrade.
- The earlier live evidence (`0004`, missing tables) conflicts with the later preflight claim; the current live state is **NOT VERIFIED**, so neither can be declared authoritative for production.
- Execution or manual stamping could alter user data or history; this is forbidden at M0 and requires owner approval later.

## 4.3 Safe next steps (deferred to M14, not executed here)

1. Keep the inventory above as the authoritative artifact list; do not delete, rename, overwrite, execute, stamp or modify any migration or DB object.
2. At M14, with explicit owner approval, perform **read-only** live inspection of `alembic_version` and table presence; compare against the tracked chain.
3. Choose a single canonical revision path (tracked `0005_prod_reconciliation`) and document a reviewed reconciliation plan before any migration action.
4. Take and verify a backup, define rollback, and confirm a single Alembic head before any upgrade.
5. Record the decision with live evidence in `NAKSHA_AI_PHASE14_PRODUCTION_READINESS_REPORT.md`; otherwise mark NOT VERIFIED.

# 5. M1 acceptance criteria and dependencies

**M1 is not started.** It begins only on a separate instruction.

- **Objective:** Make CBM the single authoritative representation and repair the lossy adapter.
- **Dependencies:** M0 (closed by this report). No live environment or provider credentials required for M1 implementation; verification is local/test-based.
- **Relevant files:** `backend/app/models/cbm_schemas.py:4-88`, `backend/app/services/cbm_adapter.py:16-276`, `backend/app/services/geometry_validator.py:91-307`, `backend/app/routers/plans.py:169-288`, `backend/tests/test_cbm*.py`.
- **Acceptance criteria (measurable):**
  - Round-trip legacy → CBM → legacy preserves room, wall, level and opening binding with zero loss.
  - No `pass` stub and no hardcoded `room_name="Living Room"` / `wall="north"` / `lvl_0` mapping remains in the adapter.
  - Every wall, room and opening belongs to a valid level; every opening fits its host wall; no duplicate shared walls.
  - Slabs, ceilings, stairs and roof entities are represented in CBM (currently absent at `cbm_adapter.py:158-171`).
  - Versioned serialization/deserialization of legacy projects is covered by automated tests.
- **Required tests:** backend round-trip tests, level/opening validation tests, legacy-project migration tests, full `python -m pytest -q`.
- **Completion evidence:** `NAKSHA_AI_PHASE1_FINAL_CBM_AUTHORITY_REPORT.md` with test output proving CBM authority at the API boundary.

---

# 6. Change log, unresolved items and M0 verdict

## 6.1 Exactly what changed in M0

| Change | Detail |
|---|---|
| `NAKSHA_AI_FINAL_IMPLEMENTATION_ROADMAP_DRAFT.md` | Updated status to APPROVED; added explicit master-roadmap authority statement; added the three approved corrections (no repeated broad audit; historical reports preserved; migration artifacts inventory-only); rewrote M0 to a closure milestone with PASS verdict; updated M0 checkpoint row and final approval-status section. Filename preserved. |
| `NAKSHA_AI_M0_BASELINE_CLOSURE_REPORT.md` | Created (this document). |

**Nothing else changed.** No application source, configuration, environment variable, database object, migration, deployment, commit or push. No historical or prior report was modified. `NAKSHA_AI_MASTER_ROADMAP.md` is unchanged. All pre-existing untracked files were preserved.

## 6.2 Read-only checks performed

| Check | Result |
|---|---|
| `git status --short --untracked-files=no` | Empty — no tracked-file modifications |
| `git rev-parse HEAD` | `2240d20688c93b7d0c1143f9e091e6c0aeb0320e` (unchanged) |
| File-existence check before creation | `NAKSHA_AI_M0_BASELINE_CLOSURE_REPORT.md` did not exist |
| File-existence check after creation | New closure report and updated roadmap both present |

## 6.3 Remaining unresolved

The 12 baseline findings remain unresolved by design — M0 records them; M1+ resolves them. Live production verification remains NOT VERIFIED. Migration artifacts remain untouched and unreconciled until M14. No PRD exists. M1+ is not authorized to start.

## 6.4 Verdict

| M0 acceptance criterion | Result |
|---|---|
| Do not repeat broad forensic audit; use 12 findings | Satisfied |
| Historical reports/contradictions preserved | Satisfied |
| Migration artifacts only inventoried/assessed | Satisfied |
| Roadmap marked approved; master roadmap authoritative; filename preserved | Satisfied |
| Closure report documents scope/sequence, 12 findings, production gaps, migration risks/next steps, M1 criteria/dependencies | Satisfied |
| No source/config/DB/env/deploy/commit/push changes | Satisfied |
| M0 ended; M1 not started | Satisfied |

**M0: PASS — CLOSED. STOP.**

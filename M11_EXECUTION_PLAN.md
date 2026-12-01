# M11 Execution Plan

## Baseline
- Repo: D:\Quarter04\home-builder-app, branch main, HEAD 2240d20688c93b7d0c1143f9e091e6c0aeb0320e, dirty worktree preserved.
- Read: prompts15.md, M4/M5/M10 final reports, roadmap M11 section, frontend/mobile/android/CI sources.
- M4/M5/M10 are PASS WITH CONDITIONS; browser/device/live/provider verification not claimed.

## Existing working functionality
- Web studio has CBM-backed 2D editor, 3D viewer, drawings/export, BOQ, compliance, auth/profile/projects/credits modals, project save/load with revision handling.
- Flutter has auth, project list, editor screen with CBM sync endpoint call, viewer3d screen, secure token storage, exports/material/compliance screens.
- M10 closed-testing credit policy and payment hardening preserved.

## Confirmed gaps (M11)
- LandingPage not wired; root renders studio directly. No landing->auth->dashboard handoff route/state.
- Landing has decorative/factual-looking claims, hardcoded cost, broken footer links, missing workflow section, no mobile nav, pricing not aligned to authoritative catalog.
- Web responsiveness gaps: fixed sidebar/header/canvas properties/3D floating panel sizes; mobile nav absent; touch targets/overflow risk.
- Auth modal bypasses shared API layer and has local token handling; profile verify flow auto-confirms token; projects modal uses confirm/alert.
- BuyCredits modal exposes purchase flow despite SUBSCRIPTIONS_ENABLED=false policy (backend blocks, UI should be clear/disabled).
- Flutter editor loads/saves legacy floor_plan_data without CBM; toCbm emits empty walls; apply/load ignores cbm; generation hardcodes 3/2; Home 3D card opens editor; viewer uses legacy plan/isometric.
- Android release signing hardcoded to Windows path; no env/CI-secret config; CI debug-only.
- Missing M11 deliverables/evidence, no browser/mobile-web screenshots, no CBM parity artifact.

## Files to modify
- Frontend: index.html, src/App.jsx, src/components/LandingPage.jsx, src/components/Header.jsx, src/components/Sidebar.jsx, src/components/FloorPlan2DCanvas.jsx, src/components/Model3DView.jsx, src/components/AuthModal.jsx, src/components/ProfileModal.jsx, src/components/ProjectsModal.jsx, src/components/BuyCreditsModal.jsx, src/services/api.js, src/lib/* as needed, CSS/index.
- Mobile: lib/models/cbm_model.dart, lib/services/api_service.dart, lib/home_screen.dart, lib/screens/floor_plan_editor_screen.dart, lib/screens/viewer3d_screen.dart, lib/projects_screen.dart, tests.
- Android/CI: mobile/android/app/build.gradle.kts, .github/workflows/ci.yml (careful, no deploy secrets changes beyond existing), mobile/android/.gitignore if needed.
- Evidence: M11_EXECUTION_PLAN.md, M11_UI_MOBILE_EVIDENCE/*, NAKSHA_AI_PHASE11_UI_MOBILE_FINAL_REPORT.md.

## Implementation sequence
1. Wire landing/root routing and auth-aware studio handoff in App; preserve session/project state.
2. Fix landing content/links/pricing/disclaimer, remove factual/decorative claims, align to backend catalog.
3. Responsive web pass: header/sidebar/canvas/3D/modals/forms/tables at 360-1440; mobile menu and touch targets.
4. Flutter canonical CBM: model/schema 1.1.0 fields, load/save canonical cbm, use CBM endpoints, remove legacy-only generation path where safe, viewer consumes canonical data/WebView contract.
5. Android signing config env/CI secrets, clear missing-config errors, keep debug independent.
6. Tests/lint/build/analyze; capture screenshots and parity evidence.

## Test strategy
- Frontend: 
pm test, 
pm run lint, 
pm run build; browser/manual responsive checks and screenshots.
- Flutter: lutter analyze, lutter test; debug build/check where possible.
- Parity: identical brief through backend generation, compare normalized CBM on web/flutter path.

## Protected operations / limitations
- No commit/push/PR/deploy/migration/prod DB/env/secret/real payments/signing key exposure. M10 policy preserved.
- Live Vercel/root and signed release with real secrets likely NOT VERIFIED without owner-provided access/secrets.

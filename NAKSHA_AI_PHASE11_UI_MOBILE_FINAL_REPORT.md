# NAKSHA AI Phase 11 UI/Mobile Final Report

## Status
**PASS WITH CONDITIONS** (local/code-level M11 scope implemented; external browser/device/signed-release/deployed verification NOT VERIFIED)

## Scope
- Milestone: M11 Premium Web UI & Flutter Companion (prompts/prompts15.md)
- Repo: D:\Quarter04\home-builder-app, branch main
- Constraints honored: no commit/amend/push/PR/deploy/migration/prod DB/env/secret changes, no real payments/signing key exposure, no destructive cleanup, no historical report rewrite.

## What Was Implemented

### Premium responsive web UI
- Landing/studio flow: rontend/src/App.jsx adds auth-aware landing/studio handoff, sticky header, responsive studio layout, mobile sidebar <details>, and footer disclaimer.
- Landing page: rontend/src/components/LandingPage.jsx rewritten with responsive nav/mobile menu, workflow/FAQ, catalog-aligned pricing (Free/Starter/Pro/Architect/Studio), closed-testing notice (subscriptions_enabled off context), and disclaimer-safe/factual copy.
- Studio navigation: rontend/src/components/Header.jsx adds mobile menu, 44px touch targets, landing/studio actions.
- Responsive/touch polish: Sidebar.jsx, Model3DView.jsx, FloorPlan2DCanvas.jsx, modal controls updated for mobile/touch-friendly sizing.
- Modal/flow hardening: AuthModal.jsx uses shared piFetch; ProfileModal.jsx no auto token confirmation; ProjectsModal.jsx uses inline delete confirmation/error state (no browser confirm/alert); BuyCreditsModal.jsx disables purchases when pricing.subscriptions_enabled !== true with closed-testing messaging.
- Branding: rontend/index.html title/meta updated.

### Flutter companion canonical CBM alignment
- mobile/lib/models/cbm_model.dart: CBM model extended for schema 1.1.0 fields (site boundary/orientation/road access/setbacks/metadata, floor metadata/serialization).
- mobile/lib/services/api_service.dart: cbmUpdate sends {cbm, expected_revision?}; added cbmBoq, cbmCompliance, saveProject, updateProject.
- mobile/lib/screens/floor_plan_editor_screen.dart: canonical CBM load/save/generate/apply/regenerate path, project id/revision capture, 3D viewer receives canonical CBM map.
- mobile/lib/screens/viewer3d_screen.dart: rewritten to WebView-based canonical CBM 3D preview consuming CBM JSON (legacy mock-plan contract removed).
- mobile/lib/home_screen.dart: 3D preview routes to studio/editor flow.

### Android release signing / CI reproducibility
- mobile/android/app/build.gradle.kts: release signing reads env vars or external key.properties (ANDROID_KEYSTORE_PROPERTIES/Gradle property); no hardcoded machine-local signing fallback; fails with explicit GradleException when release signing is missing.
- .github/workflows/ci.yml: added 
pm test and lutter test steps.

## Verification Evidence
- Frontend tests: PASS, 41/41 (M11_UI_MOBILE_EVIDENCE/frontend_test.txt, exit 0).
- Frontend lint: PASS, exit 0, 2 pre-existing warnings in FloorPlan2DCanvas.jsx (M11_UI_MOBILE_EVIDENCE/frontend_lint_final.txt).
- Frontend build: PASS, exit 0 (M11_UI_MOBILE_EVIDENCE/frontend_build.txt).
- Flutter analyze: PASS, no issues (M11_UI_MOBILE_EVIDENCE/flutter_analyze_final_clean.txt, exit 0).
- Flutter tests: PASS, 39/39 (M11_UI_MOBILE_EVIDENCE/flutter_test_final2.txt, exit 0).
- Change summary: M11_UI_MOBILE_EVIDENCE/git_status.txt, M11_UI_MOBILE_EVIDENCE/git_diff_stat.txt, M11_UI_MOBILE_EVIDENCE/ui_responsive_notes.md, M11_UI_MOBILE_EVIDENCE/mobile_parity_notes.md, M11_UI_MOBILE_EVIDENCE/summary.md.

## Preserved Conditions / Limitations
- M4/M5/M10 PASS WITH CONDITIONS preserved; no claim that their external limitations are closed.
- M10 closed-testing policy preserved: SUBSCRIPTIONS_ENABLED=false behavior, 24-credit one-time allocation marker, 8-credit reserve/commit/release, no live payments/real-money claims. Existing payment/credit code paths were not regressed by targeted verification.
- No fake-green claims for live Vercel/browser/device/signed-release/deployed/provider verification.

## NOT VERIFIED
- Live Vercel root rendering and deployed frontend behavior.
- Browser responsive screenshots at 375/768/1280 on real browser/devices.
- Real mobile device/emulator runtime screenshots and touch validation.
- Signed Android release build with real owner/CI secrets.
- Three.js CDN availability/offline behavior inside Flutter WebView on target devices.
- Full feature parity for every web module on mobile (BOQ/compliance/report/collaboration/export UX depth) beyond canonical CBM load/save/generate/3D path.

## Residual Risks / Gaps
- Flutter parity is **partial/targeted**: canonical CBM contracts and core flows are aligned, but mobile does not yet provide full UX parity for all web studio modules.
- Viewer3D in Flutter depends on CDN-loaded Three.js in WebView; should be bundled locally or validated on-device before release.
- Android release signing now fails fast when unconfigured; CI/release requires owner-provided secrets/properties.

## Recommendation
**Proceed conditionally**: M11 local code/tests are green for implemented scope, but keep M11 externally conditional until browser/device screenshots, signed-release build with secrets, and deployed smoke checks are captured.

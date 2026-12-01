# M11 Mobile Parity Notes

## Canonical CBM/backend alignment implemented
- mobile/lib/models/cbm_model.dart: added schema 1.1.0 fields including site boundary/orientation/road access/setbacks metadata, floor metadata, and level serialization parity fields.
- mobile/lib/services/api_service.dart: cbmUpdate sends {cbm, expected_revision?}; added cbmBoq, cbmCompliance, saveProject, updateProject.
- mobile/lib/screens/floor_plan_editor_screen.dart: loads/saves canonical CBM through backend project/CBM endpoints, stores project id/revision, generate/apply/regenerate uses CBM generation, export/save flows updated, 3D viewer receives canonical CBM map.
- mobile/lib/screens/viewer3d_screen.dart: rewritten as WebView-based canonical CBM viewer consuming CBM JSON directly (no legacy mock-plan contract).
- mobile/lib/home_screen.dart: 3D preview card routes into studio/editor instead of legacy mock-plan viewer.

## Android release/signing reproducibility
- mobile/android/app/build.gradle.kts: release signing reads env vars ANDROID_KEYSTORE_PATH/PASSWORD/ALIAS/PASSWORD or ANDROID_KEYSTORE_PROPERTIES/Gradle property; fails with explicit GradleException when release signing is not configured. No hardcoded machine-local fallback path.
- .github/workflows/ci.yml: added frontend test and lutter test steps.

## Automated verification
- lutter analyze: PASS with 1 warning (M11_UI_MOBILE_EVIDENCE/flutter_analyze_final6.txt).
- lutter test: PASS, 39/39 (M11_UI_MOBILE_EVIDENCE/flutter_test_final2.txt).

## NOT VERIFIED / gaps
- No real signed release build executed (requires owner/CI secrets).
- No Android/iOS emulator/device runtime screenshots captured in this environment.
- Mobile feature parity is partial: editor/3D/save/load/generate aligned to canonical CBM, but full parity for all web modules (BOQ detail UX, compliance/report UX, collaboration, exports UX parity, advanced edit semantics) is not fully proven.
- iewer3d_screen.dart uses Three.js from CDN in WebView; offline/device behavior NOT VERIFIED.

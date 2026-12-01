# M11 Final Acceptance Verification Report

## Status
**M11 remains PASS WITH CONDITIONS** (cannot be upgraded to PASS).

## Scope / Constraints
- Read-only verification pass only. No source/dependency/migration/env/secret/commit/push/PR/deploy changes made.
- Repo: D:\Quarter04\home-builder-app, branch main, HEAD 2240d20.
- Evidence dir: M11_FINAL_VERIFICATION_EVIDENCE/.

## Acceptance Criteria

| Criterion | Status | Evidence | Notes |
|---|---|---|---|
| Web responsive verification (375/768/1280, actual browser, key flows) | **PASS WITH CONDITIONS** | M11_FINAL_VERIFICATION_EVIDENCE/web_*, web_capture.json, web_capture2.json, capture_web.py, capture_web2.py | Playwright Chromium used against local rontend/dist (127.0.0.1:4173). Screenshots captured at 375/768/1280; no horizontal overflow detected in capture2. Not full authenticated end-to-end coverage for dashboard/project workflow/2D/3D/BOQ/compliance/exports/credits/profile; 375 initial networkidle timeout in first run; some selectors hit landing/modal overlays. Not deployed Vercel verification. |
| Flutter runtime verification (emulator/device, auth/load/CBM save/update/2D/3D) | **NOT VERIFIED** | lutter_devices.txt, env_check.txt, indings.md | lutter devices: Windows/Chrome/Edge only. lutter emulators: none. db unavailable. No Android/iOS device/emulator. Prior lutter test/lutter analyze are not runtime device evidence. |
| Android release verification (real signing config via env/CI secrets; build if available) | **NOT VERIFIED** | env_check.txt, indings.md | No ANDROID/KEYSTORE/SIGN env vars detected in local environment; CI secrets not accessible. No release build attempted; no secrets created/exposed. |
| Deployment verification (actual deployed Vercel; premium landing/auth handoff/studio/responsive/backend) | **FAIL** | deployed_probe.json, deployed_check.json, deployed_check2.json, deployed_*.png, check_deployed.py, check_deployed2.py | https://naksha-ai.vercel.app returns 200 but renders old "Building Plan (Naksha) Form" page (	itle: nakashaai), not M11 premium landing/studio. M11 responsive landing/studio not live on inspected deployed root. No deploy/env changes made. |
| Flutter/Web CBM parity (identical controlled inputs, compare canonical CBM outputs) | **NOT VERIFIED** | mobile_parity_notes.md (prior), indings.md | No authenticated runtime controlled-input comparison executed across web and Flutter. Code-level canonical CBM alignment exists, but runtime output parity unproven. |

## Commands / Checks
Recorded in M11_FINAL_VERIFICATION_EVIDENCE/commands_run.txt. Key checks: git branch/HEAD, tool/env presence, lutter devices --machine, lutter emulators, local static server for rontend/dist, Playwright captures, deployed Vercel probes/captures.

## Conclusion
**Do not upgrade M11 to PASS.** M11 must remain **PASS WITH CONDITIONS** due to deployment FAIL (M11 UI not live on inspected Vercel root) and NOT VERIFIED runtime/device/signed-release/CBM parity gaps. Stop for explicit owner approval before any remediation or M12.

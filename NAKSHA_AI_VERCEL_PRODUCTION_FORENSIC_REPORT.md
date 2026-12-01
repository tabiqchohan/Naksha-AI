# Naksha AI Vercel Production Forensic Report

## Scope
Read-only investigation of why `https://naksha-ai.vercel.app` serves the old Naksha interface instead of the M11 premium landing/studio. No source/config/env/deploy/git-write actions taken.

## 1) Confirmed Root Cause (evidence-supported)
**Production is serving an old deployed artifact that does not match the current M11 local build; the M11 premium landing/studio changes are not present in the currently committed HEAD and are only present as uncommitted working-tree changes.**

Evidence:
- **Production content is old**: `VERCEL_FORENSIC_EVIDENCE/production_index.html` has `<title>nakashaai</title>`, `/assets/index-CSagP44z.js`, `/assets/index-Bf8S15C4.css`, `/vite.svg`. `production_headers.json`/probe show Vercel HIT, `last-modified Mon, 23 Nov 2026 21:34:09 GMT`. `prod_js_fingerprint.txt`: `has_old_form=True`, `has_m11_landing=False`, `has_start_designing=False`.
- **Local M11 build is different**: `frontend/dist/index.html` has `Naksha AI | Architectural Intelligence`, `/assets/index-C-yO8xKm.js`, `/assets/index-DzjPnuzq.css`, favicon/description. `local_build_fingerprint.txt`: `has_start_designing=True`, no old form. `index_diff.txt` shows direct HTML/asset mismatch.
- **Current committed HEAD lacks M11 landing/studio wiring**: `git_head.txt` = `2240d20688c93b7d0c1143f9e091e6c0aeb0320e` (`feat: launch premium Naksha AI website and fix closed-testing generation`, 2026-11-27). `git show HEAD:frontend/index.html` still has `<title>frontend</title>`; `git show HEAD -- frontend/src/App.jsx frontend/index.html frontend/src/main.jsx` shows no M11 App/index/main changes; `HEAD` added `LandingPage.jsx` but not the M11 wiring. `origin/main` resolves to same SHA (`origin_main.txt`).
- **M11 wiring exists only in dirty worktree**: `git_status.txt` / `m11_frontend_modified.txt` show modified `frontend/src/App.jsx`, `frontend/src/components/LandingPage.jsx`, `frontend/index.html` (also many other uncommitted files). Worktree diff stat: 623 insertions/308 deletions across those 3 files.

## 2) Vercel Configuration / Access Findings
- **Repo config present**: `frontend/vercel.json` exists with `buildCommand: npm run build`, `outputDirectory: dist`, SPA rewrite to `/index.html`. No root `vercel.json`. (`frontend/vercel.json`)
- **No read-only Vercel project metadata access**: No `.vercel` directory, no `vercel` CLI, no Vercel env vars (`env_check`/command output). Cannot verify Vercel project identity, connected GitHub repo, production branch, root directory setting in dashboard, framework preset, production deployment commit SHA, or domain assignment from Vercel API/UI.
- **Production domain responds**: `https://naksha-ai.vercel.app` returns 200; Vercel headers show `server: Vercel`, `x-vercel-cache: HIT`, `x-vercel-id` present, old `Last-Modified`. Alternate URL `naksha-ai-git-main-tabiqchohans-projects.vercel.app` also 200; `naksha-ai-tabiqchohan.vercel.app` 404 (from M11 final verification probe). This confirms domain is live on Vercel but does not prove which Git commit/deployment it maps to without Vercel dashboard/API access.

## 3) Production vs Local / Commit Comparison
| Item | Production | Local dist (M11 working build) | HEAD/origin/main |
|---|---|---|---|
| Title | `nakashaai` | `Naksha AI | Architectural Intelligence` | `frontend` (`HEAD:index.html`) |
| JS asset | `/assets/index-CSagP44z.js` | `/assets/index-C-yO8xKm.js` | N/A (source not built in git) |
| CSS asset | `/assets/index-Bf8S15C4.css` | `/assets/index-DzjPnuzq.css` | N/A |
| Old form marker | Present (`has_old_form=True`) | Absent | N/A |
| M11 landing marker | Absent | `Start Designing` present | LandingPage file exists in HEAD, but App/index wiring not in HEAD |
| Last modified | Mon, 23 Nov 2026 21:34:09 GMT | Local build artifacts in workspace | HEAD 2026-11-27 commit; origin/main same SHA |

## 4) Unresolved Possibilities (not provable read-only without Vercel access)
- Vercel project may be connected to a different repo/branch/root, or production domain may be assigned to an older deployment; cannot confirm without dashboard/API token.
- Vercel may be building from `origin/main` HEAD (2240d20) but that commit does not contain M11 App/index wiring; this would also produce non-M11 output. Exact deployed commit SHA unverified.
- Production could be pinned/promoted to an older deployment; cannot confirm.
- Cached CDN/Vercel edge HIT observed, but cache is not root cause because HTML asset references themselves are old.

## 5) Exact Corrective Action Proposed (NOT executed)
1. **Owner decision/verification first (Vercel dashboard read-only):** confirm project `naksha-ai` is connected to `tabiqchohan/Naksha-AI`, production branch `main`, root directory `frontend` (if applicable), build `npm run build`, output `dist`, and production domain assigned to latest production deployment.
2. **Code/repo fix:** commit the M11 frontend wiring changes (`frontend/src/App.jsx`, `frontend/src/components/LandingPage.jsx`, `frontend/index.html`, related M11 files already intended), ensure tests/build pass, then push to the connected production branch. Do not include secrets/unrelated artifacts.
3. **Deploy:** trigger/redeploy production from the correct commit in Vercel; verify deployed commit SHA and asset fingerprint match local M11 build.
4. **Post-deploy verification:** hard-refresh/check `https://naksha-ai.vercel.app` for M11 title/assets/landing/studio/auth handoff at 375/768/1280 and backend integration.

## 6) Is Production Domain Connected to Expected M11 Code?
**No evidence that it is serving expected M11 code.** It is serving old pre-M11 artifacts. Connection to expected *repo* cannot be fully confirmed without Vercel dashboard/API access; however, even `origin/main` HEAD lacks M11 App/index wiring, so pushing current HEAD alone would not be sufficient until M11 working-tree changes are committed.

## Evidence Index
- `VERCEL_FORENSIC_EVIDENCE/git_branch.txt`, `git_head.txt`, `git_log.txt`, `git_status.txt`, `git_remote.txt`, `origin_main.txt`, `head_frontend_files.txt`, `m11_frontend_modified.txt`
- `VERCEL_FORENSIC_EVIDENCE/production_index.html`, `production_headers.json`, `prod_probe.txt`, `prod_js_fingerprint.txt`, `deployed_check*.json/png` (from M11 final verification)
- `VERCEL_FORENSIC_EVIDENCE/index_diff.txt`, `fingerprints.txt`, `local_build_fingerprint.txt`
- Config/source inspected: `frontend/vercel.json`, `frontend/package.json`, `frontend/vite.config.js`, `frontend/src/main.jsx`, `frontend/src/App.jsx`, `frontend/src/components/LandingPage.jsx`, `frontend/index.html`

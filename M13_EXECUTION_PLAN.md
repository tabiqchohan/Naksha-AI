# M13 Execution Plan

## Baseline
- Branch main, HEAD 2240d20, dirty worktree preserved. No commit/push/deploy/prod DB/env changes.
- M12 PASS WITH CONDITIONS (local hardening verified; npm audit vulns, pip-audit unavailable, prod/Vercel/external runtime NOT VERIFIED). M11 PASS WITH CONDITIONS (Vercel old bundle). M10 closed-testing preserved.
- M2 deterministic geometry is authority; M3 AI orchestration must not bypass validation.

## Scope
- Build reproducible M13 architectural quality benchmark harness over existing supported CBM/geometry modules.
- Cover supported fixtures: 5 marla 25x45 G+1 benchmark, ground and G+1, multi-floor where supported, supported building types (house/plaza/shop/warehouse/duplex where engine supports), different plot proportions/orientations, setbacks/jurisdiction variations, adjacency/circulation, doors/windows/stairs, constrained plots. Do not claim unsupported types implemented.
- Measure quality dimensions: plot containment, non-positive/zero dims, overlaps/unusable spaces, wall continuity/connectivity, opening host validity/intersections, door/window placement/access, adjacency, circulation, stair connectivity/floor consistency, setback/coverage compliance, CBM validation, 2D/3D consistency, drawing/export consistency, BOQ reproducibility.
- Separate hard failures, soft warnings, advisory recommendations. Explainable scoring with thresholds/rationale/hard-failure override; no professional certification claim.
- Deterministic regression: identical inputs reproducible; malformed/infeasible fail safely; AI cannot bypass geometry validation.
- Cross-module regression: benchmark CBMs compatible with 2D editor validation, 3D scene contract, drawings/exports, BOQ, bylaws/compliance, project revisions/persistence where feasible locally.

## Planned implementation
1. Inspect M2 geometry/validation/constraint/layout/CBM modules and existing tests.
2. Add `backend/app/services/architectural_quality_benchmark.py` (or equivalent) with deterministic benchmark fixtures, dimension checks, hard/soft/advisory classification, scoring, fingerprinting.
3. Add `backend/tests/test_m13_architectural_quality.py` with reproducible fixtures, malformed/infeasible cases, deterministic equality, cross-module smoke checks using existing services.
4. Run targeted and broader relevant backend/frontend tests; capture evidence under `M13_ARCHITECTURAL_QUALITY_EVIDENCE/`.
5. Write `NAKSHA_AI_PHASE13_ARCHITECTURAL_QUALITY_FINAL_REPORT.md` with exact commands, counts, fingerprints, results, failures, limitations.

## Risks/constraints
- Existing worktree dirty/untracked; preserve all.
- Some building types/configurations may be partially supported; report unsupported explicitly.
- No browser/device/manual visual certification; no professional/legal approval claims.

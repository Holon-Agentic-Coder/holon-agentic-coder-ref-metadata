---
# holon-agentic-coder-ref-metadata-0785
title: "Stage 2 accepts stall-salvaged plans missing ## Touch Set (touch_set null), failing only at Stage 3 admission"
status: completed
type: bug
priority: high
tags:
  - flow
  - stage-2
  - holon-agentic-coder
created_at: 2026-12-06T21:43:14Z
updated_at: 2026-12-06T23:18:51Z
---

## Notes

Found by the 2026-12-06T21:38:10Z fifth-merge self-improvement audit (`todo/flow-hac-org-quota-classification.log` on
`holon-agentic-coder@82456afc6`).

### Evidence

- On Bean `0779` (`todo/flow-hac-org-quota-classification.log:82-124`), Stage 2 planner (`agy` on `gemini-4-neon`) hit
  the 90s `plan stall budget` twice (`90.2s`, `90.3s`), exited with code `1`, and left a partial 1,583-byte plan missing
  `## Step ...`, `### Strategy Rationale`, and `## Touch Set`.
- `apps/sandbox-executor/src/sandbox_executor/entrypoint/planner_helpers.py:191` logged
  `Warning: the plan has no '## Touch Set' section; recording touch_set as null.` and committed the incomplete plan row
  (`P-1796591765-ANA-G4N-2`).
- `apps/sandbox-executor/src/sandbox_executor/flow/stages/plan.py` (`check_touch_set()`, lines 180-196) checks only
  `_malformed_touch_set_bullets` and `_out_of_scope_touch_set_paths`; when `## Touch Set` is completely absent, Stage 2
  declared `success` (`EV=69.09`, `4.5m`) and proceeded to Stage 3, where Stage 3 admission immediately refused `27.3s`
  later (`the plan row of P-... records no touch set or could not be read`), forcing a manual `--from-stage plan` resume
  (`185.3s` `base-ci` wait + `583.6s` re-plan; ~`13m` wasted).

### Proposed Change

1. In `flow/stages/plan.py` (`check_touch_set()`) and/or `entrypoint/planner_helpers.py`, fail closed in Stage 2
   whenever the plan markdown has no `## Touch Set` section or `plan_row.get("touch_set") is None` (distinguishing an
   explicit empty `## Touch Set` from a missing section / truncated stall-salvaged output), returning a Stage 2 failure
   (or triggering a retry) instead of committing a `touch_set: null` plan and entering Stage 3.
2. Add hermetic regression tests in `apps/sandbox-executor/tests/` covering a stall-salvaged plan lacking `## Touch Set`
   and verifying Stage 2 fails cleanly before Stage 3 runs.

### Expected Gain & Cost

- Saves ~`8–13m` per stall-truncated Stage 2 run by refusing/retrying inside Stage 2 instead of committing a broken
  plan, entering Stage 3, refusing, and waiting through a resume `base-ci` gate.
- Cost: small validation check in `flow/stages/plan.py` / `planner_helpers.py` and unit tests.
- 2026-12-06T22:16:12Z: Launched flow hac-fail-closed-null-touch-set (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap; scoped to flow/stages/plan.py + plan_scope_guard.py to avoid PR #592 overlap on
  planner_helpers.py); launch_readiness, holon intent-check (Missing: none), and intent_coverage green.
- 2026-12-06T23:09:20Z: PR #624 (hac-fail-closed-null-touch-set, head a50d36c9) verified READY: consensus APPROVED on
  25b91442, Stage 5 calibrated (P-1796595479-ANA-G4N_calibration.md, EV pred 47.03 / actual 41.71, delta -5.32), 18/18
  CI green, MERGEABLE/CLEAN, zero docstring/non-# why comment regressions, test files <=617L < 900L; awaiting maintainer
  merge (expanded 7-PR batch check queued).

## Acceptance

- Stage 2 (`flow/stages/plan.py` / `entrypoint/planner_helpers.py`) fails closed (does not exit `success`) when a plan
  markdown lacks a `## Touch Set` section (`touch_set` missing / `null`).
- A hermetic test under `apps/sandbox-executor/tests/` verifies that a partial/salvaged plan missing `## Touch Set` is
  rejected in Stage 2 before Stage 3 starts.
- Full `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Resolution

Delivered via [PR #624](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/624)
(`hac-fail-closed-null-touch-set`) and merged into `main` (`debd441f`, full SHA
`debd441fd08d4ff1c8d83ed4d3ea46d3deb4a6a5`):

- **Merge-Time Readiness (`pr_readiness.py --record`)**:
  `READY: PR #624 (Holon-Agentic-Coder/holon-agentic-coder) — head a50d36c9 (gates: consensus=ok, calibration=ok, pipeline=ok)`;
  review `APPROVED` on `25b91442`; 18/18 CI checks `SUCCESS`; Stage 5 calibration `calibrate=success`
  (`plans/I-1796595452-hac-fail-closed-null-touch-set/P-1796595479-ANA-G4N_calibration.md`).
- **Key Architectural Deliverables**:
  - Updated `apps/sandbox-executor/src/sandbox_executor/flow/stages/plan.py` (`PlanStage.check_touch_set`),
    `apps/sandbox-executor/src/sandbox_executor/flow/stages/plan_scope_guard.py`, and
    `apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.json` so Stage 2 validates that plan markdown contains
    an explicit `## Touch Set` section and `plan_row.get("touch_set")` is not `None`, failing closed via
    `StageStatus.FAILED` when missing/null while continuing to accept explicit `## Touch Set` with `- none` or valid
    path entries.
- **Verification & Tests**: Updated `apps/sandbox-executor/tests/flow/helpers.py` and added hermetic regression tests in
  `apps/sandbox-executor/tests/flow/stages/test_plan_scope_guard.py` and
  `apps/sandbox-executor/tests/flow/stages/test_plan_touch_set_format.py`; 18/18 PR CI checks passed.
- **Holon Flow Traversal**: All 5 stages (Intent `I-1796595452-hac-fail-closed-null-touch-set` -> Plan
  `P-1796595479-ANA-G4N` -> Execute `E-1796595745-ANA-G4N` -> Review Loop 1 iteration -> Calibration) completed
  successfully.

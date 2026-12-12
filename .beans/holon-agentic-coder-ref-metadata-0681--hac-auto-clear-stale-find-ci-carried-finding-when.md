---
# holon-agentic-coder-ref-metadata-0681
title: "HAC: auto-clear stale FIND-CI carried finding when head CI is green before pre-iteration resolver"
status: completed
type: bug
priority: high
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - review-loop
  - agent-loop-economics
created_at: 2026-12-03T08:03:21Z
updated_at: 2026-12-03T13:26:59Z
---

## Problem

On PR #496 (`hac-flow-github-launcher-acyclic`, Bean `0531` Slice 3), Stage 4 halted at iteration 4 with
`rejected: no-convergence` after spending `44.0 min` across iterations 2–4 despite 3/3 `APPROVED (0/0/0)` and 18/18
GitHub CI `SUCCESS` (`ci_head all_passed=True`). In
`apps/sandbox-executor/src/sandbox_executor/flow/review/carried_findings.py` (lines 171–249), `_clear_stale_ci_finding`
only runs inside `_handle_clean_tree_outcome` when `outcome.error` contains `"nothing to commit"`. When the resolver
exits with `outcome.error is None` and leaves `FIND-CI-001` as `disposition="open"` / `rejection_reason=None` (for
example, refusing to touch out-of-scope pre-existing `plans/**/*.md` files), `_run_pre_iteration_carried_pass` returns
`remaining=[FIND-CI-001]` without probing CI, and every subsequent iteration remains blocked by
`_finding_outcome_blockers` until `no-convergence`.

## Proposed Change

1. In `_run_pre_iteration_carried_pass` (`apps/sandbox-executor/src/sandbox_executor/flow/review/carried_findings.py`),
   if `_is_sole_ci_finding(carried)` and `deps.probe_ci` reports green (`_ci_status_is_green`), clear the stale
   `FIND-CI-*` finding immediately before invoking the resolver pass.
2. After `resolve_carried_first` returns `outcome.error is None`, if `remaining` is still a sole `FIND-CI-*` and
   `deps.probe_ci` reports green (`_ci_status_is_green`), clear it instead of returning an open `FIND-CI-*` blocker.
3. Add hermetic unit tests in `apps/sandbox-executor/tests/flow/review/test_carried_findings.py` covering both paths.

## Acceptance Criteria

- [x] `_run_pre_iteration_carried_pass` clears a sole `FIND-CI-*` finding before dispatching the resolver when head CI
      is already green (`_ci_status_is_green`).
- [x] When a pre-iteration resolver returns `outcome.error is None` with `FIND-CI-*` still open and head CI is green,
      `_run_pre_iteration_carried_pass` clears the stale `FIND-CI-*` instead of blocking consensus.
- [x] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Notes

- Target repository: `holon-agentic-coder`
  (`apps/sandbox-executor/src/sandbox_executor/flow/review/carried_findings.py`).
- Source: PR #496 Stage 4 `no-convergence` halt on stale carried `FIND-CI-001` (44.0 min wasted, Aspect 12 agent-loop
  economics).

## Resolution

- **Merged ([PR #508](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/508),
  `hac-clear-stale-find-ci-green`):** Completed all 5 stages and merged into `main` as
  `66be41166781424bd7fd917cfb1ec37e275e9152` at `2026-12-03T13:19:23Z`, updating `_run_pre_iteration_carried_pass` in
  `flow/review/carried_findings.py` to auto-clear stale sole `FIND-CI-*` carried findings whenever head CI is green
  (`_ci_status_is_green`) before and after pre-iteration resolver passes.
  - **Readiness (`pr_readiness.py 508 --record`)**: Head `c322edfa90be887953b92619332e9f4bc4b6e687`, Consensus
    `APPROVED` (`4cf56578`), `15/15` CI `SUCCESS`, Stage 5 calibration at
    `plans/I-1796298029-hac-clear-stale-find-ci-green/P-1796298053-ANA-G4N_calibration.md`,
    `gates: consensus=ok, calibration=ok, pipeline=ok`.
  - **Status**: Closed; worktree and branches pruned.

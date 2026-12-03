---
# holon-agentic-coder-ref-metadata-0661
title: "Stage 4 fixed-head CI settle wait blocks resolver pushes up to 30 min on macos-latest queue stalls"
status: completed
type: feature
priority: high
tags:
  - holon-agentic-coder
  - flow
  - stage-4
  - ci
created_at: 2026-12-02T23:00:39Z
updated_at: 2026-12-03T01:40:36Z
---

## Notes

### Evidence (2026-12-02 fifth-merge audit, `HAC #471` and `#473`)

- In `todo/flow-exec-notes-format-before-commit.log` (`HAC #471`) and `todo/flow-fixed-run-logs-and-noise-rerun.log`
  (`HAC #473`), after the resolver container finished fixing findings and passed local `uv run task lint` and
  `uv run task test` in `2.77–6.32 min`, the host waited on the _superseded_ head's CI (`fixed_run_failures.py` /
  `settle_pending_ci` with `1800 s` budget) before pushing the resolver's commit:
  - `HAC #471` (`c5900534`): waited **`21.40 min`** (`1283.89 s`, `13:18:26Z`–`13:39:50Z`) while `build (macos-latest)`
    and `unit (macos-latest, shard 1 of 2)` sat queued and were cancelled at `~30–31.5 min`.
  - `HAC #473` iter 1 (`e6b384d7`): waited **`29.55 min`** (`1772.98 s`, `13:33:15Z`–`14:02:48Z`) until
    `build (macos-latest)` was cancelled at `40.8 min`.
  - `HAC #473` iter 2 (`b263d3cd`): waited **`27.17 min`** (`1629.93 s`, `14:11:52Z`–`14:39:02Z`) until all three
    `macos-latest` legs were cancelled at `32.8–35.7 min`.
- Across those `3` resolver passes, **`78.12 min`** (`med 27.17 min`) were spent waiting on superseded heads whose
  `macos-latest` legs never finished cleanly anyway (and whose cancellations were then handed over as
  `Fixed head ... run: N failed check(s)`).

### Proposed Change

1. Cap `fixed_run_failures.py`'s settle wait before a resolver push with a short bounded budget (or wait only until fast
   `ubuntu-latest` / `hygiene` / `integration` checks finish, e.g., `<= 120–180 s`, rather than blocking up to `1800 s`
   on queued `macos-latest` runners for a commit that is already being replaced).
2. Alternatively / additionally, when a resolver commit is about to supersede the head and `macos-latest` checks are
   still `queued` past a short grace period, push immediately without waiting for queued `macos-latest` runners
   (recording only completed failures, never treating superseded-head `macos-latest` queue delays as blockers).
3. Add hermetic unit tests in `apps/sandbox-executor/tests/flow/review/test_fixed_run_failures.py` verifying the bounded
   settle behaviour.

### Expected Gain & Cost

- Eliminates up to **`21–30 min` per resolver iteration** (`78.1 min` across `#471` and `#473`) when `macos-latest`
  runners are queued, reaching the new head's fresh CI run sooner.
- Cost: small change in `apps/sandbox-executor/src/sandbox_executor/flow/review/fixed_run_failures.py` and tests.

## Acceptance Criteria

- [x] Fixed-head CI settle before a resolver push is bounded by a short wait (e.g., `<= 180 s` or fast-leg completion)
      so queued `macos-latest` runners on the superseded head never stall the resolver push for `20–30 min`.
- [x] All completed failures observed within that window are still recorded in `review_state['fixed_runs']`.
- [x] Hermetic tests pass under `uv run pytest`, `uv run task lint` passes, and self-explaining code holds.

## Resolution

- Merged
  [Holon-Agentic-Coder/holon-agentic-coder#483](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/483)
  (`0296f4fba70be21f811139d9ca4857334fe04a45`, `2026-12-03T01:36:47Z`; `pr_readiness.py 483 --record` = `READY`,
  consensus `APPROVED` on `d1ee8fb4`, `18/18` checks `SUCCESS`, calibrated at
  `plans/I-1796258866-hac-bound-fixed-head-ci-wait/P-1796258933-CLA-CO5.5_calibration.md`).
- Bounded superseded fixed-head CI settle in
  `apps/sandbox-executor/src/sandbox_executor/flow/review/fixed_run_failures.py` with hermetic unit tests in
  `tests/flow/review/test_fixed_run_failures.py` and `tests/test_review_loop_fixed_run.py`; pruned worktree
  `flow-hac-bound-fixed-head-ci-wait`.

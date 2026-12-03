---
# holon-agentic-coder-ref-metadata-0681
title: "HAC: auto-clear stale FIND-CI carried finding when head CI is green before pre-iteration resolver"
status: in-progress
type: bug
priority: high
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - review-loop
  - agent-loop-economics
created_at: 2026-12-03T08:03:21Z
updated_at: 2026-12-03T11:39:43Z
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

- [ ] `_run_pre_iteration_carried_pass` clears a sole `FIND-CI-*` finding before dispatching the resolver when head CI
      is already green (`_ci_status_is_green`).
- [ ] When a pre-iteration resolver returns `outcome.error is None` with `FIND-CI-*` still open and head CI is green,
      `_run_pre_iteration_carried_pass` clears the stale `FIND-CI-*` instead of blocking consensus.
- [ ] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Notes

- Target repository: `holon-agentic-coder`
  (`apps/sandbox-executor/src/sandbox_executor/flow/review/carried_findings.py`).
- Source: PR #496 Stage 4 `no-convergence` halt on stale carried `FIND-CI-001` (44.0 min wasted, Aspect 12 agent-loop
  economics).

## Resolution

- **Launched (`hac-clear-stale-find-ci-green`, Slot 6):** `todo/intent-0681-hac-clear-stale-find-ci-green.json`
  (`antigravity-agent` / `gemini-4-neon`, `todo/intent-coverage-0681.json`) targeting
  `apps/holon-agentic-coder/flow-hac-clear-stale-find-ci-green`. Scope: `flow/review/carried_findings.py`,
  `tests/flow/review/test_carried_finding_clean_tree.py`, `tests/test_review_carried_findings.py` (`holon intent-check`
  = 0 missing, 0 warnings; `coverage_refusal = None`; 0 overlap across all 8 slots).

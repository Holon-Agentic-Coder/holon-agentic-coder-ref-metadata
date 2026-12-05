---
# holon-agentic-coder-ref-metadata-0737
title:
  "HAC test pollution: patching sandbox_executor.flow.run_review_loop_cli pins the lazy export and breaks
  test_flow_default_branch_worktree review --local tests"
status: completed
type: bug
priority: critical
tags:
  - holon-agentic-coder
  - tests
created_at: 2026-12-05T11:14:32Z
updated_at: 2026-12-05T12:44:46Z
---

## Notes

Found while driving the main-red batch fix (PR #597).

### Evidence

- PR #597 `Workspace survival (ubuntu-latest)` (stress canary) fails twice (runs 47508952099 attempt 1 and 2):
  `tests/test_flow_default_branch_worktree.py::test_direct_entry_points_run_on_another_branch[review --local --dry-run]`
  and `[review-loop --local --dry-run]` exit 1 with "Consensus blocked ... 0 reviewer verdict(s)": the real review loop
  ran instead of the patched one.
- Reproduced locally on origin/main (9935ff1), on e1339dc and on the PR head:
  `uv run pytest apps/sandbox-executor/tests/test_preflight.py apps/sandbox-executor/tests/test_flow_default_branch_worktree.py`
  gives 2 failed; the second file alone passes (29 passed). The bug is older than the PR. Whether it shows up depends on
  which tests xdist puts together on one worker.
- Cause: `cli/commands/review.py:122` does `from sandbox_executor.flow import run_review_loop_cli`. Tests that
  monkeypatch the string target `sandbox_executor.flow.run_review_loop_cli` (test_preflight.py:621,
  test_review_loop.py:375, cli/test_flow_cli.py:407) leave the real function set as a plain package attribute when the
  patch is undone, so the lazy `__getattr__` is never used again. `_run_direct` in test_flow_default_branch_worktree.py
  patches only `flow.review.cli.run_review_loop_cli`, so it is bypassed.

### Fix

- In `test_flow_default_branch_worktree.py` `_run_direct`, also patch `sandbox_executor.flow.run_review_loop_cli` (the
  name the CLI imports), or delete the pinned package attribute when the patch is undone. Check other tests that patch a
  lazy flow export by its `sandbox_executor.flow.<name>` string target.

- launched 2026-12-05T12:08:06Z: flow hac-review-cli-patch-pollution (claude-agent/opus, --main-red-fix 0737); fix =
  _run_direct patches the looked-up name sandbox_executor.flow.run_review_loop_cli. Repro confirmed on 268a5962 (2
  failed); main CI on 268a5962 red only on Test - Stress / Workspace survival with these 2 tests.
- post-merge #597 (2026-12-05T12:09:53Z): main_ci_check on `268a5962` red only on `Workspace survival (ubuntu-latest)`
  (run 47517285112): canary 2 failed, 6223 passed, both
  `test_flow_default_branch_worktree.py::test_direct_entry_points_run_on_another_branch` `[review --local --dry-run]` /
  `[review-loop --local --dry-run]` (this signature). Duplicate auto-bean 0751 scrapped into this one. HOLD LAUNCHES on
  HAC stays until this fix merges and main is green.
- 2026-12-05T12:34:47Z: PR #598 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/598) consensus 3/3 at
  iteration 1 (0/0/0 findings, no Nits), calibrated (EV 59.62 -> 65.87, report in PR diff), MERGEABLE/CLEAN, all checks
  green incl. Workspace survival on code head 380ff7d. Awaiting maintainer merge. Not changed in this PR (bean's 'check
  other tests' item): other tests patching lazy flow exports by string target were grepped; only run_review_loop_cli had
  a test patching its owner module too.

## Acceptance

- `uv run pytest apps/sandbox-executor/tests/test_preflight.py apps/sandbox-executor/tests/test_flow_default_branch_worktree.py`
  passes, and the `Workspace survival` canary is green.

## Resolution

Delivered via [PR #598](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/598), merged into `main`
(`d2c8d6a`, 2026-12-05T12:34:56Z):

- **Fix**: `_run_direct` in `test_flow_default_branch_worktree.py` also patches the looked-up lazy export
  `sandbox_executor.flow.run_review_loop_cli`, so earlier tests that pin the package attribute no longer let the real
  review loop run.
- **Readiness record**: READY, head `c5945639`, consensus APPROVED on `380ff7d2`, Stage 5 calibrate=success
  (`plans/I-1796472560-hac-review-cli-patch-pollution/P-1796472581-CLA-CO5.5_calibration.md`), all 18 PR checks green
  incl. `Workspace survival (ubuntu-latest)`. Calibration landed before the merge (not a bean 0739 case).
- **Acceptance**: `main_ci_check.py --pr 598 --known-bean 0737` reports MAIN GREEN on `d2c8d6a5` (all 9 push workflows
  success, both Test - Stress runs included); the two-file pytest run on a detached `d2c8d6a` worktree gives 306 passed.
  HAC launch hold from this red is lifted.
- **Holon Flow Traversal**: all 5 stages completed (consensus 3/3 at iteration 1, calibrated EV 59.62 -> 65.87).
- **Post-merge**: HAC main fast-forwarded, install-holon done, `post_merge_prune.py --pr 598` PRUNED CLEAN (exit 0).

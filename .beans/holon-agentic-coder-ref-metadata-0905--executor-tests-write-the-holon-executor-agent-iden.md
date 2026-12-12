---
# holon-agentic-coder-ref-metadata-0905
title:
  "Executor tests write the Holon Executor Agent identity into the worker-wide test git config, failing later
  engine-commit identity tests"
status: completed
type: bug
priority: normal
tags:
  - tests
  - flaky
  - holon-agentic-coder
created_at: 2026-12-10T05:31:39Z
updated_at: 2026-12-10T13:28:43Z
---

## Notes

2026-12-10T05:31:39Z: HAC PR #756 (bean 0713) merged-head CI run 48477772640, job "unit (macos-latest, shard 1 of 2)": 1
failed, 7106 passed. Failing test:
apps/sandbox-executor/tests/flow/test_review_resume_salvage.py::test_review_flow_start_salvages_in_scope_edits_and_merges_the_moved_target,
line 167: the salvage commit's author/committer was "Holon Executor Agent <executor-agent@holon-agentic-coder.com>"
instead of "Holon Test <test@holon.invalid>". The slice touched none of the identity code; the same test passes on main
and on the slice's earlier heads; worksteal ordering decides whether it fails.

Cause: entrypoint/executor/repair._configure_executor_identity runs `git config --global user.name/user.email` with the
executor identity when seams.workspace_mounted() is true. Under the tests, --global is the per-xdist-worker file that
the session-scoped conftest fixture hermetic_git_config points GIT_CONFIG_GLOBAL at, so the identity persists for every
later test on that worker. Engine commits (run_git without -c identity, e.g. review_resume_salvage._commit_in_scope)
then pick it up, while the test's own `_git` helper passes -c user.name=Holon Test, so the assertion sees a mismatch.

Reproduction (export of HAC origin/main, uv sync --all-groups --all-packages, from the repo root):

- `uv run pytest -n0 -p no:randomly -q apps/sandbox-executor/tests/flow/test_review_resume_salvage.py::test_review_flow_start_salvages_in_scope_edits_and_merges_the_moved_target`
  -> 1 passed.
- Prefix with apps/sandbox-executor/tests/test_executor_characterisation.py -> 1 failed, 4 passed.
- Prefix with apps/sandbox-executor/tests/test_executor_run_salvage.py -> 1 failed, 10 passed.
- test_entrypoint_git_identity.py and test_conflict_resolver_entrypoint.py do not leak.

Cost: on #756 it failed the Stage 5 merged-head CI gate, which routed it as a "defect", restarted Stage 4 and (with
bean 0904) halted the flow.

HAC home: tests/conftest.py (hermetic_git_config) or the two executor test modules; possibly repair.py.

- 2026-12-10T06:00:15Z: Intent drafted: todo/intent-0905-hac-test-git-identity-isolated.json (slug
  hac-test-git-identity-isolated). Tests-only fix: new tests/git_global_isolation.py gives each mounted-workspace
  executor test its own GIT_CONFIG_GLOBAL copy (wired via executor_fixtures._workspace_is_mounted,
  test_executor_characterisation._Run.main, flow/test_worktree_all_stages.py); new
  tests/test_executor_identity_isolation.py asserts the worker file is byte-identical and runs the repro order in a
  child pytest. A per-test sweep found 8 leaking modules (identity + safe.directory), none after the fix (5,487 tests).
  conftest.py untouched (held). Item 3 (CI routing flaky classification) excluded as out of scope. Prototype on HAC main
  e24677ddd: full uv run task test 14894 passed, 10 skipped, 0 failed; task lint green; patch
  todo/prototype-hac-test-git-identity-isolated.patch. launch_readiness --bean 0905 exit 0 no overlap; flow diffs/scopes
  checked by hand; intent-check Missing none. Not launched.
- 2026-12-10T07:34:59Z: #766 merged (hac-test-git-identity-isolated).
- 2026-12-10T07:38:56Z: 2026-12-10: PR #766 (merged 07:34Z) delivers items 1 and 2: mounted-workspace executor tests use
  a per-test GIT_CONFIG_GLOBAL copy (tests/git_global_isolation.py), and tests/test_executor_identity_isolation.py
  asserts the worker file stays byte-identical and runs the reproduction order in a child pytest (ticked). Item 3 is not
  delivered: no Stage 4/5 CI routing change, so a failure outside the touch set that passes on main is still classed as
  a defect. Stays in-progress; remaining: item 3.
- 2026-12-10T08:31:17Z: Intent drafted for item 3: todo/intent-0905-hac-ci-off-slice-flake-rerun.json (slug
  hac-ci-off-slice-flake-rerun; 7 files, about 200 lines, 1 concern, 1 source dir flow/review). Why it said "defect":
  ci_failure_routing._run_class reads any failed non-setup, non-timing-gate step as DEFECT. Fix: new private class
  _NOISE_OFF_SLICE ('off-slice flake', rerun limit 1); new flow/review/off_slice_flake.py reuses main_baseline_guard's
  readers: a single failing guarded job whose log names exactly one failing test file outside the slice's changed paths,
  on a check that passed on the target head, is rerun once (Stage 5 merged_head_routing and Stage 4 ci_noise_rerun);
  still red -> today's routing; any unreadable input stays defect. Two existing 'defect on a green target' tests now use
  a slice-owned failing file. Names kept private so flow/lazy_exports.json (held by exports-b) is unchanged;
  docs/review_consensus.md and docs/git_flow.md (held) not edited. Not joined with 0913 (different concern). Prototype
  on HAC main c9cad497a: full NPM_CONFIG_OFFLINE=true uv run task test 14938 passed, 10 skipped, 0 failed; task lint
  green; patch todo/prototype-hac-ci-off-slice-flake-rerun.patch; coverage
  todo/intent-coverage-0905-hac-ci-off-slice-flake-rerun.json (items 1-2 excluded: delivered by PR #766);
  launch_readiness --bean 0905 exit 0, No overlap; flow worktree diffs and open PRs #767-#770 checked by hand. Predicted
  EV 40, P(clean) 0.75, 1.3 slot-h; F1 30.5, F2 22.9, F3 3.9, F4 13.3 (Q 0.01 h, lambda 94.7, mu 1, band entropy 11.26,
  M 0.95 h). Not launched.
- 2026-12-10T08:45:00Z: PR #766 merged 2026-12-10T07:10:35Z (merge commit 2b740fcf, on main via c9cad497). Main CI green
  on 2b740fcf (push-to-main checks). Post-merge run: items 1 and 2 confirmed on origin/main
  (tests/git_global_isolation.py, tests/test_executor_identity_isolation.py). Item 3 still NOT delivered on main: no
  off-slice flake classification (_NOISE_OFF_SLICE / off_slice_flake absent). Bean stays in-progress; remaining: item 3
  (intent todo/intent-0905-hac-ci-off-slice-flake-rerun.json, not launched).
- 2026-12-10T12:32:25Z: PR #778 (hac-ci-off-slice-flake-rerun) ready: head e9aa70d2ad0b3e50bc57a03a0114f972818ce38f;
  review consensus APPROVED (3 reviewers, critical 0, important 0, nit 0); calibrated
  (plans/I-1796892728-hac-ci-off-slice-flake-rerun/P-1796892784-CLA-CO5.5_calibration.md, in PR diff); model
  claude-agent/claude-opus-5-5; MERGEABLE/CLEAN, not draft; all checks pass. Halt during the run: calibrate waited on
  runner-queued macOS checks (cancelled once, re-run once), resumed once from checkpoint.

## Acceptance

- [x] Tests that run the executor with a mounted workspace point GIT_CONFIG_GLOBAL at a per-test file (or restore the
      worker file), so no test can change the worker-wide git identity; a guard (autouse check or test) fails if the
      worker's global git config changes during a test.
- [x] The reproduction above passes in both orders.
- [x] Stage 5/Stage 4 CI routing classifies a single failure in a test outside the slice's touch set that passes on main
      as flaky/rerun rather than a defect (or the existing classification is checked for why it said "defect").

## Resolution

## Resolution

Delivered via [PR #766](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/766) (items 1 and 2, merged
`2b740fcf`) and [PR #778](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/778) (item 3) merged into
`main` (`0ff61c9c`):

- **Key Architectural Deliverables**: private `_NOISE_OFF_SLICE` class (rerun limit 1) in
  `flow/review/ci_failure_routing.py`; new `flow/review/off_slice_flake.py` reclassifies a lone failing test file
  outside the slice's touch set, on a check green on the target head, from defect to off-slice flake; wired into Stage 5
  (`merged_head_routing.py`) and Stage 4 (`ci_noise_rerun.py`); any unreadable input stays a defect.
- **Verification & Tests**: `test_off_slice_flake.py`, plus `test_ci_noise_rerun.py` and `test_merged_head_routing.py`
  updates; PR #778 full test suite green on the slice head.
- **Holon Flow Traversal**: Intent -> Plan -> Execute -> Review Loop (APPROVED, 3 reviewers, 0 findings) -> Calibration
  completed; the flow resumed once from checkpoint after a runner-queued macOS check.

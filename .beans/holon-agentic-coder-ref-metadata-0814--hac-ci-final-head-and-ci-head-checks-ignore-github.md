---
# holon-agentic-coder-ref-metadata-0814
title: "HAC ci_final_head and ci_head_checks ignore GitHub Actions startup_failure runs with zero check-runs"
status: completed
type: bug
priority: high
tags:
  - hac
  - ci
  - stage-5
created_at: 2026-12-07T20:57:37Z
updated_at: 2026-12-08T11:33:34Z
---

## Notes

Found by the 2026-12-07T20:51:56Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T20-51-56Z.md`).

### Evidence

- Between `2026-12-07T19:12:50Z` and `2026-12-07T19:22:17Z`, **11 GitHub Actions workflow runs** across `#677` final
  calibration head `ac548f90` (`Docker Build` `47900084807`, `Test - Integration` `47900087170`,
  `Test - No Harness References` `47900092228`, `Test - Unit` `47900097459`, `Test - Hygiene` `47900106338`) and `#678`
  final calibration head `5dabcda5` (`CodeQL` `47899584982`, `Run Make` `47899748221`, `Test - Integration`
  `47899780962`, `Test - Stress` `47900188584`, `Docker Build` `47900188716`, `Test - Commit Trailers` `47900240491`)
  ended immediately with `conclusion: startup_failure` and **`0` jobs**, creating **`0` check-runs** on
  `/commits/{sha}/check-runs`.
- `apps/sandbox-executor/src/sandbox_executor/flow/github/ci_final_head.py:_commit_probe` queries only
  `/commits/{sha}/check-runs`, and `ci_head_checks.py:probe_head_checks` skips `/actions/runs?head_sha={sha}` whenever
  `checks` is empty (`if any(check.get("run_id") is not None for check in checks)`).
- Consequently, Stage 5 on both `#677` and `#678` polled the full `180 s` (`181.0 s` each) waiting for check-runs that
  never exist, logged `No CI checks registered within 180s` and
  `final head CI: unknown (no checks registered for the pushed head)`, and never surfaced or retried the
  `startup_failure` runs (even though `ci_failure_routing.py` already classifies `startup_failure` as `NOISE_INFRA` and
  `test_merged_head_ci_gate.py` maps `startup_failure -> failed`).

### Proposed Change

1. In `ci_final_head.py` (`_commit_probe` / `check_final_head_ci`) and `ci_head_checks.py` (`probe_head_checks`), when
   `/commits/{sha}/check-runs` returns `0` check-runs (or before burning the full `180 s` registration timeout), query
   `/actions/runs?head_sha={sha}` to detect `conclusion == "startup_failure"` (and queued/in-progress zero-job workflow
   runs).
2. Surface `startup_failure` workflow runs explicitly as infra/CI failures rather than `unknown (no checks registered)`
   after `180 s`, and allow a bounded Stage 5 rerun/re-dispatch or explicit failure report on `startup_failure`.

### Expected Gain & Cost

- Eliminates `180 s` blind registration waits per `startup_failure` push and stops silent `unknown` final-head CI
  verdicts when GitHub Actions rejects workflow startup with 0 check-runs.
- Cost: bounded addition to `ci_final_head.py` / `ci_head_checks.py` plus hermetic unit tests.
- 2026-12-07T21:10:30Z: Launched holon flow hac-ci-startup-failure-detect (gemini-4-neon, agent 95ddbe76) against main
  38b54c436.
- 2026-12-07T23:03:59Z: Halted in Stage 4 review (iter 1, draft PR #681 open and marked On Hold): 2/3 APPROVED + 1
  Testing nit fixed in test_calibrate_final_head_ci.py (uncommitted in flow-hac-ci-startup-failure-detect), uv run task
  lint passed, 13942 pytest passed, and pre-push uv run task test failed solely on pre-existing
  test_formatting.py::test_pr_586_paragraph_reaches_a_fixed_point_under_the_resolved_prettier due to container npx
  prettier@latest hitting UNABLE_TO_VERIFY_LEAF_SIGNATURE against registry.npmjs.org behind Fortinet TLS inspection.
  Parked with PR #681 draft and checkpoint preserved until registry.npmjs.org TLS access returns or 0817 pins Prettier
  offline.
- 2026-12-08T10:10:29Z: Resume: container npx --yes prettier@latest --version returns 3.10.2 in
  holon/agent-antigravity:latest (image label f238db02 = host engine = origin/main); uncommitted Testing-nit diff (46
  lines, test_calibrate_final_head_ci.py) kept in the flow worktree; resuming from checkpoint at Stage 4 on
  antigravity-agent/gemini-4-neon.
- 2026-12-08T10:12:10Z: First resume (10:10:30Z) stopped in 27 s at flow_start: target sync refused the dirty worktree
  (uncommitted tracked changes). Per the standing git-safety preamble, committed the resolver's own 46-line Testing-nit
  diff locally on the flow branch as 66c42c3a (explicit path, hooks on, not pushed by hand; patch backup kept outside
  the tree) and resumed again from the checkpoint.
- 2026-12-08T10:47:01Z: Halted again in Stage 4 at iteration 4 (no-convergence), PR #681 still draft, head ca02dcf8,
  branch 13 ahead / 0 behind origin/main f238db02, worktree clean, checkpoint kept. Resolver pre-push now passes (13969
  passed, prettier TLS fixed) and iterations 2-4 were each 3/3 APPROVED (0/0/0) with green head CI, but consensus stayed
  blocked on R1-F1 and FIND-CI-001 'without a resolver outcome': the fix was already in salvage commit 66c42c3a, so each
  resolver pass answered 'applied' with nothing to push and the engine counts 'applied' only with a resolver push.
  Engine bug logged as 0825. Not resumed again: another resume repeats the same block. Needs a coordinator decision
  (re-cut superseding #681, or wait for 0825).
- 2026-12-08T10:50:42Z: Re-cut as hac-ci-startup-failure-detect-v2 from HAC origin/main f238db02, superseding draft PR
  #681 (--supersedes 681; #681, its branch and worktree left for the engine). Intent
  todo/intent-0814-hac-ci-startup-failure-detect-v2.json: same goal and 4 files plus new test module
  test_final_head_startup_failure.py (new) for 900-line headroom (test_calibrate_final_head_ci.py 573 on main, 787 on
  #681), plus a 4th acceptance item for the review's registration-poll startup_failure test. intent-check: Missing none,
  Warnings none; 18 advisory companions not added (3 private-symbol importers fixed_run_failures.py,
  main_baseline_guard.py, review_restart.py and 15 test-import companions: #681 passed CI and three 3/3 reviews without
  touching them). launch_readiness --skip-pr 681 --exclude-slug hac-ci-startup-failure-detect: no overlap for 5 files,
  exit 0. Launching on antigravity-agent/gemini-4-neon.
- 2026-12-08T11:30:07Z: Flow hac-ci-startup-failure-detect-v2 completed all 5 stages: PR #687 (head 79be58a6), Stage 4
  consensus 3/3 APPROVED (0/0/0) at iteration 1, Stage 5 calibration
  plans/I-1796727063-hac-ci-startup-failure-detect-v2/P-1796727095-ANA-G4N_calibration.md in the PR diff (EV predicted
  72.57, actual 74.81), 18/18 checks green, MERGEABLE/CLEAN. Diff touches the 4 scoped files only (new test module not
  needed: test_calibrate_final_head_ci.py 769 lines, ci_final_head.py 289, ci_head_checks.py 232);
  test_branch_status_detects_startup_failure_during_registration_poll present; no docstrings or non-why comments added.
  Engine marked draft PR #681 superseded by #687 (comment posted; #681, its branch and worktree untouched by hand).
  Awaiting maintainer merge of #687.

## Acceptance

- `ci_final_head.py` and `ci_head_checks.py` query `/actions/runs?head_sha={sha}` when `/commits/{sha}/check-runs` is
  empty so GitHub Actions `startup_failure` (zero-job) runs are detected instead of misclassified as
  `unknown (no checks registered)`.
- Stage 5 stops polling early on detected `startup_failure` runs (or triggers bounded infra retry/re-dispatch) instead
  of waiting the full `180 s` registration timeout.
- Hermetic unit tests cover zero-check-run `startup_failure` detection in `ci_final_head` and `ci_head_checks`, and
  `uv run pytest` plus `uv run task lint` pass cleanly.

## Resolution

Delivered via [PR #687](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/687) and merged into `main`
(`438fa532`) on 2026-12-08T11:30:49Z (flow `hac-ci-startup-failure-detect-v2`, superseding draft PR #681):

- **Key Architectural Deliverables**: `flow/github/ci_head_checks.py` (`probe_head_checks`) and
  `flow/github/ci_final_head.py` (`_commit_probe` / `_branch_status`) query `/actions/runs?head_sha={sha}` when
  `/commits/{sha}/check-runs` is empty, exclude `schedule` runs, and turn a `startup_failure` workflow run into a failed
  check, so Stage 5 leaves the `180 s` registration poll early and reports `failed` with the workflow names instead of
  `unknown (no checks registered)`. Behaviour with non-empty check-runs and with an injected `seams.probe` is unchanged;
  lookup errors fall back to `[]`.
- **Verification & Tests**: hermetic tests added in `tests/flow/github/test_ci_head_checks.py` and
  `tests/test_calibrate_final_head_ci.py` (zero-check-run `startup_failure` detection, schedule exclusion, lookup
  failure safety, early exit during the registration poll). `pr_readiness.py --record`: READY, head `79be58a6`, review
  `APPROVED` on `38bf3fd7`, calibrate=success
  (`plans/I-1796727063-hac-ci-startup-failure-detect-v2/P-1796727095-ANA-G4N_calibration.md`), 18/18 merge-time checks
  `SUCCESS`, no outstanding gates.
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed; Stage 4
  consensus 3/3 APPROVED at iteration 1.
- **Superseded attempt**: draft PR #681 (flow `hac-ci-startup-failure-detect`) closed with a comment naming #687; its
  `I-1796677853-hac-ci-startup-failure-detect/` branches (local and origin) and worktree were pruned by
  `post_merge_prune.py` after bundling to
  `todo/stale-worktree-backups/hac-ci-startup-failure-detect-1796677853-20261208T113243Z.bundle`.

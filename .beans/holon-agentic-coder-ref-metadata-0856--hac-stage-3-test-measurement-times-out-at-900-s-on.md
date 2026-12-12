---
# holon-agentic-coder-ref-metadata-0856
title: "HAC Stage 3 test measurement times out at 900 s on every flow based on bc9eec7d or later"
status: in-progress
type: task
priority: high
created_at: 2026-12-09T03:45:41Z
updated_at: 2026-12-09T12:41:08Z
---

## Notes

Found by the 2026-12-09T03:41:32Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-09T03-41-32Z.md`).

### Evidence

- Every HAC flow whose base is `bc9eec7d` (the `#690`-`#693` sweep, merged `2026-12-08T22:08Z`) or later logs
  `Test measurement: not measured (the test task timed out after 900 seconds); exit code 124` in Stage 3: `7/7`
  (`hac-complexity-final-s5b`, `hac-image-bakes-target-prettier`, `hac-replan-keeps-scope-files`,
  `hac-s4-resume-salvage-edits`, `hac-ci-wait-queue-run-seconds`, `hac-base-ci-capacity-rerun`,
  `hac-posting-transient-retry`). The four HAC flows on the previous base measured `14,111-14,166` tests at rate
  `1.000`.
- Stage 3 execute on HAC went from median `1,161.7 s` (previous window) to `2,611.1`, `1,476.9`, `2,430.1`, `3,827.8 s`
  in this window; `900 s` of each turn is the test task that times out and measures nothing.
- The review loop's local run on the same heads records two failures "pre-existing on the base":
  `apps/sandbox-executor/tests/test_review_environment_child_suite_contract.py::test_canary_tests_fail_when_the_review_identity_leaks_into_that_environment`
  and `::test_canary_tests_pass_under_the_environment_the_review_loop_hands_its_pre_push_suite`
  (`flow-hac-replan-keeps-scope-files.log`, `03:12:06Z`). GitHub CI on `main` stays green, so the failure is specific to
  the role container. Lead only, not a confirmed cause.

### Proposed change

1. Reproduce the Stage 3 test task in a role container on `origin/main` and find what pushes it past `900 s` (a hang,
   the canary pair above, or suite growth from the sweep).
2. Fix the cause; if the suite has simply grown, size the timeout from the measured run time and record it.
3. Add a check that fails when Stage 3 records `not measured` on two consecutive HAC flows.

### Expected gain and cost

- Gain: Stage 3 test evidence back on every HAC flow, and up to `15 min` per flow.
- Cost: one diagnosis in a throwaway worktree and a small engine or test fix through the flow.
- 2026-12-09T04:56:46Z: Diagnosis (CONFIRMED, reproduced): cause is HAC PR #690 (0f83e58a1), not suite growth or the
  canary pair. apps/sandbox-executor/src/sandbox_executor/execution_notes_format.py:48-51 now calls
  calibration_format.resolve_prettier_command instead of the old bare 'npx --yes prettier'. Executor tests build tmp
  repos with no Prettier pin, so resolution falls through calibration_format.py:174/198 (unpinned: no cached or PATH
  prettier accepted) to CI_MATCHING_PRETTIER ('npx --yes prettier@latest', calibration_format.py:19,102). Inside the
  role container that is a registry fetch that fails after ~70 s (npm error UNABLE_TO_VERIFY_LEAF_SIGNATURE; bare 'npx
  --yes prettier' uses /usr/local/bin/prettier 3.10.2 in 1 s). Repro: detached worktree of origin/main bd506a63 in
  holon/agent-claude (8a937b51), --memory=3584m --cpus=2, PYTEST_XDIST_AUTO_NUM_WORKERS=4, 'uv run pytest -n auto --dist
  worksteal -m "not integration_test and not stress" --durations=40': 14391 passed, 8 skipped in 1102.77 s (> 900 s
  budget, test_measurement.py:17 DEFAULT_TEST_TIMEOUT_SECONDS). About 40 tests (test_executor_run.py,
  test_executor_run_salvage.py up to 140.8 s, test_executor_token_telemetry.py,
  test_execution_commit_excludes_scratch.py, test_calibration_self_check.py, test_executor_error_context.py) each take
  ~70.3 s; /proc env of the hung 'npm exec prettier@latest --write executions/E-*.md' children shows PYTEST_CURRENT_TEST
  in those tests and HOME=<tmp>/claude-home (empty npm cache). The canary pair
  (test_review_environment_child_suite_contract.py, CHILD_TIMEOUT_SECONDS=120 at line 31) is the same cause: its child
  runs executor canaries that each spend ~70 s in npx, passing at 72 s here and timing out past 120 s in the review
  container. Image vs main drift (8a937b51 vs bd506a63) does not matter: tests run from workspace source, image only
  supplies the global prettier, which unpinned repos ignore. CI stayed green because GitHub runners reach the npm
  registry, so prettier@latest downloads in seconds (unit ubuntu 4m57s on e400dc51 -> 5m57s on bc9eec7d). Fix (one flow
  intent): edit apps/sandbox-executor/tests/conftest.py to add an autouse fixture setting npm_config_offline=true
  (verified: npx prettier@latest then fails in 0 s with ENOTCACHED, same outcome as today's 70 s TLS failure), plus one
  new test file apps/sandbox-executor/tests/test_hermetic_npm_offline.py asserting the env is set and an executor run
  formats notes in under a few seconds with no registry access; no source change. Bean step 3 (alert on two consecutive
  not-measured Stage 3 runs) stays a separate follow-up.
- 2026-12-09T05:37:21Z: Intent drafted: todo/intent-0856-hac-tests-npm-offline.json (slice 1, tests only: conftest.py
  autouse NPM_CONFIG_OFFLINE=true + tests/test_hermetic_npm_offline.py). Upper case because ruff SIM112 rejects a
  lower-case os.environ name; npm reads it case-insensitively (verified: ETARGET at once). Prototype on bd506a63: the 24
  affected test modules 1272 s with 2 canary failures -> 18 s with none; full unit suite 14396 passed in 176 s on the
  host. Step 3 alert stays a later slice (excluded in todo/intent-coverage-0856.json).
- 2026-12-09T12:26:48Z: PR #707 https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/707, head
  87e7e8c8a8a48d0eef89e1062f9d51fdab755907 (calibrated from execution head d3efdb2a59ee); review consensus APPROVED at
  iteration 2 (iteration 1 nit resolved); calibration
  plans/I-1796795864-hac-tests-npm-offline/P-1796795924-CLA-CO5.5_calibration.md on calibrated branch; final-head CI
  green; merged by maintainer thomashan 2026-12-09T12:25:39Z; model claude-agent/claude-opus-5-5
- 2026-12-09T12:41:08Z: Slice 1 (autouse NPM_CONFIG_OFFLINE fixture) delivered by merged PR #707 (merge fa9c9a52). Later
  slice (fail on two consecutive `not measured` Stage 3 records) and the measured-rate acceptance item remain open;
  stays in-progress.

## Acceptance

- [ ] A HAC flow on current `main` logs a measured Stage 3 test rate, not `timed out after 900 seconds`.
- [ ] The cause is named on this bean with the reproducing command.
- [ ] The two canary tests pass in the role container, or are shown to be unrelated.
- [ ] Slice 1 (tests only): every unit test runs with `NPM_CONFIG_OFFLINE=true` set by an autouse fixture, and a new
      test shows that formatting notes in an unpinned repository never waits on the registry.
- [ ] Later slice: a check fails when Stage 3 records `not measured` on two consecutive HAC flows.

## Resolution

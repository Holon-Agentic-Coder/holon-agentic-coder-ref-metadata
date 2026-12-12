---
# holon-agentic-coder-ref-metadata-0913
title: "HAC test can run a real docker image inspect: preflight_image_commit binds subprocess.run as a default argument"
status: completed
type: task
priority: normal
created_at: 2026-12-10T07:38:09Z
updated_at: 2026-12-10T12:15:16Z
---

## Notes

- 2026-12-10T07:38:14Z: Found 2026-12-10 by the 0746 local_llm/preflight split prototype (drafter round 16): during a
  targeted HAC test run (-n 4) one xdist worker hung about 21 minutes on a real 'docker image inspect holon/agent-pi'.
  Likely cause: apps/sandbox-executor/src/sandbox_executor/preflight_image_commit.py check_image_source_commit binds
  run=subprocess.run as a default argument at import, so tests that patch subprocess.run do not stop the real docker
  call. Proposed fix: resolve subprocess.run at call time (run: Runner | None = None) and add a test that a patched
  subprocess.run is used. Not reproduced on its own yet; reproduce first by running the preflight tests with docker slow
  or absent.
- 2026-12-10T08:15:50Z: Intent drafted: todo/intent-0913-hac-unit-tests-no-real-docker.json (slug
  hac-unit-tests-no-real-docker; 6 files, about 90 lines, 1 concern: unit tests cut off from the real docker CLI).
  Reproduction (main c9cad497a): a recording docker stub first on PATH over the 97 preflight/local_llm/docker test files
  (4,671 tests, -n 4, no -m filter) logged no call from preflight_image_commit, so its default run=subprocess.run is not
  the hang; the unbounded 'docker image inspect holon/agent-pi' is tests/test_agent_runner.py::_docker_image_available
  (no timeout) in the integration_test real-image tests, which a targeted pytest without -m includes. Also found:
  tests/cli/test_flow_cli.py review-loop CLI tests (3, unit) call real 'docker image inspect holon-coherence' through
  cli.detect_holon_coherence. Fix: probe moved to tests/docker_image_probe.py with a 15 s timeout, the 3 CLI tests patch
  detect_holon_coherence, check_image_source_commit resolves subprocess.run at call time (+ test), new guard
  test_unit_tests_reach_no_docker.py (child pytest with a recording stub; fails on main, passes after). Full
  NPM_CONFIG_OFFLINE=true uv run task test 14932 passed, 10 skipped, 0 failed; task lint green; patch
  todo/prototype-hac-unit-tests-no-real-docker.patch; launch_readiness --bean 0913 exit 0, No overlap; coverage
  todo/intent-coverage-0913-hac-unit-tests-no-real-docker.json. 0905 item 3 (CI routing) is a different concern, not
  joined. Predicted EV 25, P(clean) 0.85, 0.9 slot-h; F1 27.5, F2 23.4, F3 -0.5, F4 11.4 (Q 0.01 h, lambda 94.7, mu 1,
  band entropy 11.26, M 0.95 h). Not launched.
- 2026-12-10T11:02:53Z: PR #776 head be56b7a0a2fbca63ec12fda14a4f5ab7d4818ff7; review consensus APPROVED (3 of 3
  reviewers, critical 0 important 0 nit 0); calibrated (calibrated branch,
  plans/I-1796891722-hac-unit-tests-no-real-docker/P-1796891782-CLA-CO5.5_calibration.md in PR diff); MERGEABLE/CLEAN,
  not draft; model claude-agent claude-opus-5-5

## Acceptance

- [x] The hang is reproduced, or shown not to come from this module, with the command recorded here.
- [x] preflight_image_commit.check_image_source_commit resolves subprocess.run at call time, and a test shows a patched
      subprocess.run is used, so no unit test can reach a real docker call through it.

## Resolution

Delivered via [PR #776](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/776) and merged into `main`
(`a80064b5c`):

- **Key Architectural Deliverables**: `check_image_source_commit` resolves `subprocess.run` at call time; the three
  `test_flow_cli.py` review-loop tests patch `detect_holon_coherence`; the docker image probe moved to
  `tests/docker_image_probe.py` with a 15 s timeout; guard test `test_unit_tests_reach_no_docker.py`.
- **Verification & Tests**: reproduction recorded in the Notes (recording docker stub, 4,671 tests, -n 4: no call from
  `preflight_image_commit`; the hang came from `_docker_image_available`). Guard test fails on the old code and passes
  after; full suite green on the PR head.
- **Holon Flow Traversal**: Stage 1-5 completed (intent, plan, execute, review loop approved 3/3, calibrated).

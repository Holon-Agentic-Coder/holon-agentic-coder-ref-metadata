---
# holon-agentic-coder-ref-metadata-0873
title: "HAC test_flow_watchdog spawn_detached test fails under xdist with ChildProcessError (No child processes)"
status: completed
type: task
priority: normal
created_at: 2026-12-09T14:54:43Z
updated_at: 2026-12-09T20:56:18Z
---

## Notes

- 2026-12-09T14:54:49Z: Seen 2026-12-09 in a full HAC suite run (uv run task test, NPM_CONFIG_OFFLINE=true, xdist) on a
  prototype of origin/main e66753a8 whose change did not touch the watchdog:
  apps/sandbox-executor/tests/test_flow_watchdog.py::test_spawn_detached_runs_child_in_worktree_and_appends_log failed
  at os.waitpid(pid, 0) with 'ChildProcessError: [Errno 10] No child processes' (worker gw14). The next full run of the
  same tree passed, and the file passes alone on clean main (23 passed). Likely cause, not confirmed: spawn_detached
  double-forks or another test in the same xdist worker reaps children (waitpid(-1) or SIGCHLD set to SIG_IGN), so the
  test's waitpid finds no child. Acceptance: the test waits for its own child deterministically (or the reaping test
  restores the handler), and a repeated run of the file under xdist with the watchdog and reaper tests in one worker
  passes.
- 2026-12-09T16:08:29Z: Cause named and reproduced: spawn_detached returns only process.pid, so its Popen is dropped at
  return; Popen.**del** polls with waitpid(WNOHANG) and reaps a child that has already exited (the test child is a fast
  python -c), which happens when a loaded host deschedules the test between Popen and return; the test's os.waitpid then
  raises ChildProcessError. A standalone script with a 1 s sleep before dropping the Popen reproduces it every time.
  Test-only intent drafted on HAC origin/main e66753a8: todo/intent-0873-hac-watchdog-test-keeps-child.json (touch set
  tests/test_flow_watchdog.py only: the test waits through the kept Popen; a new test pins the reap). FULL suite (uv run
  task test, NPM_CONFIG_OFFLINE=true) 14683 passed, 10 skipped, 0 failed; lint green; intent-check Missing none
  (advisory only); launch_readiness exit 0; coverage todo/intent-coverage-0873.json. Patch
  todo/prototype-hac-watchdog-test-keeps-child.patch. Not launched.
- 2026-12-09T18:28:28Z: PR #726 https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/726 head
  1cac68b4cd9aca4172c7a4b2105888b4c031c8da; approved by 3 claude-opus-5-5 reviewers (0/0/0); calibrated (calibration
  covers execution head 1ff40fa654a7); model claude-opus-5-5; final head CI 18/18 success; MERGEABLE/CLEAN; first run
  halted at Stage 4 on macOS CI wait budget, resumed once from checkpoint

## Acceptance

- [x] test_spawn_detached_runs_child_in_worktree_and_appends_log passes in a full-suite run with other suites sharing
      the host.
- [x] The cause of the "No child processes" error is named.

## Resolution

Delivered via [PR #726](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/726): the watchdog test keeps
its child process, which names the cause of the 'No child processes' error.

Merged into `main`: PR #726 (`7c40050`).

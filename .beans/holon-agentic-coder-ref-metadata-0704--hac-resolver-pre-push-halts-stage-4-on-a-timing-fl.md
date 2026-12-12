---
# holon-agentic-coder-ref-metadata-0704
title: "HAC: resolver pre-push halts Stage 4 on a timing flake it classifies flaky (test_ledger_lock backoff deadline)"
status: completed
type: task
priority: normal
created_at: 2026-12-04T04:54:02Z
updated_at: 2026-12-07T03:37:04Z
---

## Notes

### Evidence (2026-12-05 fifth-merge audit)

- #568 `hac-split-review-loop-entry`: Stage 4 halted at 04:53:17Z after 94.1 min ("Resolver pre-push test failed (exit
  code 1); failed: apps/sandbox-executor/tests/test_ledg..."); a hand resume took 2 more iterations and 56.2 min to
  approval. Same flake family as this bean.
- 2026-12-07T02:37:40Z: Launched flow hac-resolver-flaky-prepush (antigravity-agent/gemini-4-neon, --no-wait-on-overlap)
  off HAC main 473d98b1 to replace the tight <0.5s wall-clock assertion in
  test_ledger_lock_clamps_backoff_sleep_to_timeout_deadline with deterministic clamped sleep duration assertions (AC1
  bounded flaky rerun already landed in PR #603).

## Resolution

Delivered across two 5-stage Holon flows:

- **AC1 ([PR #603](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/603), merged into `main` as
  `6f86122505a31df66de5119032f0af49207398c2`):** Stage 4 resolver pre-push gate reruns flaky-classified failures
  serially (bounded) and pushes when they pass instead of halting Stage 4 (`resolver_test_failure.py`,
  `tests/test_resolver_flaky_rerun.py`). Verified via `pr_readiness.py 603 --record` (`READY`, head
  `411b2aa438f993b83c2c203b9ef86f05c9b55ba4`, consensus `APPROVED` on `4f61947c`, `18/18` CI `SUCCESS`, Stage 5
  calibration `calibrate=success` at
  `plans/I-1796360669-hac-resolver-flaky-rerun/P-1796468552-CLA-CO5.5_calibration.md`,
  `gates: consensus=ok, calibration=ok, pipeline=ok`).
- **AC2 ([PR #637](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/637), merged into `main` as
  `d3206da29b0dcffa6e4c8554e89093de69a6ce9b`, flow `hac-resolver-flaky-prepush`, `antigravity-agent/gemini-4-neon`):**
  Replaced tight wall-clock elapsed assertions (`<0.5s` / `<1.0s`) in `apps/sandbox-executor/tests/test_ledger_lock.py`
  with `_install_fake_lock_clock(monkeypatch)` asserting deterministic clamped backoff sleep durations against
  `timeout_deadline` while keeping `tests/test_resolver_flaky_rerun.py` intact. Verified via
  `pr_readiness.py 637 --record` (`READY`, head `4138f37119cd4f3812fe0240f00e316f92fc486b`, consensus `APPROVED` on
  `15c69b85`, `18/18` CI `SUCCESS`, Stage 5 calibration `calibrate=success` at
  `plans/I-1796611110-hac-resolver-flaky-prepush/P-1796611138-ANA-G4N_calibration.md`,
  `gates: consensus=ok, calibration=ok, pipeline=ok`; `30 passed` serially and in `N=3` xdist repetitions,
  `uv run task test`: `13550 passed, 8 skipped, 0 failed`, `uv run task lint`: passed).
- **Holon Flow Traversal**: All 5 stages (`Intent -> Plan -> Execute -> Review Loop -> Calibration`) completed
  successfully for both PRs.

## Problem

PR #568 (flow hac-split-review-loop-entry), iteration 2: the resolver's pre-push `uv run task test` (in-container, 2
CPUs, xdist) failed only
`apps/sandbox-executor/tests/test_ledger_lock.py::test_ledger_lock_clamps_backoff_sleep_to_timeout_deadline` (elapsed
0.61 s against a 0.5 s wall-clock bound; 12068 passed). The engine classified it as flaky and recorded ledger rows, then
still halted Stage 4 ("Autonomous review halted: resolver failed") and left the resolver's nit fixes uncommitted in the
worktree. The test passes 5/5 standalone on the host. Same class as the xdist-crash halt bean, but for an assertion
flake.

## Acceptance Criteria

- A resolver pre-push failure the engine classifies as flaky reruns the failed tests (bounded) and pushes when they
  pass, instead of halting Stage 4.
- test_ledger_lock_clamps_backoff_sleep_to_timeout_deadline no longer asserts a tight wall-clock bound that fails under
  container load (assert the clamped sleep durations, not elapsed time).

---
# holon-agentic-coder-ref-metadata-0704
title: "HAC: resolver pre-push halts Stage 4 on a timing flake it classifies flaky (test_ledger_lock backoff deadline)"
status: todo
type: task
priority: normal
created_at: 2026-12-04T04:54:02Z
updated_at: 2026-12-05T10:01:46Z
---

## Notes

### Evidence (2026-12-05 fifth-merge audit)

- #568 `hac-split-review-loop-entry`: Stage 4 halted at 04:53:17Z after 94.1 min ("Resolver pre-push test failed (exit
  code 1); failed: apps/sandbox-executor/tests/test_ledg..."); a hand resume took 2 more iterations and 56.2 min to
  approval. Same flake family as this bean.

## Resolution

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

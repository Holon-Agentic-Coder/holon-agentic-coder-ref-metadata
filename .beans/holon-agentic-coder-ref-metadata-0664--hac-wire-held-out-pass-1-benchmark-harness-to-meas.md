---
# holon-agentic-coder-ref-metadata-0664
title: "HAC: wire held-out Pass@1 benchmark harness to measure net capability gain for Aspect 11"
status: completed
type: task
priority: high
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - self-improvement
  - evals
created_at: 2026-12-02T23:18:00Z
updated_at: 2026-12-03T01:40:36Z
---

## Problem

Static code quality metrics alone do not verify whether self-authored PRs in `holon-agentic-coder` improve held-out
task-solving capability rather than churning on internal refactors (Aspect 11).

## Evidence

- `ecosystem-audit` at `c176d4a3a` (`2026-12-02T23:12:44Z`) reports `held_out_pass_at_1: NOT_MEASURED`.
- `holon-knowledge/ledger/` calibration rows track EV error (`14.735` median across `391` rows, `23` with
  `bug_ev_drag > 0`), but do not record held-out Pass@1 across commits.

## Proposed Change

1. Implement a deterministic held-out benchmark runner that evaluates a fixed held-out task suite and emits a structured
   JSON report keyed by commit SHA (`pass_at_1`, `passed`, `total`, `commit_sha`, `created_at`).
2. Add hermetic unit tests covering task scoring, deterministic pass rate computation, and JSON serialization.

## Acceptance Criteria

- A deterministic held-out benchmark runner records Pass@1 results per commit SHA in a structured JSON report readable
  by `ecosystem-audit`.
- Hermetic unit tests cover runner scoring and report serialization under `uv run pytest`.

## Notes

## Resolution

- Merged
  [Holon-Agentic-Coder/holon-agentic-coder#484](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/484)
  (`9a66c1921bbeca53c124d93276b04f704c1b5a30`, `2026-12-03T01:36:29Z`; `pr_readiness.py 484 --record` = `READY`,
  consensus `APPROVED` on `cc4def53`, `18/18` checks `SUCCESS`, calibrated at
  `plans/I-1796258850-hac-pass-at-1-benchmark/P-1796258923-CLA-CO5.5_calibration.md`).
- Landed deterministic held-out Pass@1 benchmark runner
  (`apps/sandbox-executor/src/sandbox_executor/benchmark/pass_at_1.py`) and hermetic unit tests
  (`apps/sandbox-executor/tests/test_pass_at_1_benchmark.py`); pruned worktree `flow-hac-pass-at-1-benchmark`.

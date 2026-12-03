---
# holon-agentic-coder-ref-metadata-0664
title: "HAC: wire held-out Pass@1 benchmark harness to measure net capability gain for Aspect 11"
status: in-progress
type: task
priority: high
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - self-improvement
  - evals
created_at: 2026-12-02T23:18:00Z
updated_at: 2026-12-03T00:43:19Z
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

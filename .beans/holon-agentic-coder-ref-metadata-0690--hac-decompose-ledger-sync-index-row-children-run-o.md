---
# holon-agentic-coder-ref-metadata-0690
title:
  "HAC: decompose ledger_sync index_row, children _run_one_child, and ci_merge_push_gate _relation_check to CC <= 15"
status: completed
type: task
priority: normal
tags:
  - holon-agentic-coder
  - complexity
  - ecosystem-audit
  - refactor
created_at: 2026-12-03T21:56:34Z
updated_at: 2026-12-04T02:39:53Z
---

## Notes

### Evidence (2026-12-03 fifth-merge audit, `holon-agentic-coder@37380da37`)

With Bean `0677` completed (`#507`, `#514`), only 4 functions across all `451` non-test Python files (`65,431L`) still
have cyclomatic complexity `CC >= 20`:

1. `apps/sandbox-executor/src/sandbox_executor/entrypoint/planner.py:main` (`CC = 51`, tracked in `0531`).
2. `apps/sandbox-executor/src/sandbox_executor/knowledge/ledger_sync.py:index_row` (`CC = 23`, line `119`).
3. `apps/sandbox-executor/src/sandbox_executor/flow/stages/children.py:_run_one_child` (`CC = 20`, line `186`).
4. `scripts/ci_merge_push_gate.py:_relation_check` (`CC = 20`, line `198`).

### Proposed Change

Decompose `knowledge/ledger_sync.py:index_row`, `flow/stages/children.py:_run_one_child`, and
`scripts/ci_merge_push_gate.py:_relation_check` into small, cohesive single-purpose helpers so every function in those
three modules has `CC <= 15` and nesting `<= 4`, removing any complexity `# noqa` suppressions where no longer needed
and keeping module line counts within `holon-config/hygiene/module_budgets.json`.

### Expected Gain & Cost

- Drops all non-planner functions in `holon-agentic-coder` below `CC = 20`, advancing Aspect 3
  (`Complexity & Control Flow`) toward `9.5+ / 10`.
- Cost: 1–2 small disjoint decomposition slices via Holon flow.

## Acceptance Criteria

- [x] `knowledge/ledger_sync.py:index_row`, `flow/stages/children.py:_run_one_child`, and
      `scripts/ci_merge_push_gate.py:_relation_check` each have `CC <= 15` and nesting `<= 4`.
- [x] All modified modules stay within `holon-config/hygiene/module_budgets.json` without introducing new `# noqa`
      comments.
- [x] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Resolution

- **Slice 1 ([PR #547](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/547), merged into `main` as
  `808f05121af8f9b0d5b8f11ded31f6fa668d9187`, `hac-decompose-ledger-sync-index`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`), decomposing `knowledge/ledger_sync.py:index_row` (`CC=23`) cleanly to
  `CC <= 15`. Verified via `pr_readiness.py 547 --record` (`READY`, head `503c822e92b92c19bbf4bd3fb3b253bb109b01e8`,
  consensus `APPROVED` on `6ba59ff3`, `18/18` CI `SUCCESS`, Stage 5 calibration `calibrate=success` at
  `plans/I-1796336333-hac-decompose-ledger-sync-index/P-1796336356-ANA-G4N_calibration.md`, Predicted EV `47.20` /
  Actual EV `55.83`, ΔEV `+8.63`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-decompose-ledger-sync-index`, local/remote `I-1796336333-hac-decompose-ledger-sync-index/*` branches, and
  state file pruned.
- **Slice 2 ([PR #548](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/548), merged into `main` as
  `063d0f67dc` at `2026-12-03T22:54:30Z`, `hac-decompose-merge-gate-rel`):** Completed all 5 stages (`antigravity-agent`
  / `gemini-4-neon`), decomposing `scripts/ci_merge_push_gate.py:_relation_check` (`CC=20`, `334L`) cleanly to
  `CC <= 15`. Verified via `pr_readiness.py 548 --record` (`READY`, head `feac27c9dc`, consensus `APPROVED` 3/3 on
  `a95879d4`, `18/18` CI `SUCCESS`, calibration at
  `plans/I-1796336519-hac-decompose-merge-gate-rel/P-1796336542-ANA-G4N_calibration.md`, Predicted EV `32.02`, Actual EV
  `37.55`, ΔEV `+5.53`). Worktree `flow-hac-decompose-merge-gate-rel`, local/remote branches, and state file pruned.
- **Slice 3 ([PR #552](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/552), merged into `main` as
  `3e35e9d60a9e6c4cac39797c0fe3d0b6f9c4d006`, `hac-decompose-children-run-one`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`), decomposing `flow/stages/children.py:_run_one_child` (`CC=20 -> 3`, max CC
  across module `= 6`, `334L`). Verified via `pr_readiness.py 552 --record` (`READY`, head
  `dd27fe82407c61e411e765779b772770fb7dc7b9`, consensus `APPROVED` on `aa4f4384`, `18/18` CI `SUCCESS`, Stage 5
  calibration `calibrate=success` at
  `plans/I-1796338938-hac-decompose-children-run-one/P-1796338960-ANA-G4N-2_calibration.md`, Predicted EV `38.03` /
  Actual EV `45.72`, ΔEV `+7.69`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-decompose-children-run-one`, local/remote `I-1796338938-hac-decompose-children-run-one/*` branches, and
  state file pruned.

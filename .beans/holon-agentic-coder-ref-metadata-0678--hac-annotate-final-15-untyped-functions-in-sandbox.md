---
# holon-agentic-coder-ref-metadata-0678
title: "HAC: annotate final 15 untyped functions in sandbox_executor/src to reach 100.0% return typing"
status: completed
type: task
priority: normal
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - typing
created_at: 2026-12-03T07:29:08Z
updated_at: 2026-12-03T21:19:19Z
---

## Problem

At `holon-agentic-coder@f009800b7`, Aspect 4 (`return_typed_pct`) sits at `99.6%` (`3,862 / 3,877`), missing explicit
return-type annotations on `15` functions across `agent_runner.py` (8 `__init__` methods), `cli/logging.py:stream`,
`entrypoint/intent_creator.py:main`, `entrypoint/planner.py` (`get_file_structure`, `parse_metrics`, `main`),
`flow/child_progress.py:reconcile_with_origin`, and `local_llm.py:redirect_request`.

## Proposed Change

Add explicit return-type annotations to all `15` functions in `apps/sandbox-executor/src/` (sequenced clear of
`entrypoint/planner.py` while Bean `0656` is active/parked) so `return_typed_pct` reaches `100.0%` via Holon flow.

## Acceptance Criteria

- [x] All `15` currently untyped functions in `apps/sandbox-executor/src/` carry explicit return-type annotations
      (`return_typed_pct == 100.0%` in `ecosystem_audit.py`).
- [x] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Notes

- Target repository: `holon-agentic-coder` (`origin/main@f009800b7`).
- Source: `/ecosystem-audit` Aspect 4 gap (`7.5 / 10 -> 9.5+ / 10`).

## Resolution

- **Slice 1 ([PR #506](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/506), merged into `main` as
  `18ae7d8cbf3280e4ac2caec3efdd41f6f10eb3c6` at `2026-12-03T13:18:48Z`):** Completed all 5 stages and annotated the 12
  non-planner untyped functions across `agent_runner.py`, `cli/logging.py`, `entrypoint/intent_creator.py`,
  `flow/child_progress.py`, and `local_llm.py`.
  - **Readiness (`pr_readiness.py 506 --record`)**: Head `398dfcfc3f7a5ad4b4cc4a088daad86d6f5a4fd3`, Consensus
    `APPROVED` (`6ee23a1f`), `18/18` CI `SUCCESS`, Stage 5 calibration at
    `plans/I-1796298235-hac-annotate-untyped-non-planner/P-1796298261-ANA-G4N_calibration.md`,
    `gates: consensus=ok, calibration=ok, pipeline=ok`.
  - **Status**: Worktree and branches pruned. Bean stays `in-progress` for Slice 2 (`entrypoint/planner.py`, 3
    functions, queued behind `0656` / `PR #504`).
- **Slice 2 ([PR #529](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/529), merged into `main` as
  `b40c145388` at `2026-12-03T21:11:43Z`, `hac-annotate-planner-100pct`):** Verified via `pr_readiness.py 529 --record`
  (head `974126998301847f6e625f6356360835c832a4b0`, consensus `APPROVED` on `7f1aaf73a78e6bf490fa8d83448153d7d9db1cde`,
  `18/18` CI `SUCCESS`, calibrated `plans/I-1796321065-hac-annotate-planner-100pct/P-1796321089-ANA-G4N_calibration.md`,
  Predicted EV `48.63` / Actual EV `53.86`, ΔEV `+5.23`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Unblocked
  by `PR #504` merge (`a2db73ae53`). Annotated the final 3 untyped functions in `entrypoint/planner.py`
  (`get_file_structure`, `parse_metrics`, `main`) bringing non-test `return_typed_pct` to `100.0%`, guarded by AST test
  `tests/test_src_return_typing.py`. Worktree `flow-hac-annotate-planner-100pct`, local/remote branches, and state file
  pruned. Bean completed.

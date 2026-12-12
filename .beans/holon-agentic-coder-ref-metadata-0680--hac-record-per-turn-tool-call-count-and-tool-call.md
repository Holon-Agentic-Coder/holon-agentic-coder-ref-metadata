---
# holon-agentic-coder-ref-metadata-0680
title: "HAC: record per-turn tool_call_count and tool_call_failure_count telemetry for live tool_call_failure_rate"
status: completed
type: task
priority: normal
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - telemetry
created_at: 2026-12-03T07:29:08Z
updated_at: 2026-12-07T03:50:49Z
---

## Problem

At `holon-agentic-coder@f009800b7`, Aspect 12 (`6.8 / 10`) still marks `tool_call_failure_rate` as `NOT_MEASURED`
because per-turn runner outputs are not parsed into structured `tool_call_count` / `tool_call_failure_count` fields on
`TurnResult` and execution summary rows, and `.agents/skills/ecosystem_audit/scripts/measure_agent_loop.py` does not
aggregate them.

## Proposed Change

1. Parse optional structured tool-call and tool-failure counts emitted in runner output in
   `apps/sandbox-executor/src/sandbox_executor/turns.py` and propagate them through execution summary ledger rows
   (omitted when unavailable, never fabricated), sequenced cleanly behind Bean `0629` Slice 2.
2. Update `.agents/skills/ecosystem_audit/scripts/measure_agent_loop.py` to compute `tool_call_failure_rate` from
   execution summary rows when recorded (preserving `NOT_MEASURED` otherwise), covered by hermetic unit tests.

## Acceptance Criteria

- [x] `turns.py` and execution ledger summary rows record optional structured `tool_call_count` and
      `tool_call_failure_count` when emitted by runners (omitted when unavailable).
- [x] `.agents/skills/ecosystem_audit/scripts/measure_agent_loop.py` computes live `tool_call_failure_rate` when
      recorded (preserving `NOT_MEASURED` otherwise).
- [x] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Notes

- Target repository: `holon-agentic-coder` (`origin/main@f009800b7`) + harness audit reader.
- Source: `/ecosystem-audit` Aspect 12 `NOT_MEASURED` instrumentation gap (`6.8 / 10 -> 9.5+ / 10`).

## Resolution

- **Slice 1 ([PR #513](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/513), merged into `main` as
  `1cd11e860a` at `2026-12-03T21:04:18Z`, `hac-turn-tool-call-telemetry`):** Completed all 5 stages (`antigravity-agent`
  / `gemini-4-neon`, `todo/intent-0680-hac-turn-tool-call-telemetry.json`) parsing optional `ToolCallStats`
  (`tool_call_count`, `tool_call_failure_count`) in `turns.py` and propagating totals onto Stage 3 execution summary
  ledger rows via `executor/run.py` and `executor/outcome.py`. Verified via `pr_readiness.py 513 --record` (head
  `e834327e24775bc212835f2b1d2b62534d4f8bcb`, consensus `APPROVED` on `86bbb8a8`, `18/18` CI `SUCCESS`, calibration at
  `plans/I-1796302011-hac-turn-tool-call-telemetry/P-1796302043-ANA-G4N_calibration.md`, Predicted EV `52.54`, Actual EV
  `68.00`, ΔEV `+15.46`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-turn-tool-call-telemetry`, local/remote branches, and state file pruned.
  - Note: Iteration 5–7 halted earlier on stale `FIND-CI-005` (`test_preflight_cooldown.py` missing
    `check_image_source_commit` stub + mixed local/CI `FIND-CI` not auto-cleared in-loop); filed as bean `0686`.
- **Slice 2 (Harness `measure_agent_loop.py` AC2, 2026-12-07):** Updated
  `.agents/skills/ecosystem_audit/scripts/measure_agent_loop.py` (`inspect_holon_knowledge`, `measure_agent_loop`) to
  aggregate `tool_call_count` and `tool_call_failure_count` across execution ledger rows and compute live
  `tool_call_failure_rate` when recorded while preserving `NOT_MEASURED` when absent. Added hermetic test
  `test_agent_loop_computes_live_tool_call_failure_rate_when_recorded` in `tests/test_ecosystem_audit.py`. Verified via
  `uvx ruff check .agents/skills/ecosystem_audit/scripts/measure_agent_loop.py tests/test_ecosystem_audit.py` and
  `uv run pytest tests/test_ecosystem_audit.py` (`13 passed`).

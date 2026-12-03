---
# holon-agentic-coder-ref-metadata-0680
title: "HAC: record per-turn tool_call_count and tool_call_failure_count telemetry for live tool_call_failure_rate"
status: in-progress
type: task
priority: normal
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - telemetry
created_at: 2026-12-03T07:29:08Z
updated_at: 2026-12-03T12:39:15Z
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

- [ ] `turns.py` and execution ledger summary rows record optional structured `tool_call_count` and
      `tool_call_failure_count` when emitted by runners (omitted when unavailable).
- [ ] `.agents/skills/ecosystem_audit/scripts/measure_agent_loop.py` computes live `tool_call_failure_rate` when
      recorded (preserving `NOT_MEASURED` otherwise).
- [ ] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Notes

- Target repository: `holon-agentic-coder` (`origin/main@f009800b7`) + harness audit reader.
- Source: `/ecosystem-audit` Aspect 12 `NOT_MEASURED` instrumentation gap (`6.8 / 10 -> 9.5+ / 10`).

## Resolution

- **Slice 1 (target-repo, launched in Slot 1, `hac-turn-tool-call-telemetry`):** Launched `holon flow` with
  `todo/intent-0680-hac-turn-tool-call-telemetry.json` (`antigravity-agent` / `gemini-4-neon`,
  `todo/intent-coverage-0680.json`) targeting `apps/holon-agentic-coder/main` to parse optional `ToolCallStats`
  (`tool_call_count`, `tool_call_failure_count`) in `turns.py` and propagate totals onto Stage 3 execution summary
  ledger rows via `executor/run.py` and `executor/outcome.py`. `holon intent-check` = 0 missing, 0 warnings;
  `coverage_refusal = None`; 0 overlap across all 13 active/open scopes. Harness `measure_agent_loop.py` wiring stays
  deferred until Slice 1 merges.

---
# holon-agentic-coder-ref-metadata-0682
title: "HAC: emit structured JSON token usage from AntigravityAgentRunner so Stage 3 and ACT-CAL populate tokens"
status: completed
type: feature
priority: high
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - telemetry
  - tokens
created_at: 2026-12-03T11:40:58Z
updated_at: 2026-12-05T10:06:00Z
---

## Notes

### Evidence (2026-12-03 fifth-merge audit, `holon-agentic-coder@3fdece020`)

- Bean `0629` Slice 1 (`PR #493`) added `turns.py:parse_token_usage(stdout, stderr)` and Slice 2 (`PR #499`,
  `dbc6cf9a3`) wired `AuthoringOutcome.token_usage` into Stage 3 `outcome.py:_summary_row` (`tokens` in
  `executions.jsonl`), while Bean `0665` (`PR #485`) wired `calibration/actual_evidence.py:measured_tokens` into Stage 5
  `ACT-CAL` rows.
- However, inspecting `apps/sandbox-executor/src/sandbox_executor/agent_runner.py` (`490-501`) at `3fdece020` shows that
  `AntigravityAgentRunner.compose_cmd()` invokes `agy ... --effort <effort> -p <prompt>` without `--output-format json`
  / `stream-json` (defaulting to `--output-format text`, verified via `agy --help`). `ClaudeAgentRunner`,
  `CodexAgentRunner`, `PiAgentRunner`, and `OpenCodeAgentRunner` likewise run in plain-text output mode.
- Because `parse_token_usage(stdout, stderr)` only decodes JSON/KV usage lines from runner output, every live
  `antigravity-agent` turn still yields `token_usage=None`, leaving `tokens_per_verified_merge` (`tokens_median`)
  `NOT_MEASURED` (`null` across all `415` `ACT-CAL` rows) even after `0629` Slice 2.

### Proposed Change

1. Update `AntigravityAgentRunner` in `apps/sandbox-executor/src/sandbox_executor/agent_runner.py` (and `turns.py` /
   runner envelope decoding as needed) so `agy` runs with `--output-format json` (or `stream-json`), preserving plain
   decoded response text for all downstream callers (`planner.py`, `review_ensemble.py`, `resolver.py`, `turns.py`)
   while forwarding structured `usage` (`input_tokens`, `output_tokens`, `cached_tokens`, `total_tokens`) to
   `TurnResult.token_usage`.
2. Add hermetic unit tests in `apps/sandbox-executor/tests/test_agent_runner.py` and `tests/test_turns.py` verifying
   both text-output extraction and non-null `TokenUsage` parsing from `agy` JSON output.

### Expected Gain & Cost

- Unblocks live non-null `tokens` in Stage 3 `executions.jsonl` and Stage 5 `ACT-CAL` (`tokens_per_verified_merge` moves
  off `NOT_MEASURED` across `gemini-4-neon` flows).
- Cost: small change in `agent_runner.py` and `turns.py` plus hermetic tests.

## Acceptance Criteria

- [ ] `AntigravityAgentRunner` emits structured JSON output (or reads structured runner/proxy usage) and decodes clean
      assistant text + non-null `TokenUsage` into `TurnResult.token_usage`.
- [ ] All Stage 2/3/4/5 callers continue to receive unwrapped text output unchanged.
- [ ] Hermetic tests pass under `uv run pytest` and `uv run task lint`.

## Resolution

Delivered via [HAC PR #571](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/571) (`3996ce853d`), merged
2026-12-05: the Antigravity runner emits structured stream-json and decodes token usage per turn into
`TurnResult.token_usage`, with hermetic tests. all 5 stages completed, `pr_readiness.py --record` = `READY` (consensus,
calibration and CI gates ok).

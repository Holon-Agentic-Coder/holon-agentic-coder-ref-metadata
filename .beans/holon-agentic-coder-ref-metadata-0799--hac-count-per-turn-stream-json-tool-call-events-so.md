---
# holon-agentic-coder-ref-metadata-0799
title: "HAC: count per-turn stream-JSON tool-call events so tool_call_failure_rate is live on antigravity-agent"
status: completed
type: task
priority: normal
tags:
  - hac
  - telemetry
  - ecosystem-audit
created_at: 2026-12-07T07:27:50Z
updated_at: 2026-12-07T11:32:41Z
---

## Notes

Found by the 2026-12-07T07:21:49Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T07-21-49Z.md`).

### Evidence

- Bean `0680` (`completed` `2026-12-07T03:50:49Z`) wired `ToolCallStats` (`tool_call_count`, `tool_call_failure_count`)
  parsing in `sandbox_executor/turn_telemetry.py` and aggregation in
  `.agents/skills/ecosystem_audit/scripts/measure_agent_loop.py`.
- However, `turn_telemetry.py` only parses summary JSON/KV fields (`tool_call_count`, `tool_calls`, `toolCallCount`,
  `tool_call_failure_count`, etc.) and does not count individual per-turn stream-JSON tool-call / tool-result events.
- As a result, **`0/8` recent `antigravity-agent` execution ledgers (`I-1796606778..I-1796615526`, including
  `PR #635`–`#640`)** recorded `tool_call_count` or `tool_call_failure_count`, so `ecosystem_audit.py` still reports
  `tool_call_failure_rate: NOT_MEASURED` (`Aspect 12`: HAC `8.1`, COH `8.7`).

### Proposed Change

1. Extend `apps/sandbox-executor/src/sandbox_executor/turn_telemetry.py` / `turns.py` stream parsing to tally per-turn
   stream-JSON tool-call and tool-error events emitted by `antigravity-agent` / `claude-agent` / `codex-agent` when no
   summary `tool_call_count` field is emitted, propagating totals onto execution summary ledger rows.
2. Add hermetic unit tests with captured `antigravity-agent` stream-JSON lines covering successful and failed tool
   calls.

### Expected Gain & Cost

- Turns `tool_call_failure_rate` from `NOT_MEASURED` into a live `Aspect 10`/`Aspect 12` signal on `antigravity-agent`
  flows without modifying `measure_agent_loop.py`.
- Cost: small `turn_telemetry.py` / `turns.py` parser extension and unit tests.
- 2026-12-07T09:40:54Z: Launched holon flow (todo/intent-0799-hac-stream-json-tool-call-counts.json) under
  gemini-4-neon.

## Acceptance

- `turn_telemetry.py` and `turns.py` count per-turn stream-JSON tool-call and tool-failure events (including
  `antigravity-agent` stream output) when summary `tool_call_count` keys are absent, and omit fields when no structured
  stream telemetry is present.
- Execution summary ledger rows record live `tool_call_count` and `tool_call_failure_count` on `antigravity-agent` turns
  so `ecosystem_audit.py` computes `tool_call_failure_rate` instead of `NOT_MEASURED`.
- Hermetic unit tests cover stream-JSON tool-call counting and error tallying; `uv run pytest` and `uv run task lint`
  pass.

## Resolution

Delivered via [PR #655](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/655) and merged into `main`
(`1e6aa04ba8950ea5e5fae263ce578a9beb01e888`, head `e5b045543c5a431e4ca2bd39e49c3ab031ee3e94`, merged
`2026-12-07T11:18:11Z`; `MAIN GREEN` on `1e6aa04b`):

- **Key Deliverables**: Extended `apps/sandbox-executor/src/sandbox_executor/agy_stream_output.py`, `turn_telemetry.py`,
  and `turns.py` to count per-turn stream-JSON tool-call and tool-failure events when summary `tool_call_count` keys are
  absent.
- **Verification & Tests**: Updated `tests/test_agy_stream_output.py`, `tests/test_executor_token_telemetry.py`, and
  `tests/test_turns_telemetry.py`; all 18 CI checks green on head `e5b04554` (`17 SUCCESS`, `1 NEUTRAL` `CodeQL`).
- **Holon Flow Traversal**: Consensus `APPROVED` (3/3) on `bb577e75`. `calib: []` — PR `#655` merged while Stage 5 was
  waiting on `e5b04554` CI, so Stage 5 failed fetching the deleted remote branch and no follow-up calibration ran.

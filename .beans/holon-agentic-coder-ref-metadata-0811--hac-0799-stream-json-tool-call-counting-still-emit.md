---
# holon-agentic-coder-ref-metadata-0811
title: "HAC 0799 stream-JSON tool-call counting still emits null tool_call_count on live antigravity-agent turns"
status: completed
type: bug
priority: normal
tags:
  - hac
  - telemetry
  - ecosystem-audit
created_at: 2026-12-07T16:04:33Z
updated_at: 2026-12-07T20:34:35Z
---

## Notes

Found by the 2026-12-07T15:57:19Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T15-57-19Z.md`). Follow-up to `0799` (`PR #655`).

### Evidence

- `PR #655` (`0799`) merged at `2026-12-07T11:18:11Z` (`1e6aa04b`), and `holon/agent-antigravity` images were rebuilt to
  `9d933e61d` before `11:53Z`.
- Yet **`0/5` live `antigravity-agent` (`1.5.25`) flows** merged after `9d933e61d` (`#662`, `#663`, `#665`, `#666`,
  `#667`) and `PR #670` (`E-1796649514-ANA-G4N`) emitted `tool_call_count` or `tool_call_failure_count` in
  `executions.jsonl` (even though all `5/5` recorded `tokens`, lifting `tokens_measured_count` `46 -> 51`), so
  `ecosystem_audit.py` still reports `tool_call_failure_rate: NOT_MEASURED`.
- `agy_stream_output.py:49-56` (`_parse_agy_ndjson_lines`) returns `None` if any non-empty line is non-JSON or has an
  `event` outside `{"init", "step_update", "result"}`, and `turn_telemetry.py:48` only counts `step_type` in
  `{"tool_call", "tool_use", "function_call", "mcp_tool_use", "command_execution"}` — which does not match live `agy`
  `1.5.25` stream-JSON output.

### Proposed Change

1. Capture one real `agy --output-format stream-json` NDJSON transcript (version `1.5.25`) with at least one tool call
   and inspect the actual `event`, `step_type`, tool-name, and failure keys emitted.
2. Update `agy_stream_output.py` (ignoring non-JSON or unknown auxiliary events instead of aborting the whole stream,
   and matching actual `agy` step/tool events) and `turn_telemetry.py` (`_AGY_TOOL_STEP_TYPES` / `_is_tool_failure`) so
   live `antigravity-agent` runs populate `tool_call_count` and `tool_call_failure_count` on execution summary ledger
   rows.
3. Add a hermetic unit test fixture built from the captured real `agy` `1.5.25` stream-JSON lines.

### Expected Gain & Cost

- Turns `tool_call_failure_rate` from `NOT_MEASURED` to a live `Aspect 10` / `Aspect 12` metric on `antigravity-agent`.
- Cost: small bounded update to `agy_stream_output.py`, `turn_telemetry.py`, and tests.
- 2026-12-07T16:27:57Z: Launched HAC flow hac-agy-stream-json-tool-calls (27be3672, antigravity-agent/gemini-4-neon,
  HOLON_TURN_STALL_SECONDS=600, --bean 0811) off green main e5ee26ef.
- 2026-12-07T19:20:54Z: PR #677 (ac548f90) completed Stage 1-5 (APPROVED 3/3 on df922f29, calibrated EV 65.95/65.47,
  delta -0.48); final head ac548f90 has 0 pull_request checks registered during GitHub Actions dispatch incident
  (19:14Z-19:20Z) — held out of BATCH READY until final-head CI verifies.

## Acceptance

- Live `antigravity-agent` (`1.5.25`) turns emit non-null `tool_call_count` and `tool_call_failure_count` onto
  `executions.jsonl` summary rows so `ecosystem_audit.py` reports a live `tool_call_failure_rate`.
- Hermetic tests in `apps/sandbox-executor/tests/test_agy_stream_output.py` and `test_turns_telemetry.py` replay a
  captured `agy` `1.5.25` stream-JSON transcript with tool calls and failures; `uv run pytest` and `uv run task lint`
  pass.

## Resolution

Delivered via [PR #677](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/677) and merged into `main`
(`1aec9bb3`):

- **Key Architectural Deliverables**: Updated `sandbox_executor/turn_telemetry.py` to recognize live `antigravity-agent`
  (`1.5.25`) stream-JSON tool-call and failure events and record non-null `tool_call_count` and
  `tool_call_failure_count`.
- **Verification & Tests**: Added hermetic tests in `tests/test_agy_stream_output.py` and
  `tests/test_turns_telemetry.py`. `pr_readiness` (`--record`): head `ac548f90`, consensus `APPROVED` on `df922f29`,
  calibration `ok`, pipeline reported `not ready: CI pending (outstanding gates: pipeline)` (`(none)` `PENDING`).
- **Holon Flow Traversal**: All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed; Stage 5
  calibration `success` (`plans/I-1796660938-hac-agy-stream-json-tool-calls/P-1796660967-ANA-G4N_calibration.md`).

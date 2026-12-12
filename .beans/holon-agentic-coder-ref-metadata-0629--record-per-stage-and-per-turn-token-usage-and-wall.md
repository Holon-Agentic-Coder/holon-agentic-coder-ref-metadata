---
# holon-agentic-coder-ref-metadata-0629
title: "Record per-stage and per-turn token usage and wall timings in checkpoints"
status: in-progress
type: feature
priority: normal
tags:
  - flow
  - telemetry
  - tokens
  - holon-agentic-coder
created_at: 2026-11-27T11:52:42Z
updated_at: 2026-12-07T08:01:18Z
---

## Notes

### Evidence (2026-11-27T11:52Z fifth-merge audit)

- While Bean `0412` tracks wrapper `todo/flow-*.log` persistence and missing sub-step wall timings (`pre_flight`,
  `stage5_ci_reg_wait`, per-reviewer latencies, resolver inner splits), inspecting `checkpoint-*.json` context fields,
  `executions/E-*.md`, and `holon-knowledge/ledger/pending/executions/*.jsonl` at `hac@2a83e4cc7` confirms that **LLM
  token usage** (input, output, cached, total tokens) and **structured per-stage / per-turn wall seconds** are not
  recorded in checkpoint JSON or execution records.
- When `post-pr-merge` prunes merged flow worktrees (as happened for 6 of the 7 HAC PRs `#412`, `#414`, `#416–#418`,
  `#422`), any unlogged timing or token data disappears completely from disk (`0/14` flows wrote `todo/flow-*.log` in
  `10:49Z–11:47Z`).
- Without structured token and wall-time fields in `executions.jsonl` / `P-*_calibration.md`, audits cannot compare
  token cost or per-stage latency across `gemini-4-neon` vs fallback tiers (`gemini-4-argon`, `gemini-4-hydrogen`).

### Proposed Change

1. Capture runner-emitted token usage (`input_tokens`, `output_tokens`, `cached_tokens`, `total_tokens`) and per-turn
   elapsed seconds in `turns.py` / `TurnOutcome` when reported by the runner or proxy summary.
2. Persist structured `step_timings` and `token_usage` per stage/turn in `FlowContext` (`checkpoint-*.json`), append
   compact summary fields to `executions.jsonl` and `executions/E-*.md`, and surface totals in Stage 5
   `P-*_calibration.md`.

### Expected Gain & Cost

- Makes token cost and stage/turn latency observable even after worktree pruning, enabling data-driven model-ladder and
  prompt-budget tuning.
- Cost: ~80 lines across `turns.py`, `flow/context.py`, `calibration/`, and hermetic unit tests.
- 2026-12-07T07:24:41Z: Launched Slice 3 flow hac-calibration-token-report (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green HAC main 7984828a: renders optional measured actual.tokens and actual.duration_seconds
  in calibration/report.py format_markdown_report() while preserving golden None-omission compatibility (intent
  todo/intent-0629-hac-calibration-token-report.json, coverage todo/intent-coverage-0629.json).
- 2026-12-07T07:55:53Z: Slice 3 READY: HAC PR #641 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/641,
  head 2d757cf016e230fb6d2027c32c210e7b00303d93, MERGEABLE/CLEAN) completed all 5 stages on
  antigravity-agent/gemini-4-neon. pr_readiness.py 641 --record: consensus APPROVED on 7a0f28b8, Stage 5 calibrated
  (plans/I-1796628310-hac-calibration-token-report/P-1796628337-ANA-G4N-2_calibration.md, Predicted EV 53.26 / Actual EV
  46.0, delta -7.26), 18/18 CI checks SUCCESS (gates: consensus=ok, calibration=ok, pipeline=ok); awaiting maintainer
  merge.
- 2026-12-07T08:00:37Z: Slice 3 merged: PR #641 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/641)
  merged into main as 85164a0880bc5de416f0a58ee86b0ca848c88baf at 2026-12-07T07:56:51Z. pr_readiness.py 641 --record:
  READY head 2d757cf016e230fb6d2027c32c210e7b00303d93, Review Verdict APPROVED on 7a0f28b8, Stage 5 Calibration
  calibrate=success (plans/I-1796628310-hac-calibration-token-report/P-1796628337-ANA-G4N-2_calibration.md), 18/18 CI
  checks SUCCESS (gates: consensus=ok, calibration=ok, pipeline=ok). main_ci_check.py: MAIN GREEN (85164a08). HAC
  images/CLI rebuilt at 85164a0880bc5de416f0a58ee86b0ca848c88baf. Bean stays in-progress because FlowContext/checkpoint
  token & wall-time persistence still remains.

## Acceptance Criteria

- [ ] `TurnOutcome` and `FlowContext` record optional structured token counts (`input`, `output`, `cached`, `total`) and
      per-stage / per-turn elapsed seconds when available.
- [ ] `checkpoint-*.json`, `executions/*.jsonl`, and Stage 5 `P-*_calibration.md` include the recorded duration and
      token summary fields without breaking append-only schema checks.
- [ ] Hermetic tests verify token and timing propagation with `uv run pytest` and `uv run task lint`.

## Resolution

- **Slice 1 ([PR #493](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/493), merged into `main` as
  `33cfbed7436c9ec67af19000bad36d12bba5b956` at `2026-12-03T07:08:48Z`):** Added structured `TokenUsage`
  (`input_tokens`, `output_tokens`, `cached_tokens`, `total_tokens`) and monotonic `elapsed_seconds` capture on
  `TurnResult` in `apps/sandbox-executor/src/sandbox_executor/turns.py` with tests in `tests/test_turns.py`.
  - **Readiness (`pr_readiness.py 493 --record`)**: Head `ad461b2cb0b83f360564a64842111a51f212f20b`, Consensus
    `APPROVED` (`72c6ff92`), `18/18` CI `SUCCESS`, Stage 5 calibration at
    `plans/I-1796266195-hac-turn-token-timing-telemetry/P-1796266220-ANA-G4N_calibration.md`.
  - **Status**: Worktree and branches pruned. Bean stays `in-progress` for Slice 2 (`FlowContext`, `executions.jsonl`,
    `executions/E-*.md`, and Stage 5 `P-*_calibration.md` persistence).
- **Slice 2 ([PR #499](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/499), merged into `main` as
  `dbc6cf9a3bd3260316529e4baf8fedfa3f75df51` at `2026-12-03T11:26:32Z`):** Aggregated optional `TokenUsage` on
  `AuthoringOutcome` and propagated optional token telemetry into Stage 3 execution summary ledger rows
  (`test_executor_token_telemetry.py`).
  - **Readiness (`pr_readiness.py 499 --record`):** Head `7d30a3513f4a495dbd6f711a01825486d0a9443d`, Consensus
    `APPROVED` (`3aa622d7`), Stage 5 calibration at
    `plans/I-1796282685-hac-executor-token-usage-ledger/P-1796282710-ANA-G4N_calibration.md`, `18/18` CI `SUCCESS`,
    `gates: consensus=ok, calibration=ok, pipeline=ok`.
  - **Status:** Worktree and branches pruned. Bean stays `in-progress` for Slice 3 (`FlowContext` / Stage 5
    `P-*_calibration.md` token totals).
- **Slice 3 ([PR #641](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/641), merged into `main` as
  `85164a0880bc5de416f0a58ee86b0ca848c88baf` at `2026-12-07T07:56:51Z`):** Stage 5 `CalibrationReport` computes and
  renders optional `actual.tokens` and `actual.duration_seconds` in `calibration/report.py` `format_markdown_report()`
  while preserving golden `None`-omission compatibility.
  - **Readiness (`pr_readiness.py 641 --record`):** Head `2d757cf016e230fb6d2027c32c210e7b00303d93`, Consensus
    `APPROVED` (`7a0f28b8`), Stage 5 calibration at
    `plans/I-1796628310-hac-calibration-token-report/P-1796628337-ANA-G4N-2_calibration.md`, `18/18` CI `SUCCESS`,
    `gates: consensus=ok, calibration=ok, pipeline=ok`; `main_ci_check.py`: `MAIN GREEN` (`85164a08`).
  - **Status:** Worktree and branches pruned. Bean stays `in-progress` because `FlowContext`/checkpoint token &
    wall-time persistence still remains.

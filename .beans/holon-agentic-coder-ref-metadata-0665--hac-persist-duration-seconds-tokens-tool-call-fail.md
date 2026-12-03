---
# holon-agentic-coder-ref-metadata-0665
title: "HAC: persist duration_seconds, tokens, tool_call_failure_rate and compaction telemetry in Stage 5 ACT-CAL rows"
status: completed
type: task
priority: high
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - observability
  - telemetry
created_at: 2026-12-02T23:18:01Z
updated_at: 2026-12-03T02:47:48Z
---

## Problem

Stage 5 `ACT-CAL` calibration rows in `holon-knowledge/ledger/executions.jsonl` currently leave
`actual_metrics.duration_seconds` and `actual_metrics.tokens` as `null`, making agent-loop efficiency and token
economics unmeasurable across merges (Aspect 12).

## Evidence

- `ecosystem-audit` at `c176d4a3a` (`2026-12-02T23:12:44Z`) found `duration_seconds: null` and `tokens: null` across all
  `391` calibration rows, leaving `tokens_per_verified_merge`, `duration_seconds_median`, `tool_call_failure_rate`, and
  `context_compaction_loss` as `NOT_MEASURED`.

## Proposed Change

1. Update Stage 5 calibration metric collection to populate non-null `duration_seconds` and `tokens` (and tool-call
   failure count / compaction count when present in stage checkpoints or execution records) in `actual_metrics` of
   `ACT-CAL` rows.
2. Coordinate with bean `0629` (per-turn token usage & wall timings in checkpoints) and add hermetic tests verifying
   non-null persistence.

## Acceptance Criteria

- Stage 5 calibration populates non-null `duration_seconds` and `tokens` (plus tool-call failure count when available
  from stage logs/checkpoints) in `actual_metrics` of `ACT-CAL` rows.
- Hermetic tests verify non-null persistence under `uv run pytest`.

## Notes

## Resolution

- Merged
  [Holon-Agentic-Coder/holon-agentic-coder#485](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/485)
  (`c41c015bff093c7d743d1c06d4d2c7842546ba22`, `2026-12-03T02:40:17Z`; `pr_readiness.py 485 --record` = `READY`,
  consensus `APPROVED` on `d2b53897`, `18/18` checks `SUCCESS`, calibrated at
  `plans/I-1796258851-hac-calibration-telemetry/P-1796258923-CLA-CO5.5-2_calibration.md`).
- Updated Stage 5 calibration metric collection (`calibration/actual.py`, `calibration/actual_evidence.py`) with tests
  (`tests/test_calibration_metrics.py`, `tests/test_calibration.py`, `tests/test_calibration_commit.py`); pruned
  worktree `flow-hac-calibration-telemetry`.

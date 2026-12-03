---
# holon-agentic-coder-ref-metadata-0665
title: "HAC: persist duration_seconds, tokens, tool_call_failure_rate and compaction telemetry in Stage 5 ACT-CAL rows"
status: in-progress
type: task
priority: high
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - observability
  - telemetry
created_at: 2026-12-02T23:18:01Z
updated_at: 2026-12-03T00:45:44Z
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

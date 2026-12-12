---
# holon-agentic-coder-ref-metadata-0821
title:
  "ecosystem_audit drops pending execution summary rows so tool_call_failure_rate stays NOT_MEASURED despite live
  telemetry"
status: completed
type: bug
priority: normal
tags:
  - harness
  - audit
  - observability
created_at: 2026-12-08T10:12:39Z
updated_at: 2026-12-08T23:18:59Z
---

## Notes

Logged by the session-start self-improvement audit (`docs/ecosystem-audit-report-2026-12-08T10-08-58Z.md`). Target:
harness skill script `.agents/skills/ecosystem_audit/scripts/measure_agent_loop.py` (directly editable harness file).

- **Evidence:** `ecosystem_audit.py` at `2026-12-08T10:08:58Z` reports
  `tool_call_failure_rate: NOT_MEASURED: per-turn tool telemetry not present in checked-in repo ledgers` for
  `holon-agentic-coder@f238db021`, while `origin/main` holds two execution summary rows with `tool_call_count` `69` and
  `38` and `tool_call_failure_count` `0` (`#679`, `#680`): a hand count gives `0 / 107 = 0.0` (`n = 2`).
- **Cause:** `measure_agent_loop.py:93-98` `_collect_execution_rows` keeps a pending-fragment row only when it has
  `action_id`, `outcome` or `action_origin == "calibration"`. Execution summary rows (`entry_type: summary`, keyed by
  `execution_id`) have none of those, so they are dropped before the `tool_call_count` loop at lines `161-168` ever sees
  them.
- **Proposed change:** include pending rows with `entry_type == "summary"` (de-duplicated by `execution_id` plus
  `ledger_revision`, latest wins) in the tool-telemetry pass, and report `tool_call_count`, `tool_call_failure_count`,
  `tool_call_failure_rate` and the number of executions measured (`n / total`) the way `tokens_median` reports its
  coverage.
- **Expected gain:** the audit stops reporting a measured signal as `NOT_MEASURED` (zero-fabrication rule cuts both
  ways); Aspect 10 and 12 scores can move on evidence.
- **Cost:** small script change plus a test under `tests/`.
- 2026-12-08T12:45:11Z: Fifth-merge audit (docs/ecosystem-audit-report-2026-12-08T12-40-36Z.md): HAC #683 (bean 0820,
  execution summary rows record tool_call_count) merged as 9f071fa54 at 12:23:31Z; the audit run at 12:40:36Z on
  4aa9dc527 still reports tool_call_failure_rate NOT_MEASURED for both repositories, so the gap is now only on the audit
  script's side.

## Acceptance

- [x] With a fixture ledger whose pending fragment holds an `entry_type: summary` row carrying `tool_call_count` and
      `tool_call_failure_count`, `inspect_holon_knowledge` returns the summed counts, the rate and the
      measured-execution coverage; revised summary rows of one execution are counted once.
- [x] A ledger with no such rows still reports `NOT_MEASURED` with its reason.
- [x] The Markdown report prints the rate with its coverage (`n / total`); `uv run pytest` passes.

## Resolution

`measure_agent_loop.py` now reads execution summary rows (`entry_type: summary` without `execution_branch`, so review
summaries are left out) from `executions.jsonl` and every pending fragment, keeps one row per `execution_id` (the latest
`ledger_revision` that measured tool calls) and sums `tool_call_count` and `tool_call_failure_count`.
`inspect_holon_knowledge` returns the counts, the rate and `tool_call_measured_count` / `tool_call_total_count`; the
Markdown report prints the rate with its coverage in a snapshot row and in the Aspect 12 signals, and a ledger with no
measured row stays `NOT_MEASURED` with the reason and the `n/total` coverage. Tests in `tests/test_ecosystem_audit.py`.
Live run on `origin/main`: HAC `0.0 (0/525 calls, 10/574 executions)`, COH `0.0 (0/152 calls, 6/124 executions)`.

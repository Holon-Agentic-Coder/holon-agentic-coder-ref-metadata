---
# holon-agentic-coder-ref-metadata-0855
title: "Flow wrapper treats a Stage 4 resolver pre-push test halt as quota exhaustion and steps down the model ladder"
status: completed
type: task
priority: normal
created_at: 2026-12-09T03:25:48Z
updated_at: 2026-12-09T06:01:38Z
---

## Notes

Bean 0829 flow hac-ci-wait-queue-run-seconds, 2026-12-09: Stage 4 halted at 03:17:53Z with "resolver failed: Resolver
pre-push test failed" (4 introduced failures: three in tests/flow/review/test_sync_points.py and
test_broad_except_ratchet.py). The wrapper then logged "Detected model credit, quota, or session limit exhaustion" and
stepped down claude-fable-5-2 -> claude-opus-5-5, resuming from the checkpoint. The quota match was most likely on
earlier reviewer quota lines in the same log (02:09Z), not on this exit. The resume failed at once because the halted
resolver left its edits uncommitted (target sync refuses a dirty worktree; bean 0825 covers salvage). Saved patch:
scratchpad 0829-resolver-uncommitted-2026-12-09.patch; the coordinator restored the worktree and resumed.

## Acceptance

- [x] Quota detection reads only the exiting run's own failure, not earlier lines of the shared log.
- [x] A resolver pre-push halt is reported as a code halt and is not retried on another model; a test covers it.

## Resolution

`.agents/skills/holon_flow/scripts/flow_failure.py` (new) extracts the exiting run's own failure: the `-> Error:` part
of the last Holon Flow Summary block, or the last 200 lines when the run printed no summary. `is_quota_error`,
`is_provider_wide_quota_error` and the named-reset parse in `run_holon_flow.py` read only that text, so reviewer quota
lines the engine already stepped past no longer trigger a step-down. A `Resolver pre-push test failed` exit is logged as
a code halt, never retried on another model, and recorded as `halt_kind: code` with a code-halt `next_action` in the
flow state file. Tests: `tests/test_flow_code_halt.py` (8, including the 0829 log shape); replaying the real 0829 log
now gives quota False / code halt True, and the 0831 agy quota exit still parses its reset.

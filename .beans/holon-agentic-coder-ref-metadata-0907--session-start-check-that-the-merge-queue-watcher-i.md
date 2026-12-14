---
# holon-agentic-coder-ref-metadata-0907
title: "Session-start check that the merge-queue watcher is running"
status: completed
type: task
priority: high
created_at: 2026-12-10T06:33:27Z
updated_at: 2026-12-13T14:09:49Z
---

## Notes

- 2026-12-10T06:33:38Z: Invariant 'merge-queue-watcher' in .agents/invariants.yml is partial until a check fails closed
  when no watcher runs. The coordinator starts the watcher at session start and restarts it if it stops
  (.agents/coordination.md); today only the rule text says so.

## Acceptance

- [x] A session-start check (for example a bean_progress or slot_keeper flag, or merge_queue_watcher.py --status) exits
      non-zero when no merge-queue watcher has polled within the last 10 minutes.
- [x] A test under tests/ covers the running and the stopped case.
- [x] The merge-queue-watcher entry in .agents/invariants.yml becomes enforced and names the check.

## Resolution

Implemented the session-start freshness check via `uv run python .agents/scripts/merge_queue_watcher.py --status`:

- `check_status` in `.agents/scripts/merge_queue_watcher.py` reads `last_polled_at` from
  `.subagent/merge_queue_watcher_state.json` (or `--state`), returning exit `0` when a poll occurred within `--max-age`
  (default 600 s / 10 minutes) and exit `1` otherwise (missing, unreadable, or stale state).
- Added unit and subprocess tests for running and stopped cases in
  `tests/test_merge_queue_watcher.py::test_status_exits_zero_when_polled_within_ten_minutes_and_nonzero_when_stopped`.
- Updated `merge-queue-watcher` in `.agents/invariants.yml` to `status: "enforced"` with `open_beans: []` and wired the
  script and test checks, and documented `--status` in `.agents/pr-merging.md`.

---
# holon-agentic-coder-ref-metadata-0907
title: "Session-start check that the merge-queue watcher is running"
status: todo
type: task
priority: high
created_at: 2026-12-10T06:33:27Z
updated_at: 2026-12-10T06:33:38Z
---

## Notes

- 2026-12-10T06:33:38Z: Invariant 'merge-queue-watcher' in .agents/invariants.yml is partial until a check fails closed
  when no watcher runs. The coordinator starts the watcher at session start and restarts it if it stops
  (.agents/coordination.md); today only the rule text says so.

## Acceptance

- [ ] A session-start check (for example a bean_progress or slot_keeper flag, or merge_queue_watcher.py --status) exits
      non-zero when no merge-queue watcher has polled within the last 10 minutes.
- [ ] A test under tests/ covers the running and the stopped case.
- [ ] The merge-queue-watcher entry in .agents/invariants.yml becomes enforced and names the check.

## Resolution

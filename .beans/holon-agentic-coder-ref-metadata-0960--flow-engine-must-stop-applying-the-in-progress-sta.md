---
# holon-agentic-coder-ref-metadata-0960
title: "Flow engine must stop applying the in-progress status label to linked issues"
status: todo
type: task
priority: high
tags:
  - invariant
  - flow-engine
created_at: 2026-12-15T10:11:05Z
updated_at: 2026-12-15T10:11:19Z
---

## Notes

The flow engine's Stage 1 (intent) applies the `in-progress` label to the linked issue via `mark_work_item_in_progress`
(`flow/github/issues.py` + `flow/stages/intent.py`), violating the "No status labels" hard rule: the Project #2 board
column is the single source of truth for workflow status. Observed on #1405 and #865 (re-applied after manual removal);
the stale labels were removed by hand on 2026-12-15. Every future flow launch re-applies the label until the engine
stops.

HAC home: apps/holon-agentic-coder/main/apps/sandbox-executor/src/sandbox_executor/flow (the change lands here).

## Acceptance

- [ ] Stage 1 no longer applies any status label to the linked issue (the `mark_work_item_in_progress` call is gone)
- [ ] The label add/remove code path and its tests are retired or repurposed without breaking the abandon path
- [ ] A hygiene check fails when a flow launch leaves a Project #2 column-name label on its linked issue
- [ ] Merged to main with CI green; the #1405 and #865 cards verified label-free after merge

## Resolution

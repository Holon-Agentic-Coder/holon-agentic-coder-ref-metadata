---
# holon-agentic-coder-ref-metadata-0717
title: "Plan scope guard counts prose bullets under ## Touch Set as touch paths; planner adds unlisted new modules"
status: todo
type: task
priority: normal
created_at: 2026-12-04T05:28:45Z
updated_at: 2026-12-04T05:28:45Z
---

## Notes

## Resolution

## Notes

Flow coh-split-ab-evaluation Stage 2 (2026-12-04) failed: plan_scope_guard._plan_touch_set_paths takes every bullet up
to the next `##` heading, so a planner prose bullet listing verified-but-unchanged files (`ab_testing/__init__.py`, a
short path) was read as a touch path; the planner also named two new modules not in intent.scope without a
`## Scope expansion` section (related: planner prompt bean on the scope-expansion heading).

## Acceptance

- The planner prompt states that `## Touch Set` holds only full repository-relative paths that change, and that new
  files outside intent.scope go under `## Scope expansion`.
- The scope guard reports a short or non-path bullet as a formatting error naming the line, not as an out-of-scope path.

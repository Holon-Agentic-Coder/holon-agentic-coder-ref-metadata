---
# holon-agentic-coder-ref-metadata-0717
title: "Plan scope guard counts prose bullets under ## Touch Set as touch paths; planner adds unlisted new modules"
status: in-progress
type: task
priority: normal
created_at: 2026-12-04T05:28:45Z
updated_at: 2026-12-05T10:23:58Z
---

## Notes

- parked 2026-12-04T07:07:45Z: blocked by HAC PR #579 (hac-derive-lazy-exports) on
  apps/sandbox-executor/src/sandbox_executor/flow/stages/plan_scope_guard.py; Stage 1-2 done
  (I-1796367793-hac-touchset-prose-bullets, plan P-1796367834-CLA-CO5.5, EV 41.27); resume from checkpoint
  apps/holon-agentic-coder/flow-hac-touchset-prose-bullets/.holon/flow/checkpoint-hac-touchset-prose-bullets.json when
  #579 merges.
- resumed 2026-12-05T10:23:58Z: #579 merged 2026-12-05T09:56:12Z; no open PR overlaps the touch set; resuming Stage 3
  from checkpoint on claude-agent/claude-opus-5-5 (Stage 3 target-sync picks up the 21 newer main commits).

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

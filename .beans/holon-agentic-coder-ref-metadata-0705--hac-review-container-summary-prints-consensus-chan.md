---
# holon-agentic-coder-ref-metadata-0705
title: "HAC: review container summary prints Consensus CHANGES_REQUESTED while 3/3 approved and CI pending"
status: todo
type: task
priority: normal
created_at: 2026-12-04T05:00:28Z
updated_at: 2026-12-05T11:51:51Z
---

## Notes

On PR #570 (bean 0693) review iteration 4, the review container's summary printed "Consensus: CHANGES_REQUESTED" while
all three reviewers had approved and 5 CI checks were still pending; the engine then reached approval once CI passed.
The same run logged "uncommitted changes remain in the worktree after Stage 5", but the worktree was clean when checked
at 2026-12-04T05:00Z, so that warning may also be spurious.

### Audit evidence, 2026-12-05T11:51:47Z

Seen on 6 of 8 coherence flows since 10:03Z (#117, #119, #120, #122, #123, #124 logs): every reviewer APPROVED (0/0/0),
one CI check pending, summary "Ensemble: CHANGES_REQUESTED" and "Consensus: CHANGES_REQUESTED", then approval at
iteration 1 once CI settled (16 to 65 s). No time lost, but coordinators and readiness checks read the line literally
(0719 progress notes quote it), so the misleading verdict costs attention on every flow.

## Acceptance

- The review summary reports a distinct pending-CI state (not CHANGES_REQUESTED) when every reviewer approved and CI is
  still running.
- The Stage 5 uncommitted-changes warning names the paths it found, and does not fire on a clean worktree.
- pytest covers both.

## Resolution

---
# holon-agentic-coder-ref-metadata-0716
title: "Stage 5 publishes to a PR branch already merged and then fails on UNKNOWN mergeability"
status: todo
type: task
priority: normal
created_at: 2026-12-04T05:26:10Z
updated_at: 2026-12-05T10:01:46Z
---

## Notes

### Evidence (2026-12-05 fifth-merge audit)

- The calibration for #573 had to land as its own PR #578 (22 commits, 119 lines in 2 files, created 05:27:11Z, merged
  2026-12-05T09:55:53Z): one extra PR, one extra full pipeline and a second human merge for a calibration-only change.
  Stage 5 of that flow ended exit 1 after 124.5 min wall (`flow-hac-batch-stage4-pushes.log`).

## Resolution

## Problem

Flow `hac-batch-stage4-pushes` (PR #573, 2026-12-04): the maintainer merged the PR at 05:19:13Z while Stage 5 waited on
merged-head CI. Stage 5 did not check the PR state: it calibrated, then `publish_calibration` pushed the execution
branch `.../E-1796354834-CLA-CO5.5/_` (deleted by the merge) back to origin at `d8476d77`, along with `/calibrated`.
Final-head CI read "pull request head lagged the pushed head", and the flow then failed with "PR mergeability unresolved
(UNKNOWN/UNKNOWN) after 3 probes" instead of finishing cleanly as a merged PR. The calibration report and reconciliation
row are only on `/calibrated`, not on main.

## Acceptance Criteria

- [ ] Stage 5 checks the PR state before publishing; a merged PR pushes only `/calibrated` (never re-creates the merged
      head branch) and records the flow as a clean merged finish with a calibration-only follow-up note.
- [ ] Mergeability probing treats a MERGED PR as terminal success, not UNKNOWN.

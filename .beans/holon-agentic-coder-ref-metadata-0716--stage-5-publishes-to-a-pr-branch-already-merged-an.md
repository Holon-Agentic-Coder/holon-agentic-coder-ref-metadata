---
# holon-agentic-coder-ref-metadata-0716
title: "Stage 5 publishes to a PR branch already merged and then fails on UNKNOWN mergeability"
status: completed
type: task
priority: normal
created_at: 2026-12-04T05:26:10Z
updated_at: 2026-12-05T15:19:33Z
---

## Notes

### Evidence (2026-12-05 fifth-merge audit)

- The calibration for #573 had to land as its own PR #578 (22 commits, 119 lines in 2 files, created 05:27:11Z, merged
  2026-12-05T09:55:53Z): one extra PR, one extra full pipeline and a second human merge for a calibration-only change.
  Stage 5 of that flow ended exit 1 after 124.5 min wall (`flow-hac-batch-stage4-pushes.log`).
- Evidence (`2026-12-05T11:55:06Z`): coherence #125 (flow `coh-split-agents-command`) merged 11:52:50Z while Stage 5 was
  publishing; the calibration report was already in the PR and reached main `cff1cd0`, but the flow still ended exit 1
  with "PR mergeability unresolved (UNKNOWN/UNKNOWN) after 3 probes".
- 2026-12-05T13:56:29Z: Flow hac-stage5-merged-pr-finish launched (claude-agent/claude-opus-5-5) on origin/main
  d2c8d6a52 (green); intent todo/intent-hac-stage5-merged-pr-finish.json covers both ACs; merged-head-gate UNKNOWN case
  (#124) left out of scope.
- 2026-12-05T15:07:28Z: PR https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/608 consensus-approved at
  review iteration 2 (iter 1: 5 nits, 1 applied, 4 rejected with reasons) and Stage 5 calibrated (EV predicted 39.70,
  actual 57.64); calibration report in PR diff; MERGEABLE/CLEAN, CI green. Awaiting maintainer merge. Merged-head-gate
  UNKNOWN variant (coherence #124) still open: needs a follow-up bean.

## Resolution

Delivered via [PR #608](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/608) and merged into `main`
(`1f76813b`, 2026-12-05T15:11:29Z, same sweep as #610; main head `aac09d5f` MAIN GREEN).

- **Key Architectural Deliverables**: mergeability reads carry `pr_state`; a MERGED PR is terminal success in the
  end-of-flow sync (one probe, `merged=True`, no UNKNOWN re-probes); Stage 5 reads the PR state before publishing and,
  for a merged PR, pushes only `/calibrated`, never re-creates the deleted execution branch, skips the final-head CI
  check with a recorded reason and records `pr_merged`/`calibration_follow_up` as a SUCCESS finish.
- **Verification & Tests**: hermetic tests for the merged gh view, merged end-of-flow sync, merged publish path and the
  unchanged OPEN/failed-read paths; PR CI green (18 jobs). `pr_readiness.py --record`: READY, head `cf0a9f75`,
  consensus=ok, calibration=ok, pipeline=ok.
- **Holon Flow Traversal**: all 5 stages completed (review approved at iteration 2, Stage 5 calibrated EV 39.70
  predicted vs 57.64 actual).
- Both acceptance criteria met. The merged-head-gate "CI on merged head is unknown" refusal (coherence #124) is out of
  scope here and is covered by bean 0739 slice 2. No BATCH READY row was recorded for the #608+#610 sweep (the batch
  check was aborted when both merged).

## Problem

Flow `hac-batch-stage4-pushes` (PR #573, 2026-12-04): the maintainer merged the PR at 05:19:13Z while Stage 5 waited on
merged-head CI. Stage 5 did not check the PR state: it calibrated, then `publish_calibration` pushed the execution
branch `.../E-1796354834-CLA-CO5.5/_` (deleted by the merge) back to origin at `d8476d77`, along with `/calibrated`.
Final-head CI read "pull request head lagged the pushed head", and the flow then failed with "PR mergeability unresolved
(UNKNOWN/UNKNOWN) after 3 probes" instead of finishing cleanly as a merged PR. The calibration report and reconciliation
row are only on `/calibrated`, not on main.

### Audit evidence, 2026-12-05T11:53:09Z (repeat)

Coherence #124 (`coh-split-ab-test-command`) was merged at 11:47:04Z, 14 s after its Stage 5 started (11:46:50Z). Stage
5 carried the approval to the merge head, then refused at 11:50:13Z: "CI on merged head 39747cf is unknown (no check run
on the head could be read); nothing was calibrated or pushed" (`todo/flow-coh-split-ab-test-command.log` lines 179-203).
The PR merged without its calibration report; a follow-up PR or a hand-run calibrate is now needed, as with #578 for
#573.

### Evidence, 2026-12-05T11:54:47Z (repeat, benign variant)

Coherence #125 (`coh-split-agents-command`) was merged at 11:52:50Z after its calibration report was already pushed into
the PR (report on main at `cff1cd0`). Stage 5 then finished (11:53:17Z), but the end-of-flow sync probed mergeability
three times, read UNKNOWN/UNKNOWN for the merged PR and exited 1 ("PR mergeability unresolved after 3 probes"); the
wrapper state file says `failed` with `pr_number: null`. A MERGED PR should end the sync as a clean finish.

## Acceptance Criteria

- [x] Stage 5 checks the PR state before publishing; a merged PR pushes only `/calibrated` (never re-creates the merged
      head branch) and records the flow as a clean merged finish with a calibration-only follow-up note.
- [x] Mergeability probing treats a MERGED PR as terminal success, not UNKNOWN.

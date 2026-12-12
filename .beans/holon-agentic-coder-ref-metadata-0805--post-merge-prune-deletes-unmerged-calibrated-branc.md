---
# holon-agentic-coder-ref-metadata-0805
title: "post_merge_prune deletes unmerged calibrated branches when a PR merges mid-Stage 5"
status: completed
type: bug
priority: high
tags:
  - harness
  - post-merge
  - calibration
created_at: 2026-12-07T12:34:22Z
updated_at: 2026-12-07T12:43:30Z
---

## Notes

Found by the 2026-12-07T11:55:38Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T11-55-38Z.md`).

### Evidence

- **`HAC #658` (`0713` s7, `todo/flow-hac-inline-shallow-wrappers-s7.log` lines 279–295):**
  - Maintainer merged `PR #658` at `11:32:04Z` while Stage 5 was polling `Merged-head CI` (`11:22:10Z–11:43:18Z`,
    `21.1m`).
  - At `11:43:39Z–11:43:45Z`, Stage 5 generated
    `plans/I-1796639277-hac-inline-shallow-wrappers-s7/P-1796639305-ANA-G4N_calibration.md`, detected
    `pr_state == "MERGED"`, pushed
    `I-1796639277-hac-inline-shallow-wrappers-s7/P-1796639305-ANA-G4N/E-1796639555-ANA-G4N/calibrated`, and logged:
    `Stage 5: PR #658 was merged before calibration was published; the report is on '.../calibrated' only and needs a calibration-only follow-up PR to reach main.`
- **`post_merge_prune.py` deleted the unmerged `/calibrated` branch
  (`.agents/scripts/post_merge_prune.py:137-147,203-206`):**
  - `gather_intents()` sweeps every local and remote branch starting with `intent.prefix` (`I-1796639277-.../`)
    regardless of whether `.../calibrated` holds commits not yet merged into `origin/main`.
  - After post-merge prune ran (`06288fb`), `origin/.../calibrated` is `NONE` on GitHub and no `P-1796639305`
    calibration file reached `origin/main`, destroying the stranded calibration report before
    `holon calibrate-follow-up` could open a follow-up PR.

### Proposed Change

1. In `.agents/scripts/post_merge_prune.py`, when pruning a merged (non-superseded) intent, inspect any matching
   `.../calibrated` branch (local or `origin/`) for commits not reachable from `origin/main` (e.g.,
   `git rev-list --count origin/main..<calibrated>` > 0 or `P-*_calibration.md` missing from `origin/main`).
2. When an unmerged `.../calibrated` branch exists, preserve it (exclude it from `delete_local_branches` /
   `delete_origin_branches` unless an explicit override flag is passed) and print a clear warning naming the preserved
   `/calibrated` branch and `holon calibrate-follow-up` action.
3. Add hermetic unit tests in `tests/test_post_merge_prune.py` covering a merged PR with an unmerged `/calibrated`
   commit vs an already-merged `/calibrated` branch.

### Expected Gain & Cost

- Prevents `post-pr-merge` from silently deleting stranded Stage 5 calibration reports and ledger updates when a PR
  merges while Stage 5 is still polling.
- Cost: small bounded check in `.agents/scripts/post_merge_prune.py` + tests in `tests/test_post_merge_prune.py`.

## Acceptance

- `post_merge_prune.py` preserves local and remote `.../calibrated` branches that contain commits ahead of `origin/main`
  (printing the preserved branch for follow-up) while still deleting `/calibrated` when its calibration commit is
  already on `origin/main` or the intent is a superseded earlier attempt.
- `uv run pytest tests/test_post_merge_prune.py` passes with hermetic regression tests for both unmerged and
  already-merged `/calibrated` branches.

## Resolution

- Fixed `.agents/scripts/post_merge_prune.py`:
  - Added `_resolve_ref()`, `_has_missing_calibration()`, and `unmerged_calibrated_branches()` to preserve local/remote
    `.../calibrated` branches when they are ahead of `origin/main` and carry any `plans/.../*_calibration.md` report not
    present on `origin/main`, printing `PRESERVED CALIBRATED: ...` while pruning all other branches/worktrees (with
    `--force-delete-calibrated` override, and continuing to back up and prune superseded earlier attempts and
    squash-merged intents whose calibration report already exists on `main`).
- Added hermetic regression tests in `tests/test_post_merge_prune.py` covering unmerged `/calibrated` preservation,
  squash-merged `/calibrated` deletion, and superseded attempt `/calibrated` pruning
  (`uv run pytest tests/test_post_merge_prune.py`: 21 passed).

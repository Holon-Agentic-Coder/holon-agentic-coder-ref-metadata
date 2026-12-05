---
# holon-agentic-coder-ref-metadata-0730
title: "post-merge branch pruning runs through a fail-closed script"
status: in-progress
type: bug
priority: high
tags:
  - harness
created_at: 2026-12-05T10:21:14Z
updated_at: 2026-12-05T10:21:20Z
---

## Notes

CF-0119. The post-pr-merge run for the HAC wave #518-#548 (harness commit c0d966d) skipped Step 4a, so the merged
intents' `I-<ts>-<slug>/` branches stayed local and on origin until a manual clean-workspace on 2026-12-05 deleted 41
remote and 54 local branches. Step 4a was prose run by hand with nothing verifying it.

Fix: `.agents/scripts/post_merge_prune.py --repo <path> --pr N [--pr M ...] [--dry-run]` derives each merged/closed PR's
intent prefix from its head ref, refuses intents held by a live run lock, a live flow process or a parked/active
checkpoint (or an open PR for earlier attempts), removes the intent's worktrees and `flow-<slug>`, deletes its local and
origin branches, bundles then deletes earlier attempts of the same slug, runs `fetch --prune` and re-lists refs; any
remaining branch of a merged intent exits non-zero. Step 4a of the post-pr-merge skill calls it and its non-zero exit
blocks reporting the post-merge complete. Invariant `post-merge-branches-pruned`.

## Resolution

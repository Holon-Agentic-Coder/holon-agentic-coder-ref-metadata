---
# holon-agentic-coder-ref-metadata-0860
title:
  "Flow wrapper reuses a refused launch's flow worktree at its old base, so the overlap check sees main's newer commits
  as another flow's changes"
status: completed
type: task
priority: normal
created_at: 2026-12-09T05:58:29Z
updated_at: 2026-12-13T14:37:25Z
---

## Notes

2026-12-09: beans 0846 and 0826 were refused at preflight (image mismatch) at 05:01Z, leaving flow worktrees
flow-hac-md-gate-no-floating-npx and flow-hac-ratchets-config-schema-pin at bd506a63 with no commits. After main moved
to 9011e896 and the images were rebuilt, the relaunch at 05:57Z reused those worktrees and the wrapper refused with "the
intent scope overlaps ... flow hac-tests-npm-offline (diff vs origin/main)", listing files and whole-tree ratchet paths
that neither intent names (the 0856 worktree at 9011e896 has an empty diff against origin/main). The coordinator removed
the stale worktree and its local branch (no commits) and relaunched.

## Acceptance

- [x] A flow worktree with no commits beyond its base is fast-forwarded (or recreated) to current origin/main before the
      overlap check on a fresh launch.
- [x] The overlap check never attributes main's own commits to another local flow; a test covers a stale-base worktree.

## Resolution

Added `.agents/skills/holon_flow/scripts/flow_worktree.py` (`refresh_stale_flow_worktree`, `clean_slug`) and wired it
into `run_holon_flow.py` ahead of `launch_refusal` on fresh launches (`not resuming`). When an existing `flow-<slug>`
worktree has a clean working tree and no commits beyond `origin/<base_branch>`, `refresh_stale_flow_worktree` fetches
`origin <base_branch>` and fast-forwards the stale worktree to current `origin/<base_branch>` before the overlap check
runs (preserving dirty trees, local commits, and resumed flows). Because `origin/main` is fetched before
`launch_refusal` and `launch_readiness_holders.diff_files` diffs from `merge-base(origin/main, HEAD)`, `main`'s newer
commits are never attributed to a stale-base local flow. Added unit tests in `tests/test_flow_worktree.py`.

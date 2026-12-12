---
# holon-agentic-coder-ref-metadata-0860
title:
  "Flow wrapper reuses a refused launch's flow worktree at its old base, so the overlap check sees main's newer commits
  as another flow's changes"
status: todo
type: task
priority: normal
created_at: 2026-12-09T05:58:29Z
updated_at: 2026-12-09T05:58:29Z
---

## Notes

2026-12-09: beans 0846 and 0826 were refused at preflight (image mismatch) at 05:01Z, leaving flow worktrees
flow-hac-md-gate-no-floating-npx and flow-hac-ratchets-config-schema-pin at bd506a63 with no commits. After main moved
to 9011e896 and the images were rebuilt, the relaunch at 05:57Z reused those worktrees and the wrapper refused with "the
intent scope overlaps ... flow hac-tests-npm-offline (diff vs origin/main)", listing files and whole-tree ratchet paths
that neither intent names (the 0856 worktree at 9011e896 has an empty diff against origin/main). The coordinator removed
the stale worktree and its local branch (no commits) and relaunched.

## Acceptance

- [ ] A flow worktree with no commits beyond its base is fast-forwarded (or recreated) to current origin/main before the
      overlap check on a fresh launch.
- [ ] The overlap check never attributes main's own commits to another local flow; a test covers a stale-base worktree.

## Resolution

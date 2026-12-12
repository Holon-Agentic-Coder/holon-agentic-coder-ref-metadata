---
# holon-agentic-coder-ref-metadata-0777
title:
  "Stage 4 review loop never merges a moved base into the PR branch, so failures that only appear on the GitHub merge
  ref are unreproducible for the resolver"
status: todo
type: task
priority: normal
created_at: 2026-12-05T14:59:15Z
updated_at: 2026-12-05T14:59:22Z
---

## Notes

Seen on holon-coherence PR #135 (flow coh-exit-boundary-ret-typing-v2, review loop at iteration 13). The PR adds
`tests/test_sys_exit_ratchet.py`; main later gained `src/holon_coherence/benchmark/__main__.py`
(`raise SystemExit(main())`) from #132. GitHub CI runs on the merge ref (PR head + main), so the ratchet fails there,
but the PR branch itself never contains main's new file: the resolver runs the test on the branch, it passes, and each
iteration re-runs the ensemble on a failure that cannot be reproduced locally. The PR stays MERGEABLE (no textual
conflict), so the in-flow conflict resolver (bean 0376) never fires. Unblocked by hand: `origin/main` merged into the
branch from a throwaway worktree.

## Acceptance

- At the start of each Stage 4 iteration (or whenever a CI failure is seen), the engine fetches the PR base and, when
  the base has moved past the branch's merge-base, merges it into the PR branch (merge, never rebase) before the
  resolver runs, so local tests see the same tree as the GitHub merge ref.
- A test reproduces the case: a clean, non-conflicting base move that breaks a PR test; the resolver's local run fails
  the same way CI does.

## Resolution

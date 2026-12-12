---
# holon-agentic-coder-ref-metadata-0944
title: "Metadata repo checks out harness branches directly at the repository root instead of nested apps/ worktrees"
status: in-progress
type: task
priority: normal
created_at: 2026-12-12T12:55:56Z
updated_at: 2026-12-12T12:55:56Z
---

## Notes

Maintainer directive (2026-12-12): nested `apps/holon-agentic-coder-ref-metadata/{branch-dir}` worktrees confused the
session; harness branches of this metadata repository are checked out directly in the repository root.

- 2026-12-12T12:55:43Z: Instructions updated from the workspace-cleanup session; root checkout moved to
  docs/harness-20261212
- 2026-12-12T12:55:56Z: Instructions updated from the workspace-cleanup session; root checkout moved to
  docs/harness-20261212

## Acceptance

- `.agents/worktrees-and-git.md` states the metadata repo checks out harness branches at the root and the nested `apps/`
  worktree layout is retired
- the `AGENTS.md` one-worktree-per-agent hard rule carries the same statement
- no live reference to the nested `apps/holon-agentic-coder-ref-metadata/` worktree layout remains in the instructions

## Resolution

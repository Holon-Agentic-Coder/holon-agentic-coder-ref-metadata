---
# holon-agentic-coder-ref-metadata-0657
title: "Audit brief contradicts main-worktree rule: audit doc says measure apps/*/main, preamble forbids it"
status: todo
type: task
priority: normal
created_at: 2026-12-01T07:37:20Z
updated_at: 2026-12-01T07:37:20Z
---

## Notes

## Resolution

## Problem

`.agents/self-improvement-audit.md` tells the audit to measure source quality "read-only against `apps/*/main`", while
the standing git-safety preamble in `.agents/subagents.md` says "never check out, edit, build or measure in a `main`
worktree". The 2026-12-01 session-start audit followed the audit doc: it ran `git pull --ff-only` in
`apps/holon-agentic-coder/main` (a no-op) and the read-only metrics script in both `main` worktrees, and reported the
deviation itself.

## Proposed fix

Pick one rule. Either the audit measures a detached throwaway worktree at `origin/main` (keeps the preamble absolute),
or the preamble carves out read-only measurement with no git writes. Update both files to agree, and add a check that
the audit doc does not instruct work in `apps/*/main`.

---
# holon-agentic-coder-ref-metadata-0657
title: "Audit brief contradicts main-worktree rule: audit doc says measure apps/*/main, preamble forbids it"
status: completed
type: task
priority: normal
created_at: 2026-12-01T07:37:20Z
updated_at: 2026-12-02T23:06:36Z
---

## Notes

## Resolution

Resolved by keeping the standing git-safety preamble in `.agents/subagents.md` absolute (`main` worktrees are never
checked out, edited, built, or measured in). Updated `.agents/self-improvement-audit.md` to delegate codebase and
operational measurement to the standalone `ecosystem-audit` skill (`.agents/skills/ecosystem_audit/SKILL.md`), which
runs read-only measurements inside throwaway detached worktrees at `origin/main` and cleans them up in `finally`. Added
a regression check in
`tests/test_ecosystem_audit.py::test_self_improvement_audit_uses_ecosystem_audit_and_never_instructs_main_worktree`
asserting `.agents/self-improvement-audit.md` never instructs measuring inside `apps/*/main`.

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

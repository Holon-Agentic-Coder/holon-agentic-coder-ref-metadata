---
# holon-agentic-coder-ref-metadata-0642
title: "check_beans flags every bean after a harness squash merge as created over 24h before its commit"
status: completed
type: task
priority: normal
created_at: 2026-11-30T23:24:08Z
updated_at: 2026-11-30T23:24:25Z
---

## Evidence

check_beans.py reported 115 "created_at ... is over 24h before the commit that wrote it (2026-11-28T10:03:32Z)"
problems; that commit is the squash merge 0507140 of PR #63, the first commit containing every branch bean.

## Fix

timestamps.commit_times also returns the paths first introduced by a commit reachable from origin/main; line_times_for
drops the introducing-commit anchor for them, so the 24h rule applies only to beans introduced in unmerged commits.
Future, malformed, misordered and after-commit checks are unchanged. Without origin/main every bean keeps the rule.

## Acceptance

- check_beans.py exits 0 on the harness branch.
- Regression tests in tests/test_check_beans.py cover merged, unmerged and no-origin cases.

## Resolution

Fixed in timestamps.py and check_beans.py with tests; all test-hygiene.yml commands pass.

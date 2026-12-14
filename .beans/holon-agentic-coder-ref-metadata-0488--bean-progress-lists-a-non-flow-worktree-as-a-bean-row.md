---
# holon-agentic-coder-ref-metadata-0488
title: "bean-progress lists a non-flow worktree as a bean row"
status: completed
type: bug
priority: low
tags:
  - harness
  - bean-progress
created_at: 2026-11-26T06:20:00Z
updated_at: 2026-12-13T17:13:09Z
---

## Problem

On 2026-11-26 `bean_progress.py` showed a row `— | HAC | audit test suite | Not started` for the temporary read-only
worktree `apps/holon-agentic-coder/audit-test-suite` (a detached checkout made by an audit subagent, not a flow). The
row has no bean id and its "last activity" is the newest commit on `main`.

## Fix

Only treat `flow-*` worktrees (or worktrees with a flow checkpoint) as in-flight flows; ignore other worktrees.

## Notes

- 2026-12-13T17:13:09Z: Completed: verified non-flow worktree filtering in bean_progress_worktrees.py and added
  end-to-end test covering audit-test-suite and proto-demo.

## Resolution

- Verified `_scan_worktree_entry` in `.agents/skills/bean_progress/scripts/bean_progress_worktrees.py` already ignores
  any directory not starting with `flow-` and lacking a `.holon/flow/checkpoint-*.json` file.
- Extended `tests/test_bean_progress_flows_merge.py::TestMultiRowFlows::test_non_flow_worktree_is_ignored` to assert
  `audit-test-suite`, `audit-tmp`, and `proto-demo` are ignored end-to-end by `collect_progress`.

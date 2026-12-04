---
# holon-agentic-coder-ref-metadata-0720
title: "Planner-committed plan markdown fails CI prettier and the resolver cannot fix plans/, stalling Stage 4"
status: todo
type: task
priority: normal
created_at: 2026-12-04T07:43:24Z
updated_at: 2026-12-04T07:43:24Z
---

## Notes

## Resolution

## Problem

Flow `hac-planner-scope-expansion` (PR #586, claude-opus-5-5): the hygiene job failed lint-md on the flow's own
`plans/I-1796365603-hac-planner-scope-expansion/P-1796365634-CLA-CO5.5.md` (lines with nested backtick spans such as
``- `{path}` — {reason}`` needed a reflow by prettier@3.10.2). The Stage 4 resolver left FIND-CI-001 open twice with
"requires out-of-touch-set edit: plans/...", so the loop kept re-reviewing an otherwise approved PR (3/3 approvals at
iterations 2 and 3). The driver formatted the plan by hand (commit 3c08ac00c) under the standing generated-artifact
approval.

## Acceptance Criteria

- [ ] The planner's committed plan markdown passes `prettier --check` at the CI prettier version (format to a fixed
      point before commit), with a test on a plan containing nested backtick spans.
- [ ] The Stage 4 resolver may format the flow's own `plans/` and `executions/` markdown even though they are outside
      the touch set, so a lint-md failure on them never stalls the loop.

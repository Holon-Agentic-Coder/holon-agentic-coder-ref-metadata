---
# holon-agentic-coder-ref-metadata-0729
title: "clean-workspace todo/ cleanup deletes live-flow intents and logs; stale run locks never pruned"
status: todo
type: bug
priority: normal
tags:
  - self-improvement
created_at: 2026-12-05T10:19:24Z
updated_at: 2026-12-05T10:19:24Z
---

## Notes

- Observed: the `clean-workspace` skill's `todo/` cleanup dry run (2026-12-05, about 10:18Z) would delete 840 files in
  `todo/`, including intents and logs of running flows (for example `intent-coverage-0727.json` and
  `flow-hac-reviewers-skip-ci-wait.log`).
- The guards added under bean 0519 (`clean_todo_files()` in `.agents/skills/clean_workspace/scripts/clean_workspace.py`)
  do not cover these names: intent files whose name does not map to a checkpoint slug and `flow-*.log` logs of live
  flows are still selected for deletion.
- Hundreds of stale `holon-flow-run-*.lock` files accumulate in the `holon-agentic-coder` and `holon-coherence` `.git/`
  directories; nothing prunes them.

## Fix

- `todo/` cleanup excludes any file referenced by a live or parked flow checkpoint (`.holon/flow/checkpoint-*.json`), a
  held `holon-flow-run-*.lock`, or the command line of a running process, and any file modified recently (a configurable
  recency window).
- Stale `holon-flow-run-*.lock` files in each target repository's `.git/` are pruned only when a non-blocking `flock`
  succeeds and no `ps` runner names that slug.

## Acceptance

- A test proves that intents and logs of an active flow (checkpoint, held lock or running process) and recently modified
  files survive the `todo/` cleanup.
- A test proves stale run locks are pruned only when no process holds them, and a held lock is left in place.

## Resolution

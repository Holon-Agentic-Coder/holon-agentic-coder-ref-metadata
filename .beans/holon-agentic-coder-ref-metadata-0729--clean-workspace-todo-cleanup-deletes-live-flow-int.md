---
# holon-agentic-coder-ref-metadata-0729
title: "clean-workspace todo/ cleanup deletes live-flow intents and logs; stale run locks never pruned"
status: completed
type: bug
priority: normal
tags:
  - self-improvement
created_at: 2026-12-05T10:19:24Z
updated_at: 2026-12-05T10:24:24Z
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

- Cause confirmed by the dry run: the 0519 guard in `clean_todo_files()` was applied only to `intent-*` names, so every
  `flow-<slug>.log` of a live flow went straight to deletion; and an intent's slug was derived from its own filename
  only, so bean side files such as `intent-coverage-0727.json` never matched the live `intent-0727-<slug>.json` flow.
- Fix: every transient `todo/` file now passes `_is_protected_todo_file()`, which spares files modified within
  `--todo-recent-hours` (default 24), names a live/parked checkpoint or held lock records, the slug of an active/parked
  checkpoint, held lock or `ps` runner (`flow-`/`intent-` prefixes stripped), the bean id of a live flow (from
  `--bean`/`intent-NNNN-` in a runner command or a protected intent), or a name a process command line holds.
- New `prune_stale_run_locks()` (full and `--git-only` runs) unlinks `apps/*/.git/holon-flow-run-*.lock` only under a
  non-blocking exclusive `flock` on the same inode and when no `ps` runner names its slug.
- Dry run after the fix: live-flow files no longer listed (840 to 819 candidates); lock dry run marks 299 of 307 locks
  prunable and keeps the 8 held by running flows.
- Tests: six new cases in `tests/test_clean_workspace.py` (failed before, pass after); full `uv run pytest` 554 passed.

---
# holon-agentic-coder-ref-metadata-0952
title: "Run merge-queue watcher and full post-pr-merge lifecycle as a 0-LLM host daemon"
status: todo
type: task
priority: high
tags:
  - harness
  - self-improvement
  - post-merge
  - tokens
created_at: 2026-12-13T22:34:54Z
updated_at: 2026-12-13T22:35:36Z
---

## Notes

Requested by the maintainer (2026-12-13) after session transcript measurement showed `merge-queue-watcher` LLM subagents
consumed `3.10M` uncached input + `43.25M` cache reads across `661` turns (plus `897.7k` uncached in / `13.24M` cache
reads for `post-merge` LLM subagents) just to poll `merge_queue_watcher.py` every 4 minutes and run a deterministic
sequence of CLI scripts.

The entire post-merge lifecycle (`sync_main.py`, `main_ci_check.py`, `check_required_checks.py`, `check_ty_pins.py`,
`install_holon.py`, `intent_coverage.py --check-closure`, `stamp.py`, `post_merge_prune.py`, `clean_workspace.py`,
`prioritise_beans.py`, `harness_commit.py`) is deterministic and requires zero LLM reasoning.

HAC home: `apps/sandbox-executor/src/sandbox_executor/cli/commands/` (companion to bean `0946` `holon watch-merges`).

## Acceptance

- [ ] `.agents/scripts/merge_queue_watcher.py --apply` runs as a standalone 0-LLM host daemon (or webhook-driven
      process) polling both target repositories without spawning an LLM watcher subagent.
- [ ] On detecting newly merged PRs, `--apply` executes `sync_main.py`, `main_ci_check.py`, `check_required_checks.py`,
      `check_ty_pins.py`, single-flight `install_holon.py` / `install_coherence.py`, deterministic bean note/closure
      (closing only when `intent_coverage.py --check-closure` exits 0), `post_merge_prune.py --no-sweep`,
      `prioritise_beans.py`, and `harness_commit.py`.
- [ ] When `main_ci_check.py` reports `MAIN RED` or closure cannot be proven mechanically, the daemon records the
      finding/note and alerts cleanly without guessing or closing the bean.
- [ ] Unit tests under `uv run pytest` cover the full deterministic `--apply` pipeline, multi-slice bean preservation,
      and failure handling.
- [ ] Code is self-explaining: no docstrings and no comments except `# why:`.

## Resolution

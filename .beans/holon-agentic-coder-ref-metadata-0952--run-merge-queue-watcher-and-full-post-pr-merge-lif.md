---
# holon-agentic-coder-ref-metadata-0952
title: "Run merge-queue watcher and full post-pr-merge lifecycle as a 0-LLM host daemon"
status: completed
type: task
priority: high
tags:
  - harness
  - self-improvement
  - post-merge
  - tokens
created_at: 2026-12-13T22:34:54Z
updated_at: 2026-12-13T22:47:58Z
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

- [x] `.agents/scripts/merge_queue_watcher.py --apply` runs as a standalone 0-LLM host daemon (or webhook-driven
      process) polling both target repositories without spawning an LLM watcher subagent.
- [x] On detecting newly merged PRs, `--apply` executes `sync_main.py`, `main_ci_check.py`, `check_required_checks.py`,
      `check_ty_pins.py`, single-flight `install_holon.py` / `install_coherence.py`, deterministic bean note/closure
      (closing only when `intent_coverage.py --check-closure` exits 0), `post_merge_prune.py --no-sweep`,
      `prioritise_beans.py`, and `harness_commit.py`.
- [x] When `main_ci_check.py` reports `MAIN RED` or closure cannot be proven mechanically, the daemon records the
      finding/note and alerts cleanly without guessing or closing the bean.
- [x] Unit tests under `uv run pytest` cover the full deterministic `--apply` pipeline, multi-slice bean preservation,
      and failure handling.
- [x] Code is self-explaining: no docstrings and no comments except `# why:`.

## Resolution

- Added `.agents/scripts/merge_queue_post_merge.py` (293L) and wired it into
  `.agents/scripts/merge_queue_watcher.py --apply` (with `RepoApplyResult` extended compatibly in
  `.agents/scripts/merge_queue_watcher_post.py`).
- Executed deterministic 0-LLM pipeline per merged batch: `sync_main.py`, `main_ci_check.py`,
  `check_required_checks.py`, `check_ty_pins.py`, single-flight `install_holon.py` / `install_coherence.py`,
  `intent_coverage.py --check-closure` + `stamp.py` note/closure, `post_merge_prune.py --no-sweep`,
  `prioritise_beans.py`, and `harness_commit.py`.
- Preserved fail-closed behaviour on `MAIN RED`, `sync_main` failures, unticked acceptance items, and unproven coverage
  (`intent_coverage.py` exit != 0), recording clock-read bean notes and surfacing `ALERT:` lines in the watcher report.
- Verified with `uv run pytest tests/test_merge_queue_watcher.py tests/test_merge_queue_post_merge.py` (17 passed),
  `uv run ty check --error-on-warning` and `uv run ruff check` / `format --check` on touched files,
  `check_code_shape.py`, and `check_self_explaining.py`.

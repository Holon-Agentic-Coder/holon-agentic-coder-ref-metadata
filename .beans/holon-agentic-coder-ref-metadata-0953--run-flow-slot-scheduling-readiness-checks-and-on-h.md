---
# holon-agentic-coder-ref-metadata-0953
title: "Run flow slot scheduling, readiness checks, and on-hold/ready comments in 0-LLM slot_keeper daemon"
status: completed
type: task
priority: high
tags:
  - harness
  - self-improvement
  - scheduling
  - tokens
created_at: 2026-12-13T22:34:54Z
updated_at: 2026-12-13T22:47:58Z
---

## Notes

Requested by the maintainer (2026-12-13) after session transcript measurement showed `2.74M` uncached input + `104.93M`
cache reads on the `gemini-4-neon-high` coordinator (377 turns, ~446k cached tokens per timer wakeup) plus `1.73M`
uncached input across 11 `flash_lite` flow-driver subagents and `202.0k` for batch readiness — all spent watching
detached `run_holon_flow.py` processes, running `pr_readiness.py`, posting on-hold/ready comments, and launching the
next queued intent.

HAC home: `apps/sandbox-executor/src/sandbox_executor/flow/launcher/`.

## Acceptance

- [x] `.agents/scripts/slot_keeper.py` runs as a standalone 0-LLM host daemon (supporting configurable `--cap`, e.g. `3`
      local / `8` hosted) that launches detached `run_holon_flow.py` flows from `todo/slot-queue.json` whenever a
      disjoint slot is free.
- [x] On each flow exit, `slot_keeper.py` deterministically runs `pr_readiness.py --record` and
      `pr_readiness.py --all-ready` (on success), or reverts a halted PR to draft and posts an on-hold comment (on
      halt), updates bean notes via `stamp.py`, and immediately backfills the freed slot.
- [x] Ready PRs that had an earlier on-hold comment receive the superseding "Ready to merge" comment naming the head SHA
      automatically.
- [x] Unit tests under `uv run pytest` cover slot refill, readiness certification, halt-to-draft + on-hold comment, and
      superseding ready comment without invoking an LLM.
- [x] Code is self-explaining: no docstrings and no comments except `# why:`.

## Resolution

- Added `.agents/scripts/slot_keeper_lifecycle.py` (288L) and wired `process_exited_flows(environment)` into
  `.agents/scripts/slot_keeper.py` (`pass_once`), with optional `run_command` hook on `Environment` in
  `.agents/scripts/slot_keeper_queue.py`.
- On successful flow exit (`completed` / `exit_code == 0`), deterministically runs `pr_readiness.py --record --json` +
  `pr_readiness.py --all-ready`, stamps a bean note via `stamp.py`, posts the superseding
  `"Ready to merge: ... on head <sha>. This supersedes the earlier on-hold comment."` when an earlier uncleared on-hold
  comment exists, and refills freed slots up to `--cap`.
- On halted flow exit with an open PR, reverts to draft (`gh pr ready --undo`), posts the on-hold comment, stamps a bean
  note via `stamp.py`, marks `lifecycle_handled_at` idempotently in `.subagent/flow_*_state.json`, and immediately
  backfills from `todo/slot-queue.json`.
- Verified with `uv run pytest tests/test_slot_keeper.py tests/test_slot_keeper_lifecycle.py` (39 passed),
  `uv run ty check --error-on-warning` and `uv run ruff check` / `format --check` on touched files,
  `check_code_shape.py`, and `check_self_explaining.py`.

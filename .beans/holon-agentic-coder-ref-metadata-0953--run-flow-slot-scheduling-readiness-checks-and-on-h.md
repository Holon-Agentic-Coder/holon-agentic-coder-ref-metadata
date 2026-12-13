---
# holon-agentic-coder-ref-metadata-0953
title: "Run flow slot scheduling, readiness checks, and on-hold/ready comments in 0-LLM slot_keeper daemon"
status: todo
type: task
priority: high
tags:
  - harness
  - self-improvement
  - scheduling
  - tokens
created_at: 2026-12-13T22:34:54Z
updated_at: 2026-12-13T22:35:36Z
---

## Notes

Requested by the maintainer (2026-12-13) after session transcript measurement showed `2.74M` uncached input + `104.93M`
cache reads on the `gemini-4-neon-high` coordinator (377 turns, ~446k cached tokens per timer wakeup) plus `1.73M`
uncached input across 11 `flash_lite` flow-driver subagents and `202.0k` for batch readiness — all spent watching
detached `run_holon_flow.py` processes, running `pr_readiness.py`, posting on-hold/ready comments, and launching the
next queued intent.

HAC home: `apps/sandbox-executor/src/sandbox_executor/flow/launcher/`.

## Acceptance

- [ ] `.agents/scripts/slot_keeper.py` runs as a standalone 0-LLM host daemon (supporting configurable `--cap`, e.g. `3`
      local / `8` hosted) that launches detached `run_holon_flow.py` flows from `todo/slot-queue.json` whenever a
      disjoint slot is free.
- [ ] On each flow exit, `slot_keeper.py` deterministically runs `pr_readiness.py --record` and
      `pr_readiness.py --all-ready` (on success), or reverts a halted PR to draft and posts an on-hold comment (on
      halt), updates bean notes via `stamp.py`, and immediately backfills the freed slot.
- [ ] Ready PRs that had an earlier on-hold comment receive the superseding "Ready to merge" comment naming the head SHA
      automatically.
- [ ] Unit tests under `uv run pytest` cover slot refill, readiness certification, halt-to-draft + on-hold comment, and
      superseding ready comment without invoking an LLM.
- [ ] Code is self-explaining: no docstrings and no comments except `# why:`.

## Resolution

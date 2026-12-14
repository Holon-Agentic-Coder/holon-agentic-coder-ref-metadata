---
# holon-agentic-coder-ref-metadata-0388
title: "Bean progress shows a stale 'Halted' stage while a role is live, and the triage narrative goes stale"
status: completed
type: bug
priority: normal
tags:
  - harness
  - bean-progress
  - prioritise-beans
created_at: 2026-11-23T12:40:00Z
updated_at: 2026-12-13T16:03:03Z
---

## Problem

Two harness reporting defects seen on 2026-11-23:

1. **bean_progress Stage column.** While a review round was running, the Stage cell still read "Stage 4 (Halted iter N)"
   from the last checkpoint (Bean 0191, 0367, 0378 rows), although the script's own Last Activity cell said "now: review
   iter N+1 running". The maintainer was told "halted" for flows that were live.
2. **Triage narrative.** `prioritise_beans.py` keeps hand-written narrative strings (Executive Summary, per-bean notes).
   After a day of merges the matrix said HAC PRs #243, #244 and #245 were open and recommended Bean 0333 as "ready now"
   after it had merged (PR #258). The counts are computed; the prose is not.

## Goal

- `bean_progress.py`: when a role container is live for the flow, the Stage cell shows the live stage and iteration (for
  example "Stage 4 (Review iter 3)"); "Halted" appears only when nothing is running.
- `prioritise_beans.py`: statements about open PRs, the current `main` commit and "ready now" recommendations are
  derived from `gh` and the bean files at generation time, or the script fails when a hand-written note names a PR or
  bean whose state no longer matches. No recommendation ever names a completed bean.
- Harness-only change.

## Resolution

Delivered in the harness:

- `bean_progress` (`.agents/skills/bean_progress/scripts/bean_progress_processes.py`, `bean_progress_stages.py`):
  detects live container roles even when `HOLON_ROLE` is routed through `--env-file` (or via `--name`, `--iteration`,
  `--resolve`, `holon/orchestrator`), displays the live stage (`Stage 4 (Review iter N)`, `Stage 4 (Resolve iter N)`,
  `Stage 3 (Executing)`, `Stage 2 (Plan)`, `Stage 1 (Intent)`), and suppresses `Halted` whenever
  `live.kind == "running"`.
- `prioritise_beans` (`.agents/skills/prioritise_beans/scripts/prioritise_beans_live.py`,
  `prioritise_beans_document.py`, `prioritise_beans.py`, `prioritise_beans_narrative.json`): derives current `main`
  commits, live open PRs via `gh`, and `## Recommended Next Execution Sequence` directly from `.beans/` and `gh` at
  generation time; clears stale 2026-12-07 narrative/recommendations; validates against completed/scrapped bean or stale
  active-PR references and clears stale override PR claims.
- Verified with `uv run pytest tests/test_bean_progress*.py tests/test_prioritise_beans.py` (`73` passed).

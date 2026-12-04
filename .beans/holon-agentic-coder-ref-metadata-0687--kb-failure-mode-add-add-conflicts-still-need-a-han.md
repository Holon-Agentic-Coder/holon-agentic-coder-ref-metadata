---
# holon-agentic-coder-ref-metadata-0687
title: "KB failure-mode add/add conflicts still need a hand pass: resolve_known.py skips kb/failure_modes"
status: todo
type: bug
priority: normal
created_at: 2026-12-03T16:18:09Z
updated_at: 2026-12-04T02:53:39Z
tags:
  - flow
  - knowledge-base
  - merge-conflicts
  - holon-agentic-coder
---

## Problem

On 2026-12-03 four open flow PRs in holon-agentic-coder (#510, #512, #514, #515) all went `CONFLICTING` after #504
merged, and each needed a subagent conflict pass, a push and a fresh CI cycle. The only conflicted file in every one was
`holon-knowledge/kb/failure_modes/KB-failure-34da5cc5f2b1c0b9.json`, an add/add where the sole difference was
`payload.stages`: branch `["stage_3"]`, main `["stage_3","stage_4"]`. Every resolver reported that the resolve-conflict
script (`resolve_known.py`) does not handle individual `kb/failure_modes` entry files, so each settled it by hand by
taking main's superset.

Bean 0517 (completed) proposed a deterministic add/add rule for KB/WB JSON, but failure-mode entries still fall through
it, so one KB promotion on main fans out into N conflict passes across every in-flight flow PR.

## Proposed fix

- Teach `resolve_known.py` the failure-mode add/add rule: same id, union list fields (`stages`, evidence), later
  `updated_ts` wins for scalars; with a test using the exact #510 shape.
- Or stop committing per-flow failure-mode entries in flow PRs (promote on main only), as Bean 0371 did for ledgers.
- Related: Bean 0517, Bean 0506 (KB-failure clutter), Bean 0244.
- **Audit update (`2026-12-03T21:50:23Z`, `holon-agentic-coder@37380da37`):** Across the `#504–#536` wave, `8` PRs
  (`#510`, `#512`, `#514`–`#516`, `#519`, `#521`, `#522`) ran `Merge remote-tracking branch 'origin/main'` after Stage
  4/5, stretching Stage 5 `finalCI` spans to `25.33m–119.75m` (`#510` `119.75m`, `#519` `79.03m`, `#512` `62.37m`).
- **Audit update (`holon-agentic-coder@063d0f67d`, `#518`–`#548` wave):** `2` PRs (`#518`, `#520`) ran post-Stage-5
  `Merge remote-tracking branch 'origin/main'` (`243.20m` and `253.73m` CI spans dominated by `build (macos-latest)`
  runner queue waits), and `5` PRs (`#535`, `#537`, `#539`, `#540`, `#541`) ran `sync: merge target origin/main` at
  Stage 4/5 exit.
- **Audit update (`holon-agentic-coder@693f81789`, `#542`–`#567` wave):** `0` PRs hit post-Stage-5 `Merge origin/main`,
  while **`6` PRs (`#542` twice, `#546`, `#547`, `#549`–`#551`)** ran `sync: merge target origin/main` at Stage 4/5 exit
  (`7` sync commits, `9.1–33.6m` carry-over CI).

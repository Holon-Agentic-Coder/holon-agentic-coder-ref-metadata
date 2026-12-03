---
# holon-agentic-coder-ref-metadata-0687
title: "KB failure-mode add/add conflicts still need a hand pass: resolve_known.py skips kb/failure_modes"
status: todo
type: bug
priority: normal
created_at: 2026-12-03T16:18:09Z
updated_at: 2026-12-03T16:18:37Z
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

---
# holon-agentic-coder-ref-metadata-0666
title: "HAC: audit shallow pass-through wrappers (266 / 7.0%) and add shallow-wrapper ratchet check"
status: in-progress
type: task
priority: normal
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - modularity
  - anti-gaming
created_at: 2026-12-02T23:18:01Z
updated_at: 2026-12-03T02:47:48Z
---

## Problem

Decomposing oversized modules to meet file-line and cyclomatic-complexity caps risks creating thin pass-through wrapper
functions that lower static metrics without reducing cognitive load (Aspects 2 & 11).

## Evidence

- `ecosystem-audit` at `c176d4a3a` (`2026-12-02T23:12:44Z`) detected `266` shallow 1-3 line pass-through wrapper
  functions (`7.0%` of `3,785` functions) across `holon-agentic-coder`.

## Proposed Change

1. Add a ratchet hygiene check over shallow pass-through wrapper count/ratio so automated refactors cannot trade
   complexity/line-budget targets for forwarding boilerplate.
2. Collapse unnecessary shallow pass-through wrappers in top-offending modules where direct calls are cleaner.

## Acceptance Criteria

- A hygiene check ratchets shallow pass-through wrapper ratio so refactors cannot game line/CC budgets via forwarding
  boilerplate.
- Unnecessary pass-through wrappers in top-offending modules are collapsed.
- Tests pass under `uv run pytest`.

## Notes

- Launched `holon flow` with `todo/intent-0666-hac-shallow-wrapper-ratchet.json` (`antigravity-agent` / `gemini-4-neon`)
  targeting `apps/holon-agentic-coder/flow-hac-shallow-wrapper-ratchet`.

## Resolution

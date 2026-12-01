---
# holon-agentic-coder-ref-metadata-0650
title: "Stage 3 writes executions/E-*.md that fails Prettier, halting Stage 4 on CI hygiene"
status: in-progress
type: bug
priority: high
tags:
  - holon-agentic-coder
  - holon-coherence
  - flow
created_at: 2026-12-01T02:25:43Z
updated_at: 2026-12-01T12:43:28Z
---

## Notes

### Evidence

- holon-coherence PR #96 (flow `coherence-bookkeeping-gate`). The CI hygiene job fails `prettier --check` on
  `executions/E-1795835098-ANA-CS5.5M.md`: the Stage 3 executor writes a metrics table with misaligned columns.
- The file is outside the touch set, so the Stage 4 resolver gets no outcome for the hygiene finding and the review loop
  repeats without consensus (four iterations, about 75 min, before diagnosis).
- Sibling of bean 0645 (HAC PR #461), which fixes plan python fences only; this covers the execution artifact.

### Proposed Change

1. Stage 3 runs Prettier on the execution markdown it writes before committing it.
2. And/or the Stage 4 resolver treats the flow's own `executions/` artifacts as formattable bookkeeping, so a Prettier
   failure limited to them is fixed, not halted on.

## Acceptance Criteria

- An execution report with a misaligned metrics table is committed Prettier-clean (test asserts `prettier --check`
  passes on the committed file).
- A Prettier failure limited to the flow's own `executions/` artifacts is handled by the resolver, not raised as a halt
  (test asserts it).
- Regression tests run under `uv run pytest`.

## Resolution

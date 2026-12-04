---
# holon-agentic-coder-ref-metadata-0713
title: "HAC: inline or justify the 260 shallow wrapper functions (6.5%)"
status: todo
type: task
priority: normal
created_at: 2026-12-04T05:24:33Z
updated_at: 2026-12-04T05:24:33Z
---

## Notes

Measured 2026-12-04T05:24:59Z (`docs/ecosystem-audit-report-2026-12-04T05-24-59Z.md`, `holon-agentic-coder@6e62edc5e`):
`shallow_wrappers=260` (6.5% of 4,020 functions), unchanged across the last three audits (baseline 266). No open bean
owns it; it is the largest remaining Aspect 2 (Modularity, 8.2) signal after `files_over_350=18` (0152/0684) and stale
budgets (0537).

## Acceptance

- The audit's shallow-wrapper list is reviewed; wrappers that only forward to one call are inlined, others are kept only
  where they are a public seam (re-export, Protocol adapter, test seam).
- `shallow_wrappers` drops below 3% and a ratchet pins it.
- Sliced per package so each flow stays within module budgets; `uv run pytest` green.

## Resolution

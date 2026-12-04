---
# holon-agentic-coder-ref-metadata-0719
title: "Coherence: split the 7 modules over 400 lines below 350"
status: todo
type: task
priority: normal
created_at: 2026-12-04T07:42:39Z
updated_at: 2026-12-04T07:42:39Z
---

## Notes

The 2026-12-04T05:24:59Z audit: holon-coherence has 16 files > 200L, 10 > 350L and 7 > 400L, holding Modularity at 8.0
(target 9.5).

## Acceptance

- No holon-coherence non-test module exceeds 400 lines; each split module is cohesive and below 350 where natural.
- No behaviour change; `uv run pytest` green; module budgets not raised.

## Resolution

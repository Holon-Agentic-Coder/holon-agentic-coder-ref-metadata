---
# holon-agentic-coder-ref-metadata-0707
title: "Coherence: reduce max cyclomatic complexity below 15 (ab_testing/evaluation.py CC 24)"
status: todo
type: task
priority: normal
created_at: 2026-12-04T05:17:03Z
updated_at: 2026-12-04T05:17:03Z
---

## Notes

The 2026-12-04T02:53:39Z audit reports holon-coherence max CC 24 (`ab_testing/evaluation.py`, 642L), holding coherence
Complexity at 8.0; HAC is at 19 with 0 functions CC >= 20.

## Acceptance

- No holon-coherence function has CC >= 15; `ab_testing/evaluation.py` is below 350 lines or split into cohesive
  modules.
- A ratchet test fails when any function exceeds the new max CC.
- No behaviour change; `uv run pytest` is green.

## Resolution

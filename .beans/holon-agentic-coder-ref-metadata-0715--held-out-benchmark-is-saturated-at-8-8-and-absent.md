---
# holon-agentic-coder-ref-metadata-0715
title: "Held-out benchmark is saturated at 8/8 and absent for coherence; grow it so gains are visible"
status: todo
type: task
priority: normal
created_at: 2026-12-04T05:24:33Z
updated_at: 2026-12-04T05:24:33Z
---

## Notes

Measured 2026-12-04T05:24:59Z (`docs/ecosystem-audit-report-2026-12-04T05-24-59Z.md`): HAC `held_out_benchmark` is now
MEASURED (bean 0683) but `pass_at_1 = 1.0` on only **8/8** tasks; a saturated 8-task set cannot show a capability gain
or a small regression (Goodhart risk). Coherence reports `NOT_MEASURED` because the script looks only for a
`sandbox_executor.benchmark` entrypoint.

## Acceptance

- The HAC held-out set grows to at least 30 tasks with a spread of difficulty so pass@1 sits below 0.9, drawn from real
  merged history (no synthetic data), and its tasks are never shown to the planner.
- `ecosystem_audit.py` reads a per-repo benchmark entrypoint (configurable, not hard-coded to `sandbox_executor`) so
  coherence gets a held-out measure or an explicit reason.
- The report plots pass@1 per audit.

## Resolution

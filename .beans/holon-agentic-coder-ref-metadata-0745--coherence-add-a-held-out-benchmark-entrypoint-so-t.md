---
# holon-agentic-coder-ref-metadata-0745
title: "Coherence: add a held-out benchmark entrypoint so the audit measures coherence pass@1"
status: todo
type: feature
priority: normal
tags:
  - self-improvement
  - coherence
  - benchmark
created_at: 2026-12-05T11:50:47Z
updated_at: 2026-12-05T11:50:47Z
---

## Notes

Found by the 2026-12-05T11:47:50Z fifth-merge self-improvement audit
([docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md](../docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md)).

### Evidence

`ecosystem_audit.py` reports coherence `held_out_pass_at_1` as NOT_MEASURED: no `src/<pkg>/benchmark/__main__.py`
entrypoint. Bean 0715 delivered the per-repo discovery and an explicit reason, and HAC has a 42-task held-out suite
(pass@1 0.952), but coherence has no held-out measure, so Self-improvement efficacy stays at 8.6 with no way to show a
capability gain or a regression.

### Acceptance

- `holon_coherence.benchmark` runs as
  `uv run --frozen python -m holon_coherence.benchmark --commit-sha <sha> --out <report.json>` and writes a
  `PassAtOneReport`.
- Tasks come from real merged coherence history (no synthetic data), never shown to the planner, with pass@1 below 0.9.
- The audit reports a coherence pass@1 row.

### Gain and cost

Moves coherence Self-improvement towards 9.5. One feature flow plus task curation.

## Resolution

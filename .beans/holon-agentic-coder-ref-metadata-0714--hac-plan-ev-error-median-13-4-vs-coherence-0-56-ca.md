---
# holon-agentic-coder-ref-metadata-0714
title: "HAC: plan EV error median 13.4 vs coherence 0.56; calibrate the planner EV estimate"
status: todo
type: task
priority: normal
created_at: 2026-12-04T05:24:33Z
updated_at: 2026-12-04T05:24:33Z
---

## Notes

Measured 2026-12-04T05:24:59Z (`docs/ecosystem-audit-report-2026-12-04T05-24-59Z.md`): HAC `ev_error_median=13.415`
across 493 calibration rows (flat across the last two audits: 13.94 -> 13.415 -> 13.415), `bug_ev_drag_count=23`;
coherence `ev_error_median=0.56` across 69 rows. A planner EV that misses by ~13 points on HAC means calibration is not
feeding back into planning. Holds HAC Aspect 11 (Self-improvement, 9.1).

## Acceptance

- Explain the gap: compare HAC and coherence EV formulas/inputs and list the dominant error sources (bug drag, wrong
  touch-set size, review iterations not priced).
- The planner's EV estimate uses the recent calibration residuals (or a documented correction) and HAC `ev_error_median`
  falls below 5 over the next 20 calibrations.

## Resolution

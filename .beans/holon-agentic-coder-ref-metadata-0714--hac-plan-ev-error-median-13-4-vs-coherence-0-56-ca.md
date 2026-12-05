---
# holon-agentic-coder-ref-metadata-0714
title: "HAC: plan EV error median 13.4 vs coherence 0.56; calibrate the planner EV estimate"
status: todo
type: task
priority: normal
created_at: 2026-12-04T05:24:33Z
updated_at: 2026-12-05T10:04:00Z
---

## Notes

Measured 2026-12-04T05:24:59Z (`docs/ecosystem-audit-report-2026-12-04T05-24-59Z.md`): HAC `ev_error_median=13.415`
across 493 calibration rows (flat across the last two audits: 13.94 -> 13.415 -> 13.415), `bug_ev_drag_count=23`;
coherence `ev_error_median=0.56` across 69 rows. A planner EV that misses by ~13 points on HAC means calibration is not
feeding back into planning. Holds HAC Aspect 11 (Self-improvement, 9.1).

- parked 2026-12-04T13:16:05Z: re-cut flow hac-calibrate-plan-ev-v2 (intent
  `todo/intent-0714-hac-calibrate-plan-ev-v2.json`, worktree `apps/holon-agentic-coder/flow-hac-calibrate-plan-ev-v2`)
  passed Stages 1-2 (plan `I-1796389903-hac-calibrate-plan-ev-v2/P-1796389925-CLA-CO5.5/_`, EV 47.40, touch set now
  lists test_calibration_report.py and calibration_report_golden.txt) but Stage 3 refused: blocked by open PR #592 (the
  superseded first cut) on calibration_ev.py, planner_helpers.py, plan_ev_calibration.py and its tests/fixture; resume
  from checkpoint `.holon/flow/checkpoint-hac-calibrate-plan-ev-v2.json` when the maintainer closes #592.
- 2026-12-05T10:04:00Z: resume of first-cut flow hac-calibrate-plan-ev (PR #592) not launched: its checkpoint already
  ended Stage 4 at the 25-iteration cap on findings needing tests/test_calibration_report.py and the golden fixture,
  outside its touch set (bean 0722 unfixed). Path stays: maintainer closes #592, then resume the v2 checkpoint.

## Acceptance

- Explain the gap: compare HAC and coherence EV formulas/inputs and list the dominant error sources (bug drag, wrong
  touch-set size, review iterations not priced).
- The planner's EV estimate uses the recent calibration residuals (or a documented correction) and HAC `ev_error_median`
  falls below 5 over the next 20 calibrations.

## Resolution

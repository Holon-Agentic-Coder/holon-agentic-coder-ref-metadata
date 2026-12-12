---
# holon-agentic-coder-ref-metadata-0714
title: "HAC: plan EV error median 13.4 vs coherence 0.56; calibrate the planner EV estimate"
status: in-progress
type: task
priority: normal
created_at: 2026-12-04T05:24:33Z
updated_at: 2026-12-07T00:07:30Z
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
- 2026-12-05T15:02:58Z: resumed v2 checkpoint with --supersedes 592 (claude-agent/claude-opus-5-5); plan touch set
  covers calibration_ev.py derivation fix, test_calibration_report.py and calibration_report_golden.txt; launch_overlap
  clear
- 2026-12-06T13:44:43Z: parked 2026-12-06: blocked by red HAC main aac09d5f (test_calibrate_full_stage5.py 14-day TTL
  failure, repair bean 0778); resume from checkpoint on antigravity-agent/gemini-4-neon once 0778 merges and HAC main is
  green.
- 2026-12-06T20:23:49Z: Unparked and resumed from checkpoint on antigravity-agent/gemini-4-neon after HAC PR #613 merged
  (MAIN GREEN at f0381695, holon/agent-antigravity rebuilt to f0381695).
- 2026-12-06T20:41:30Z: READY: HAC PR #612 (hac-calibrate-plan-ev-v2, head 79894754): 5/5 stages complete after resuming
  on antigravity-agent/gemini-4-neon (--supersedes 592); Consensus APPROVED (6307bab5); Stage 5 calibrate=success (EV
  predicted 47.40, actual 55.71, delta +8.31, P-1796389925-CLA-CO5.5_calibration.md in diff); 18/18 CI SUCCESS;
  MERGEABLE/CLEAN. Note: superseded PR #592 stays open for maintainer closure/cleanup; PR #612 is ready for human
  maintainer merge.
- 2026-12-06T21:04:42Z: PR #612 merged (d551403c; head 79894754, pr_readiness READY consensus=ok, calibration=ok,
  pipeline=ok); main_ci_check MAIN GREEN (d617f4b0); holon images/CLI rebuilt to d617f4b0; keeping in-progress for AC2
  (observe HAC ev_error_median < 5 over next 20 calibrations); superseded PR #592 awaits maintainer closure.
- 2026-12-07T00:07:30Z: Superseded PR #592 (hac-calibrate-plan-ev) closed unmerged per maintainer go-ahead and pruned
  cleanly via post_merge_prune.py (worktree and I-1796370201-hac-calibrate-plan-ev/* branches removed).

## Acceptance

- Explain the gap: compare HAC and coherence EV formulas/inputs and list the dominant error sources (bug drag, wrong
  touch-set size, review iterations not priced).
- The planner's EV estimate uses the recent calibration residuals (or a documented correction) and HAC `ev_error_median`
  falls below 5 over the next 20 calibrations.

## Resolution

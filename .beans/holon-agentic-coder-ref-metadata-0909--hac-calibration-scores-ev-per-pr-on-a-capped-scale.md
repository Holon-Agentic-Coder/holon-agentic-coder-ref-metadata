---
# holon-agentic-coder-ref-metadata-0909
title: "HAC calibration scores EV per PR on a capped scale, so splitting one improvement inflates EV per slot-hour"
status: completed
type: bug
priority: high
tags:
  - calibration
  - ev
  - holon-agentic-coder
created_at: 2026-12-10T06:51:12Z
updated_at: 2026-12-13T23:25:12Z
---

## Notes

Found by the EV/entropy/risk audit of past flow PRs (`docs/ev-entropy-risk-audit-2026-12-10T06-49-26Z.md`, bean 0908):
718 merged calibrated PRs (HAC 592, COH 126). Actual EV per PR does not vary with size (Spearman rho -0.04) while
slot-hours grow about files^0.41, so the calibrator's capped per-PR EV makes EV per slot-hour rise when one improvement
is split into more PRs (portfolio EV per slot-hour small 18.5, medium 7.1, large 5.2) even though delivered change per
slot-hour rises with size (lines per slot-hour 181 / 264 / 935). This is a Goodhart risk: the drafter objective
(risk-adjusted EV per slot-hour) can be gamed by splitting, while each extra PR costs about 1 h of maintainer
ready-to-merge wait, queue CI, a post-merge pass and a conflict window. Until this lands, drafters must not split a
uniform mechanical improvement just to raise EV per slot-hour (coordination.md 7b).

HAC home: the calibrate stage and its EV model (Stage 5 calibration report and the calibration rows of the executions
ledger).

- 2026-12-10T07:12:00Z: Audit 2026-12-10T07:06:42Z: EV units differ by repository. COH #170 predicted 0.47 and landed
  -0.02 while HAC flows predict 28-60, so slice economics reads EV per slot-hour 6.2 (COH) against 54.6 (HAC) and a
  cross-repository drafter would never pick Coherence work. The proportional scale should be shared by both targets (see
  0911).
- 2026-12-10T08:31:17Z: Drafter round 17 (draft-intent-backfill-19) did not draft 0909: proportional EV needs a measured
  metric delta per intent (a declared metric, its before value and a way for Stage 5 to measure the after value), which
  neither the intent schema nor the calibrator has; calibration_ev.evaluate_dual_ev_outcomes scores impact =
  predicted_impact on delivery. Its home files (calibration/actual.py, calibration_ev.py, calibration/report.py, planner
  EV) are free, but flow/stages/calibrate.py and stage5.py are held by running/queued flows. Next drafter: design the
  metric field first (intent schema + planner + calibrator), then cut one slice.
- 2026-12-13T22:02:02Z: Launched hac-calibration-proportional-ev on pi-agent / Qwen4-35B-A3B-oQ4e-mtp (13 files, 0
  overlap); Stage 3 passed first try, now in Stage 4 review.
- 2026-12-13T22:51:21Z: PR #811 READY (head 77b5e379, APPROVED on 1a3a52d1, Stage 5 calibrated, 18/18 CI green,
  MERGEABLE/CLEAN); awaiting maintainer merge.
- 2026-12-13T22:59:02Z: Flow hac-calibration-proportional-ev completed (PR #811, ready).
- 2026-12-13T23:20:04Z: PR #811 merged (788483c); MAIN RED; bean kept open.

## Acceptance

- Calibrated EV of a PR is proportional to the improvement it delivers, measured against the intent's metric (e.g. the
  metric delta: wrappers removed, errors cleared, seconds saved), not scored on a fixed per-PR scale.
- Splitting one improvement into N PRs yields total EV equal (within calibration noise) to delivering it in one PR; a
  test builds this case (one metric delta scored whole and as N parts) and asserts the sums match.
- The calibration report records the metric, its before/after values and the EV per unit of improvement.
- Planner predicted EV uses the same proportional scale, so predicted vs actual stays comparable.
- Code is self-explaining: no docstrings and no comments except `# why:`.

## Resolution

Delivered in `holon-agentic-coder` PR #811 (`788483c0`, `I-1797196854-hac-calibration-proportional-ev`): added
proportional EV metric scoring across `proportional_metric.py`, `intent_payload_rules.py`, planner EV sync, Stage 5
calibration actuals/report (`metric`, before/after, EV per unit), and split-invariance tests in
`tests/test_proportional_ev.py`. Follow-on `main` CI on `#812` (`9c9ff985`) confirmed `MAIN GREEN` across all 7
workflows (the single `Workspace survival` 60s timeout on `788483c0` was an unrelated stress flake tracked in `0958`).

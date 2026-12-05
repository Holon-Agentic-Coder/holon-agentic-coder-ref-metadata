---
# holon-agentic-coder-ref-metadata-0722
title:
  "HAC Stage 4: important finding left open with 'requires out-of-touch-set edit' evidence loops the resolver to the
  iteration cap; no touch-set widen path"
status: in-progress
type: task
priority: normal
created_at: 2026-12-04T09:06:26Z
updated_at: 2026-12-05T10:07:00Z
---

## Notes

## Resolution

## Notes

Seen 2026-12-04T09:06:32Z on PR #592 (hac-calibrate-plan-ev). The resolver correctly left R1-F1/R2-F1/R3-F1 (important)
`open` with evidence
`requires out-of-touch-set edit: apps/sandbox-executor/tests/test_calibration_report.py ... calibration_report_golden.txt`
(the golden test feeds a predicted ev of 29.28 whose formula value is 28.28). Iteration 3 approved 3/3 but consensus
stays blocked on "findings without a resolver outcome"; iteration 4 re-reviews and re-dispatches the resolver with the
same touch set (`_resolve_effective_touch_set` reads only the plan row), so the loop can only end at the 25-iteration
cap. No code path parses the out-of-touch-set evidence (only the prompt in entrypoint/review_loop.py mentions it).

## Acceptance

- Stage 4 detects an open finding whose evidence names out-of-touch-set paths and either widens the touch set through a
  recorded plans correction row (scope expansion) and re-dispatches the resolver, or halts at once with a resumable
  checkpoint naming the paths, instead of iterating to the cap.
- A test drives the loop with such a disposition and asserts the widen-or-halt outcome within one iteration.

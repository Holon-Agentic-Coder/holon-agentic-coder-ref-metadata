---
# holon-agentic-coder-ref-metadata-0722
title:
  "HAC Stage 4: important finding left open with 'requires out-of-touch-set edit' evidence loops the resolver to the
  iteration cap; no touch-set widen path"
status: completed
type: task
priority: normal
created_at: 2026-12-04T09:06:26Z
updated_at: 2026-12-05T14:48:54Z
---

## Notes

- 2026-12-05T13:21:38Z: Resume 2026-12-05 completed all 5 stages: PR
  https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/599, consensus 3/3 at review iteration 2 (iteration 1:
  one Nit from reviewer 2, sent to the resolver), CI 18/18 green, calibration included in the PR (predicted EV 35.60,
  actual 63.87, +28.27), MERGEABLE/CLEAN. PR diff holds none of the former main-red files. Awaiting maintainer merge.

## Resolution

resumed 2026-12-05T12:48:15Z: merged origin/main (d2c8d6a, #597+#598) into the local E-1796465614 branch (the
out-of-scope test_loop_modules.py edit is byte-identical to #597 and drops out of the PR diff and the touch-set guard's
own-change set); restored the unpushed E branch into the checkpoint's execution_branch so the resume republishes it
instead of re-running Stage 3 (CF-0123); resumed with run_holon_flow.py --checkpoint, claude-agent/claude-opus-5-5,
--no-wait-on-overlap.

parked 2026-12-05T11:02:17Z: flow hac-resolver-out-of-set-widen stopped at end of Stage 3 because the Docker daemon
failed (all holon containers Dead; executor `docker run --rm` hung on removal, bean 0733). Stage 1
I-1796465273-hac-resolver-out-of-set-widen/_, Stage 2 P-1796465295-CLA-CO5.5 (EV 35.60) pushed; Stage 3
E-1796465614-CLA-CO5.5 committed locally in apps/holon-agentic-coder/flow-hac-resolver-out-of-set-widen (unpushed, 12998
passed, only the known export-map main-red failures). The execution also edited tests/flow/review/test_loop_modules.py
outside its touch set (same change as the 0727 fix; CF-0121), so the host touch-set guard may refuse on resume. Resume
from checkpoint .holon/flow/checkpoint-hac-resolver-out-of-set-widen.json once Docker is healthy, ideally after the 0727
fix merges.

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

## Resolution (merged)

Delivered via [PR #599](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/599), merged into `main`
(`125d876`) on 2026-12-05 in the #599-#607 sweep.

- **Deliverables**: Stage 4 parses `requires out-of-touch-set edit:` evidence (new `out_of_touch_set_evidence.py`);
  widens the touch set through a plans correction row when the paths are in intent scope, else halts at once with a
  resumable checkpoint (`loop_resolver_step.py`); `test_loop_out_of_touch_set.py` drives the loop to the widen-or-halt
  outcome within one iteration. Both acceptance items met.
- **Verification**: consensus approval and Stage 5 calibration recorded in the notes above; batch readiness for the
  sweep recorded (harness e48ccd1).
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed.

---
# holon-agentic-coder-ref-metadata-0708
title: "Flow wrapper state file reports plan EV as calibration_ev and gives no park action on overlap refusal"
status: completed
type: task
priority: normal
created_at: 2026-12-04T05:17:54Z
updated_at: 2026-12-04T05:20:33Z
---

## Notes

## Resolution

`build_flow_state` now sets `calibration_ev` only when the checkpoint records `calibrate` as completed, read from the
Stage 5 `Actual EV:` (or `Calibration EV:`) line; the plan's `(EV=...)` / `Predicted EV:` goes in a new `predicted_ev`
field. A Stage 3 overlap refusal yields `status: parked`, new `blocking_prs` / `blocking_flows` fields, and a
`next_action` of
`park: ... wait for PR #N, local flow <branch> ... then resume with: holon flow <intent> --checkpoint <path>`. All
existing keys are kept. Tests: `tests/test_flow_state_park.py`.

## Problem

`build_flow_state` in `.agents/skills/holon_flow/scripts/run_holon_flow.py` sets `calibration_ev` from the last `EV=` /
`EV:` match anywhere in the flow output, so a flow that stopped after Stage 2 records the plan's predicted EV as
`calibration_ev` (flow `hac-agy-ladder-known-models`, 2026-12-04: Stage 3 overlap refusal, state file shows
`calibration_ev: 38.42`, the plan EV). The same state gives the generic
`next_action: "diagnose the flow failure and resume from the checkpoint"` for a Stage 3 overlap refusal, which should be
`park` with the blocking PRs and files.

## Acceptance Criteria

- [x] `calibration_ev` is set only from Stage 5 calibration output (null when Stage 5 did not run); the plan EV, if
      kept, goes in a separate `predicted_ev` field.
- [x] A Stage 3 overlap refusal yields `status: parked` (or a park `next_action`) naming the blockers.
- [x] Hermetic tests cover both cases.

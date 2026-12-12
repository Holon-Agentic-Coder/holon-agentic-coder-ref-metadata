---
# holon-agentic-coder-ref-metadata-0644
title:
  "Stage 2 writes two different predicted EV values to plans.jsonl and the plan markdown; calibration silently uses the
  ledger row"
status: completed
type: bug
priority: normal
tags:
  - holon-agentic-coder
  - calibration
created_at: 2026-11-30T23:36:48Z
updated_at: 2026-12-01T07:12:41Z
---

## Notes

### Evidence

- holon-coherence PR #95, plan P-1795823850-ANA-G4N. The `plans.jsonl` plan row records predicted EV 0.255, while the
  plan markdown states EV 0.82.
- Stage 5 found the mismatch and calibrated against the ledger row, so the reported delta is computed from a number the
  plan document does not state.

### Proposed Change

1. Stage 2 computes one predicted EV and writes that same value to both the `plans.jsonl` row and the plan markdown,
   from a single variable, never two separate computations.
2. Stage 2 re-reads both written values after writing and fails the stage if they differ.
3. Stage 5 reads the predicted EV from both sources and fails closed on a mismatch instead of silently choosing the
   ledger row.

## Acceptance Criteria

- A Stage 2 run writes the same predicted EV to the plans ledger row and the plan markdown (test asserts equality).
- Stage 5 with a ledger/markdown EV mismatch stops with a failure naming both values; it writes no calibration report.
- Existing plans with matching values still calibrate unchanged.

## Resolution

Delivered via [PR #468](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/468), merged into `main`
(`1ecfcee68`) on 2026-12-01T07:11:31Z by the maintainer; one intent (I-1796100493-stage5-evaluator-plan-ev-sync, plan
P-1796100517-CLA-CO5.5) covered beans 0643 and 0644.

- **Readiness record** (`pr_readiness.py --record`): head `23d73381`, consensus=ok, calibration=ok (calibrate=success),
  pipeline=ok; all 16 PR checks SUCCESS. Main CI on the merge commit: Test - Unit and Test - Stress success.
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed.
- **Deliverables**: new `plan_ev_sync.py`; Stage 2 computes and rounds EV once, writes it to the plans.jsonl row and the
  plan markdown Overall Plan Metrics `ev_pred` row, re-reads both and fails the plan attempt on a mismatch; Stage 5
  raises (fail closed, no report, no ACT-CAL row) when the plans-row EV and plan-file EV differ beyond 0.01, naming both
  values.
- **Tests**: `test_plan_ev_sync.py` (Stage 2 equality and re-read failure), `test_calibration_ev_fail_closed.py`
  (mismatch stops with both values, no report; matching values within tolerance calibrate unchanged).
- **Acceptance**: all three criteria delivered.

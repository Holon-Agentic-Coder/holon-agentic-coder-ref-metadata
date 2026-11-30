---
# holon-agentic-coder-ref-metadata-0644
title:
  "Stage 2 writes two different predicted EV values to plans.jsonl and the plan markdown; calibration silently uses the
  ledger row"
status: todo
type: bug
priority: normal
tags:
  - holon-agentic-coder
  - calibration
created_at: 2026-11-30T23:36:48Z
updated_at: 2026-11-30T23:36:48Z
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

### Acceptance Criteria

- A Stage 2 run writes the same predicted EV to the plans ledger row and the plan markdown (test asserts equality).
- Stage 5 with a ledger/markdown EV mismatch stops with a failure naming both values; it writes no calibration report.
- Existing plans with matching values still calibrate unchanged.

## Resolution

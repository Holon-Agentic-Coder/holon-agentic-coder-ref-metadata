---
# holon-agentic-coder-ref-metadata-0797
title: "Stage 3 whole-tree ratchet refusal labels ratchet vs scan-root files clearly"
status: completed
type: task
priority: normal
tags:
  - flow
  - stage-3
  - holon-agentic-coder
created_at: 2026-12-07T02:40:22Z
updated_at: 2026-12-07T10:49:43Z
---

## Notes

Found by the 2026-12-07T02:34:54Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T02-34-54Z.md`).

### Evidence

- In `apps/sandbox-executor/src/sandbox_executor/flow/whole_tree_ratchets.py:124-138`, `_symmetric_overlap()` unions
  `other_ratchets` and `own_guarded` (and vice versa) into `AdmissionConflict.files`.
- When `0733` (`flow-hac-bounded-container-removal`) and `0705` (`flow-hac-pending-ci-consensus-verdict`) were refused
  at Stage 3 (`02:00:19Z` and `02:00:41Z`) due to `PR #634` editing
  `apps/sandbox-executor/tests/test_complexity_gate.py`, the refusal message printed every touched source and test file
  (`overlaps pull request #634 ... on process_reaper.py, run_tracking.py, test_process_reaper.py, test_complexity_gate.py, test_container_cleanup_logging.py`)
  even though `#634` modified none of `0733`/`0705`'s files.

### Proposed Change

1. In `sandbox_executor/flow/whole_tree_ratchets.py` and `sandbox_executor/flow/admission_decision.py` (plus message
   formatting in `admission`), preserve or distinguish whole-tree ratchet collisions from direct file-level overlaps so
   the refusal message states the exact ratchet file(s) and guarded `scan_root` rather than listing every unrelated
   in-scope file as overlapping the blocker PR.

### Expected Gain & Cost

- Makes Stage 3 refusal logs and resume diagnostics immediately actionable without manually diffing the blocker PR to
  verify whether a real file conflict exists.
- Cost: small formatting/metadata update in `flow/whole_tree_ratchets.py` and `flow/admission_decision.py` with hermetic
  tests in `tests/flow/test_admission_whole_tree_ratchets.py`.
- 2026-12-07T09:34:34Z: Launched holon flow (todo/intent-0797-hac-ratchet-refusal-labels.json) under gemini-4-neon to
  label whole-tree ratchet collisions separately from direct file overlaps in Stage 3 refusal messages.
- 2026-12-07T10:35:35Z: PR #654 (hac-ratchet-refusal-labels) completed all 5 stages (APPROVED 3/3 on 0ce7c19b, 18/18 CI
  green, calibrated EV 50.16/50.84 delta +0.68, pr_readiness READY).

## Acceptance

- Stage 3 refusal on a whole-tree ratchet collision identifies the blocking ratchet file(s) (and/or
  `whole_tree_ratchets.json`) separately from direct file overlaps, without reporting unrelated guarded files as
  overlapping the blocker PR's diff.
- Existing admission blocking (`blocked_by`, `AdmissionDecision.admitted=False`, `--allow-overlap` override) and
  symmetric detection semantics remain unchanged.
- Hermetic tests in `apps/sandbox-executor/tests/flow/test_admission_whole_tree_ratchets.py` pass via `uv run pytest`
  with self-explaining code.

## Resolution

Delivered via [PR #654](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/654) and merged into `main`
(`76dcaa483c714c10e864e6ce6d7a6b4fab31c42b`, head `b2924236e5099357a277c9f72db83a38ffd75f6c`):

- **Key Architectural Deliverables**: Updated `apps/sandbox-executor/src/sandbox_executor/flow/whole_tree_ratchets.py`,
  `admission_decision.py`, and `admission.py` to label whole-tree ratchet collisions separately from direct file
  overlaps in Stage 3 refusal messages.
- **Verification & Tests**: Updated hermetic tests in `apps/sandbox-executor/tests/flow/test_admission.py` and
  `apps/sandbox-executor/tests/flow/test_admission_whole_tree_ratchets.py`; `18/18` PR CI checks `SUCCESS` and
  `MAIN GREEN` on `76dcaa48`.
- **Holon Flow Traversal**: All 5 stages completed (`APPROVED` on `0ce7c19b`; Stage 5 calibration
  `plans/I-1796636009-hac-ratchet-refusal-labels/P-1796636117-ANA-G4N_calibration.md`, calibrated EV `50.16 / 50.84`,
  delta `+0.68`).

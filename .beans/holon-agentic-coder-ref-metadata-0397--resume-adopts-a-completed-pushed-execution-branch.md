---
# holon-agentic-coder-ref-metadata-0397
title: "A resume adopts a completed, pushed execution branch instead of executing Stage 3 again"
status: completed
type: bug
priority: high
tags:
  - flow
  - stage-3
  - resume
  - holon-agentic-coder
created_at: 2026-11-24T08:30:00Z
updated_at: 2026-12-07T10:27:01Z
---

## Problem

When a run is killed after its executor finished and pushed, the checkpoint still says `execute` with no execution
branch, and a resume dispatches a new executor. Bean 0387's flow executed Stage 3 four times on 2026-11-24
(`E-1795500528`, `E-1795504454`, `E-1795504981`, `E-1795505480`); only the last was used, and three complete execution
branches remain on origin.

## Goal

- On resume at Stage 3, the engine looks for execution branches of this plan (and the recovery ref
  `refs/holon/recovery/E-*`) that completed: the executor's final commit and ledger row are present. It adopts the
  newest complete one, records the adoption in the checkpoint and goes to Stage 4.
- An incomplete branch is not adopted; the engine says which branches it found and why each was or was not used.
- Superseded execution branches are listed in the flow summary so they can be cleaned up.

## Notes

- Overlap: Bean 0375 (resume ignores an interrupted execution branch with commits but no ledger row) covers the unpushed
  or ledger-less case; this bean covers a completed, pushed branch. Both change the Stage 3 resume lookup, so Bean 0375
  owns the shared branch-adoption code and this bean follows it.
- Logged from Bean 0394 (no unnecessary waiting in the holon flow), on the maintainer's word of 2026-11-24.
- Mirrors Bean 0360 (a resume adopts a pushed plan branch).
- Related: Bean 0390 (the ambiguity guard that fired when two branches appeared during one dispatch).
- 2026-11-26: prerequisite Bean 0375 delivered via PR #345, merged into `main` (`1567b6b`). Ready to start from current
  `main`.
- 2026-12-07T08:04:44Z: Launched flow hac-exec-recovery-superseded (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green HAC main 85164a08: logs per-candidate adoption/rejection reasons and reports
  superseded execution branches in flow/execution_recovery.py (intent
  todo/intent-0397-hac-exec-recovery-superseded.json, coverage todo/intent-coverage-0397.json).
- 2026-12-07T09:40:53Z: PR #647 (hac-exec-recovery-superseded) completed all 5 stages (APPROVED 3/3, 18/18 CI green,
  calibrated EV 58.32/57.21 delta -1.11, pr_readiness READY).

## Acceptance

- On Stage 3 resume, `flow/execution_recovery.py` checks completed execution branches and `refs/holon/recovery/E-*`,
  adopting the newest complete branch cleanly.
- Incomplete or unrecorded candidate branches are not adopted, and logs explain which candidates were found and why each
  was or was not used.
- Superseded execution branches are listed in the flow/recovery summary for cleanup, with tests in
  `tests/flow/test_execution_recovery.py`.

## Resolution

Delivered via [PR #647](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/647) and merged into `main`
(`8d2247de0cd673bf0fc0f806d1e93972398fec82`):

- **Key Deliverables**: Updated Stage 3 resume recovery in `flow/execution_recovery.py` to log per-candidate
  adoption/rejection reasons and report superseded execution branches in the flow/recovery summary, with tests in
  `tests/flow/test_execution_recovery.py`.
- **Readiness & Verification (`pr_readiness.py 647 --record`)**: Head SHA `9ddb603ca580f209fdfc4a6a81ddf9855d100c94`
  (MERGED), consensus `APPROVED` on `94fd6b53`, Stage 5 calibration `calibrate=success`
  (`plans/I-1796630723-hac-exec-recovery-superseded/P-1796630750-ANA-G4N_calibration.md`), `18/18` PR CI checks
  `SUCCESS` (gates: `consensus=ok, calibration=ok, pipeline=ok`), and `MAIN GREEN` on `98aa0409`.
- **Holon Flow Traversal**: All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed
  successfully.

---
# holon-agentic-coder-ref-metadata-0802
title: "Stage 5 Merged-head CI polls full 1800s budget before re-triggering cancelled runs and aborts immediately"
status: completed
type: bug
priority: high
tags:
  - flow
  - stage-5
  - ci
  - holon-agentic-coder
created_at: 2026-12-07T11:00:56Z
updated_at: 2026-12-08T02:46:11Z
---

## Notes

Found by the 2026-12-07T10:54:44Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T10-54-44Z.md`).

### Evidence

- **`HAC PR #644` (`flow-hac-fix-backgrounded-sleep.log` lines 78–91):**
  - Stage 5 merged `origin/main` and pushed `dbacb00b` at `09:17:36Z`. `build (macos-latest)` (`run 47788481610`) was
    cancelled/delayed, while all other checks completed.
  - `Merged-head CI gate` waited **`1447 s` (`24.1 min`)**, logged
    `Merged-head CI: re-triggering cancelled run 47788481610` at `09:41:46Z`, and **1 second later (`09:41:47Z`)**
    aborted with
    `Calibrate stage refused: CI on merged head dbacb00b is failed_closed (re-triggering cancelled CI runs)`
    (`stage:calibrate` failed `1463.9 s`, plus `37.9 min` idle and `693.6 s` resume).
- **`HAC PR #647` (`flow-hac-exec-recovery-superseded.log` lines 116–128):**
  - Stage 5 merged `origin/main` and pushed `c6ac9974` at `08:55:58Z`. `build (macos-latest)` (`run 47784968368`) was
    cancelled, while all 17 other checks passed by `09:15:20Z`.
  - `Merged-head CI gate` waited **`1982 s` (`33.0 min`)**, logged
    `Merged-head CI: re-triggering cancelled run 47784968368` at `09:28:36Z`, and **27 seconds later (`09:29:03Z`)**
    aborted with `Calibrate stage refused: CI on merged head c6ac9974 is pending` (`stage:calibrate` failed `1997.0 s`,
    plus `320.0 s` resume).

### Proposed Change

1. In Stage 5 `merged_head_ci` polling (`flow/github/merged_head_ci.py` or equivalent), detect cancelled runs as soon as
   they transition to `cancelled` (do not wait until the `1800 s` wait budget expires), call `rerun_failed_jobs` at once
   (bounded once), and continue polling within the remaining wait budget for the re-triggered run to complete.
2. Add hermetic unit tests covering a cancelled `Run Make` / `build (macos-latest)` job on a Stage 5 merged head so it
   re-triggers immediately and settles without aborting Stage 5.

### Expected Gain & Cost

- Saves `24–33 min` of wasted Stage 5 polling + manual checkpoint resumes whenever a `macos-latest` check cancels on a
  Stage 5 merged head (`#644`, `#647`).
- Cost: small bounded Stage 5 CI-polling adjustment with hermetic tests.
- 2026-12-07T11:53:34Z: Launched HAC flow hac-stage5-cancel-rerun-wait on 9d933e61d (subagent
  a01dd146-bfa9-434e-80da-818f6051a1f4).
- 2026-12-07T15:54:58Z: PR #664 un-drafted, cancelled run 47844437642 re-triggered, and resumed from checkpoint on MAIN
  GREEN e5ee26ef (subagent a01dd146-bfa9-434e-80da-818f6051a1f4).
- 2026-12-07T16:49:51Z: PR #664 (3b3e40cf) APPROVED 3/3, 18/18 CI green, calibrated EV 62.34/69.91, certified in BATCH
  READY: #664 #668 #670 #671 #672 #673 on e5ee26ef; awaiting human merge.
- 2026-12-07T20:49:29Z: PR #664 (3b3e40cf) re-certified in BATCH READY: #664 #672 on origin/main 38b54c43 and posted
  Hold cleared — Ready for merge comment.

## Acceptance

- Stage 5 `merged_head_ci` detects a `cancelled` workflow run during polling (not only at wait-budget expiry),
  re-triggers it once immediately, and keeps polling within budget for the rerun result.
- Stage 5 does not immediately fail-closed (`failed_closed` / `pending`) 1–27 s after triggering a bounded cancelled-run
  rerun when wait budget remains.
- `uv run pytest` passes with hermetic tests covering mid-poll cancelled-run recovery in Stage 5.

## Resolution

Delivered via [PR #664](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/664) and merged into `main`
(`c7206a51`, head `3b3e40cf`, merged `2026-12-08T02:24:09Z`):

- **Key Architectural Deliverables**: Implemented mid-poll cancelled workflow run detection and immediate bounded rerun
  recovery in `ci_head_reruns.py` and `merged_head_gate.py`.
- **Verification & Tests**: Added hermetic tests in `test_ci_head_reruns.py` and `test_merged_head_ci_gate.py`; `18/18`
  GitHub CI checks passed and push-to-main CI confirmed `MAIN GREEN` at `f238db02`.
- **Holon Flow Traversal**: Completed all 5 stages (Intent -> Plan -> Execute -> Review Loop 3/3 `APPROVED` ->
  Calibration).

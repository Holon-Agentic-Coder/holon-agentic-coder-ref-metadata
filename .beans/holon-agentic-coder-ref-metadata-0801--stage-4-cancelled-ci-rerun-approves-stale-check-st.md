---
# holon-agentic-coder-ref-metadata-0801
title: "Stage 4 cancelled-CI rerun approves stale check state and routes runner-capacity cancels as defects"
status: completed
type: bug
priority: high
tags:
  - flow
  - stage-4
  - ci
  - holon-agentic-coder
created_at: 2026-12-07T11:00:56Z
updated_at: 2026-12-07T15:50:03Z
---

## Notes

Found by the 2026-12-07T10:54:44Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T10-54-44Z.md`).

### Evidence

- **Stage 4 cancelled-CI rerun race (`HAC PR #652`, `flow-hac-redaction-docker-mount-path.log` lines 173–224):**
  - At `09:43:50Z`, `unit (macos-latest, shard 2 of 2)` (`run 47789880794` on `c8ace989`) finished `cancel`.
  - At `09:43:52Z`, Stage 4 logged `CI noise (cancelled run) on c8ace98: rerunning failed jobs of run 47789880794 once`,
    calling `gh run rerun --failed`.
  - **Three seconds later (`09:43:55Z`)**, before GitHub re-queued/started the rerun, Stage 4 read
    `Test evidence for c8ace98: ci_head (all_passed=True)`, **approved Stage 4**, and pushed `26219bfe`
    (`chore(calibration)`) at `09:44:46Z`.
  - Pushing `26219bfe` cancelled `47789880794` attempt 2 (`09:45:22Z`), so `c8ace989` had no passing `Test - Unit` run;
    `ci_bookkeeping_gate.py` on `26219bfe` therefore saw `apps/sandbox-executor/tests/test_redaction.py` as unverified
    and ran the full **18.5-minute** `Test - Unit` suite (`1112.46 s`), blowing Stage 5's 10-minute budget
    (`stage:calibrate` `1192.8 s`).
- **Pre-step hosted runner cancellations routed as code defects (`HAC PR #653`,
  `flow-hac-inline-shallow-wrappers-s4.log` lines 177–260):**
  - At `09:39:35Z`, all 3 reviewers `APPROVED (0/0/0)` (`PENDING_CI`).
  - `build (macos-latest)` (`run 47790054084`) and `unit (macos-latest, shard 1 of 2)` (`run 47790054030`) on `41948696`
    were cancelled by GitHub hosted runner capacity (`runner_name=''`, `steps=[]`:
    `'The job was not acquired by Runner of type hosted even after multiple attempts'`) while 1 check remained pending
    (`09:44:00Z`: `16 passed, 1 failed, 1 still pending`).
  - Stage 4 stopped waiting on the cancellation without classifying it as `CI noise (cancelled run)`, handed
    `FIND-CI-001` (`unit (macos-latest, shard 1 of 2) was cancelled before any step ran`) to the resolver (`7.2m`,
    `eddd9a25` with zero code changes), and ran a full 3-reviewer iteration 2 (`9.2m` + `4.1m` CI wait = **`~20.5 min`
    churn** on a `3/3 APPROVED` zero-defect PR).

### Proposed Change

1. After Stage 4 triggers `rerun_failed_jobs` on a cancelled/noisy CI run, wait for the re-triggered run/attempt to
   register (or observe `in_progress`/`completed`) before polling `ci_head` so stale pre-rerun check state cannot pass
   `all_passed=True`.
2. In Stage 4 CI wait & `ci_failure_routing`, classify `conclusion == "cancelled"` (especially pre-step capacity
   cancellations with `steps == []`) as `CI noise (cancelled run)` even when other checks are still pending, and never
   hand a pure runner cancellation to the resolver or trigger a full re-review iteration.
3. Add hermetic unit tests in `apps/sandbox-executor/tests/` covering both the rerun-registration wait and
   partial-pending `cancelled` noise routing.

### Expected Gain & Cost

- Eliminates `~20.5 min` of wasted resolver + re-review cycles per runner-capacity cancellation (`PR #653`) and
  `~16 min` of wasted Stage 5 full `Test - Unit` runs per rerun race (`PR #652`).
- Cost: small bounded Stage 4 CI wait/routing fix in `flow/github/` & `flow/review/` with hermetic tests.
- 2026-12-07T11:53:33Z: Launched HAC flow hac-stage4-cancel-rerun-race on 9d933e61d (subagent
  8a8eb096-05bd-414d-ba6c-8c1f349e4e76).
- 2026-12-07T13:14:13Z: PR #666 (hac-stage4-cancel-rerun-race) READY for human merge (BATCH READY #662/#663/#665/#666 on
  9d933e61): head 899f7be3, APPROVED on ffd8f12d, 18/18 CI green, Stage 5 calibrated (EV 72.44 / 78.74, delta +6.30).

## Acceptance

- Stage 4 waits for a re-triggered CI noise rerun to register and complete (`all_passed=True` on the rerun attempt)
  before approving Stage 4 and advancing to Stage 5.
- Pre-step hosted-runner cancellations (`conclusion == "cancelled"`) are routed as `CI noise (cancelled run)` (never
  `FIND-CI-*` to the resolver or a full re-review iteration), even when other checks on that head are still pending.
- `uv run pytest` passes with hermetic regression tests for both the post-rerun check-state race and partial-pending
  cancellation classification.

## Resolution

Delivered via [PR #666](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/666) and merged into `main`
(`2d2573192382fd8c69f1e0ffc088b9e5eabfa94f`, head `899f7be3eb739c50e77d9a363d7c9ac3d77c45e2`, `MAIN GREEN` on
`e5ee26ef`):

- **Key Architectural Deliverables**: Fixed Stage 4 CI noise rerun registration wait and partial-pending `cancelled`
  routing in `apps/sandbox-executor/src/sandbox_executor/flow/review/ci_noise_rerun.py` and `ci_inspection.py`,
  preventing stale pre-rerun check-state approval and preventing pre-step hosted runner cancellations from routing to
  the resolver as code defects.
- **Verification & Tests**: Added hermetic tests in `apps/sandbox-executor/tests/flow/review/test_ci_noise_rerun.py` and
  `test_ci_noise_cancel_routing.py`; 18/18 PR CI checks passed, `APPROVED` on `ffd8f12d`, and `MAIN GREEN` confirmed on
  `e5ee26ef`.
- **Holon Flow Traversal**: All 5 stages (`Intent -> Plan -> Execute -> Review Loop -> Calibration`) completed
  successfully (`plans/I-1796644462-hac-stage4-cancel-rerun-race/P-1796644492-ANA-G4N_calibration.md`, EV `72.44` /
  `78.74`, delta `+6.30`).

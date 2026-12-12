---
# holon-agentic-coder-ref-metadata-0803
title: "Stage 3 base_ci_gate 600s pending timeout aborts running flows mid-flight during main merge waves"
status: completed
type: bug
priority: high
tags:
  - flow
  - stage-3
  - ci
  - holon-agentic-coder
created_at: 2026-12-07T11:00:56Z
updated_at: 2026-12-07T15:50:03Z
---

## Notes

Found by the 2026-12-07T10:54:44Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T10-54-44Z.md`).

### Evidence

- During the `2026-12-07T09:46Z–10:19Z` `main` merge wave (`PR #651` `98aa0409` and `PR #644`–`#654`),
  `Test - Unit (macos-latest)` on `main` queued/ran past `600 s` (`10 min`).
- Four concurrent flows hit
  `Base CI gate: base main 98aa040 is pending after 600 s: build (macos-latest), build (ubuntu-latest), macOS gate ...`
  and exited 1:
  - `HAC #655` (`flow-hac-stream-json-tool-call-counts.log`, `09:58:50Z`): Stage 3 aborted after `605.9 s` (`~24 min`
    idle until resume).
  - `HAC #656` (`flow-hac-inline-shallow-wrappers-s5.log`, `09:56:44Z`): Stage 3 aborted after `605.5 s`, plus `614.5 s`
    and `215.8 s` `preflight:base-ci` waits (`~25 min` across 3 resumes).
  - `HAC #659` (`flow-hac-terminal-review-iteration.log`, `09:57:49Z`): Stage 3 aborted after `605.4 s`, plus `614.1 s`
    and `399.3 s` `preflight:base-ci` waits (`~25 min` across 3 resumes).
  - `HAC #657` (`flow-hac-inline-shallow-wrappers-s6.log`, `09:57:47Z`): `preflight:base-ci` timed out after `615.5 s`
    (`~24 min` idle until relaunch).
- Meanwhile, Stage 1 and Stage 2 on `#655`, `#656`, `#659` had already started from an earlier green `main` commit
  before `98aa0409` merged; aborting Stage 3 mid-flight on `pending` (with `0` failed checks) wastes Stage 2->3
  continuity and triggers multi-attempt manual resumes.

### Proposed Change

1. In `base_ci_gate.py` (Stage 2/3) and `.agents/skills/holon_flow/scripts/flow_base_ci.py` (`preflight:base-ci`):
   - Separate `red` (`failure` / `cancelled`) from `pending` (0 failures so far): raise or configure the pending wait
     ceiling above normal `macos-latest` CI duration (`>= 1200 s` or `HOLON_BASE_CI_WAIT_SECONDS`), or allow Stage 3 to
     proceed on the flow's already-checked-out green base commit when `origin/main` only has a newer `pending` merge
     with `0` failures (re-checking/syncing before PR creation or Stage 4/5).
2. Add hermetic unit tests in HAC and harness `tests/test_flow_base_ci.py` covering `pending` vs `red` base-CI handling
   during concurrent merge waves.

### Expected Gain & Cost

- Prevents `600 s` mid-flight Stage 3 aborts and `24–25 min` multi-attempt manual resume stalls across concurrent flows
  whenever a `main` merge wave pushes `macos-latest` CI past 10 minutes.
- Cost: small bounded gate policy update in `base_ci_gate.py` / `flow_base_ci.py` + tests.
- 2026-12-07T11:53:34Z: Launched HAC flow hac-base-ci-pending-budget on 9d933e61d (subagent
  be6b5cf6-b5d3-4f7b-a532-7ad5a0686f05).
- 2026-12-07T13:14:13Z: PR #665 (hac-base-ci-pending-budget) READY for human merge (BATCH READY #662/#663/#665/#666 on
  9d933e61): head fa5c3d3a, APPROVED on 9306cf96, 18/18 CI green, Stage 5 calibrated (EV 58.21 / 61.38, delta +3.17).

## Acceptance

- `base_ci_gate.py` (and `flow_base_ci.py`) does not abort a flow at `600 s` solely because a newer `main` merge has
  `pending` CI with `0` failures while `macos-latest` jobs are running/queued within a configurable pending budget
  (while still failing closed immediately on any `failure`).
- Stage 3 continues or waits gracefully without dropping an already-planned flow when the flow's starting `base_sha` was
  green and the new `origin/main` head is only `pending`.
- `uv run pytest` passes on both HAC (`base_ci_gate` tests) and harness (`tests/test_flow_base_ci.py`).

## Resolution

Delivered via [PR #665](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/665) and merged into `main`
(`a3b02765c6736d855f8b9d60225ba5f8cf345df6`, head `fa5c3d3aa888957e3bea17f47f49054cc336dc23`, `MAIN GREEN` on
`e5ee26ef`):

- **Key Architectural Deliverables**: Updated `apps/sandbox-executor/src/sandbox_executor/base_ci_gate.py` (with
  `env_registry_budget_proxy.py` and `docs/environment_variables.md`) so Stage 2/3 base CI gating distinguishes
  `pending` (zero failures) from `red` and honours the configurable pending budget during concurrent merge waves instead
  of aborting mid-flight at 600s.
- **Verification & Tests**: Updated/added hermetic unit tests in `apps/sandbox-executor/tests/test_base_ci_gate.py`;
  18/18 PR CI checks passed, `APPROVED` on `9306cf96`, and `MAIN GREEN` confirmed on `e5ee26ef`.
- **Holon Flow Traversal**: All 5 stages (`Intent -> Plan -> Execute -> Review Loop -> Calibration`) completed
  successfully (`plans/I-1796644460-hac-base-ci-pending-budget/P-1796644490-ANA-G4N_calibration.md`, EV `58.21` /
  `61.38`, delta `+3.17`).

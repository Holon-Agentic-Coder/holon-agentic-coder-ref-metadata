---
# holon-agentic-coder-ref-metadata-0630
title: "Holon flow self-recovers and auto-resumes broken stages instead of halting"
status: in-progress
type: feature
priority: high
tags:
  - flow
  - reliability
  - orchestration
  - holon-agentic-coder
created_at: 2026-11-27T11:53:10Z
updated_at: 2026-12-09T21:58:56Z
---

## Problem

When `holon flow` hits a recoverable mid-flow breakage (Stage 4 `touch_set_violation` stranding unpushed local commits,
transient infrastructure/DNS/proxy or `docker run` exit `125` glitches, intra-runner quota `exit 3`, stale superseded
`execution_branch` pointers on resume, or clean-tree/merge sync glitches), it halts with exit code `1` and stays idle
until an operator manually kicks off resumes or re-cuts the branch.

## Goal

Make `holon flow` classify recoverable mid-flow breakages and automatically clean or roll back stranded local state,
step down the intra-runner model ladder (or wait out a named reset), clear superseded execution-branch pointers when
resuming a newer plan, and auto-resume from the failed stage (up to a bounded recovery cap) until all 5 stages complete
— never bypassing Stage 4 review or advancing to Stage 5 on failure.

## Acceptance Criteria

- `holon flow` automatically recovers and resumes from recoverable stage breakages (cleaning stranded unpushed commits
  or stale superseded `execution_branch` refs before retrying) up to a bounded recovery cap.
- Unrecoverable failures halt fail-closed with a structured recovery diagnostic (`failure_class`, `checkpoint`,
  `resume_command`) and never bypass Stage 4 review or run Stage 5 calibration on an unapproved PR.
- Hermetic unit tests pass under `uv run pytest` covering automatic recovery/resume after a recoverable stage failure,
  stale `execution_branch` cleanup on resume, and fail-closed halt once the recovery budget is exhausted.

## Notes

- Maintainer directive (2026-11-27): until the flow engine self-recovers automatically, operators manually kick off
  resumes whenever a flow breaks until the whole 5-stage flow completes.
- Related: Beans `0424`, `0618`, `0624`, `0625`, `0396`, `0397`.

Audit 2026-12-04T05:24:59Z: driverless idle in this wave. coherence #106/#107 opened their PRs at 01:03-01:04Z and Stage
4 only started at 03:03Z (**~2h idle**, drivers ended with the session, CF-0105); HAC #569 sat between plan (00:51Z) and
Stage 3 (03:04Z) for **2h12m**. Engine self-resume would have saved ~6h of flow wall across 3 flows.

- 2026-12-09T21:58:56Z: Fifth-merge audit 2026-12-09T21:53:21Z (docs/ecosystem-audit-report-2026-12-09T21-53-21Z.md): a
  Stage 4 halt with verdict PENDING_CI and "no test failed" was resumed within 0.2-0.9 min the first time. A second
  identical halt waited 20.8-72.0 min for a resume (retry-waits 41.3, plan-kept 41.2, resolver-pass 44.1, stage4-line
  20.8, pr-held 72.0): 219.4 min idle across 5 flows. #730 removes this cause. The general point stands: a halt whose
  only cause is pending external CI is recoverable and should be waited through or auto-resumed by the engine, not left
  to a driver that resumes once.

## Progress

- Progress (`2026-12-05T10:05:49Z`): [HAC PR #582](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/582)
  (`230efdffad`) (`hac-flow-self-resume`, READY) merged 2026-12-05: `holon flow-watchdog` classifies run locks and
  resumes orphaned flows (dead driver) from checkpoint (tests `tests/test_flow_watchdog.py`). Remaining for the
  acceptance: in-run bounded recovery from recoverable stage breakages (stranded commits, stale `execution_branch`) with
  fail-closed diagnostics; the "Finish more than you start" invariant still has no check.

## Resolution

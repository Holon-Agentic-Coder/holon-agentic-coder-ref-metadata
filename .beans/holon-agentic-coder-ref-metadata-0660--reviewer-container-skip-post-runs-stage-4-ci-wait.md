---
# holon-agentic-coder-ref-metadata-0660
title: "Reviewer container skip-post runs Stage 4 CI wait and blocks consensus on pending CI"
status: in-progress
type: bug
priority: high
tags:
  - holon-agentic-coder
  - flow
  - stage-4
  - ci
created_at: 2026-12-02T23:00:39Z
updated_at: 2026-12-02T23:24:35Z
---

## Notes

### Evidence (2026-12-02 fifth-merge audit, `HAC #470` iter 2)

- In `todo/flow-hac-restore-why-src-batch2.log` (`2026-12-01T13:29:30Z`–`14:05:57Z`), the reviewer container invoked
  with `--skip-post` (`entrypoint/review_loop.py:790`) called `run_review_loop(..., skip_post=True)`.
- All 3 reviewers voted `APPROVED (critical 0, important 0, nit 0)` with `0` open findings, yet inside the container
  `inspect_ci` (`flow/review/ci_inspection.py:60`) ran `_post_review_gate` -> `settle_pending_ci` (~`30 min`) while
  `unit (macos-latest, shard 2 of 2)` was queued in GitHub Actions, timed out with `ci_green=None`, and wrote
  `Consensus: CHANGES_REQUESTED` (`CI Checks: 16 total, 15 passed, 0 failed, 1 pending`).
- Back on the host, `consensus_blockers` (`flow/review/verdict.py:69`) appended
  `"reviewer container reported ensemble verdict CHANGES_REQUESTED"`, turning `reviewer_objected = True`
  (`flow/review/loop.py:385`).
- Because `reviewer_objected` became `True`, the host bypassed `_post_review_gate` and ran `_fast_probe`
  (`ci_inspection.py:57`), never waiting for `unit (macos-latest, shard 2)` and halting Stage 4 at `14:05:57Z`
  (`review: failed (64.3 min)`,
  `"Autonomous review stopped: CI still pending and not waited for: unit (macos-latest, shard 2 of 2) still running"`).
- Cost on `#470`: **`36.27 min`** iter-2 review + **`54.33 min`** halt-to-resume idle (`14:05:57Z`–`15:00:17Z`) +
  **`1.70 min`** iter-3 full re-review = **`92.4 min`** wasted wall time.

### Proposed Change

1. When `run_review_loop` runs in `--skip-post` container mode (`entrypoint/review_loop.py:790` /
   `flow/review/loop.py`), pass `ci_wait_budget=0` (or skip `_post_review_gate` CI waiting inside the container) so the
   host owns the single `settle_pending_ci` wait.
2. In `flow/review/verdict.py:69` (`consensus_blockers`), do not treat `container_verdict != APPROVED` as a reviewer
   objection when all returned reviewers are `APPROVED` with zero role objections and zero adjudication mismatches (or
   only check `container_verdict` when it reflects an actual reviewer/role failure rather than container-side pending
   CI).
3. Add hermetic tests in `apps/sandbox-executor/tests/flow/review/` verifying that a `--skip-post` container with 3/3
   `APPROVED` reviewers and pending CI does not block host `settle_pending_ci` or halt Stage 4.

### Expected Gain & Cost

- Eliminates double 30-min CI waits and false Stage 4 halts whenever `macos-latest` CI is queued at review completion
  (would have saved **`92.4 min`** on `HAC #470`).
- Cost: small change in `entrypoint/review_loop.py`, `flow/review/loop.py`, `flow/review/verdict.py`, and hermetic
  tests.
- Related: Bean `0478` (reviewer prompt CI clause), Bean `0613` (logging Reviewer 2/3 verdicts).

## Acceptance Criteria

- [ ] A `--skip-post` reviewer container does not block on `settle_pending_ci` when reviewers finish while CI is
      pending.
- [ ] When all reviewers return `APPROVED (0/0/0)` with no role or adjudication objections, the host runs
      `_post_review_gate` and settles CI instead of halting on
      `"reviewer container reported ensemble verdict CHANGES_REQUESTED"`.
- [ ] Hermetic tests pass under `uv run pytest`, `uv run task lint` passes, and self-explaining code holds.

## Resolution

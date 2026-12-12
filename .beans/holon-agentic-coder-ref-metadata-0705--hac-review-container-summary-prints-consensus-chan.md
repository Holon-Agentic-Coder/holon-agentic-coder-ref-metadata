---
# holon-agentic-coder-ref-metadata-0705
title: "HAC: review container summary prints Consensus CHANGES_REQUESTED while 3/3 approved and CI pending"
status: completed
type: task
priority: normal
created_at: 2026-12-04T05:00:28Z
updated_at: 2026-12-07T03:37:04Z
---

## Notes

On PR #570 (bean 0693) review iteration 4, the review container's summary printed "Consensus: CHANGES_REQUESTED" while
all three reviewers had approved and 5 CI checks were still pending; the engine then reached approval once CI passed.
The same run logged "uncommitted changes remain in the worktree after Stage 5", but the worktree was clean when checked
at 2026-12-04T05:00Z, so that warning may also be spurious.

### Audit evidence, 2026-12-05T11:51:47Z

Seen on 6 of 8 coherence flows since 10:03Z (#117, #119, #120, #122, #123, #124 logs): every reviewer APPROVED (0/0/0),
one CI check pending, summary "Ensemble: CHANGES_REQUESTED" and "Consensus: CHANGES_REQUESTED", then approval at
iteration 1 once CI settled (16 to 65 s). No time lost, but coordinators and readiness checks read the line literally
(0719 progress notes quote it), so the misleading verdict costs attention on every flow.

- 2026-12-07T01:55:24Z: Launched HAC flow hac-pending-ci-consensus-verdict (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green HAC main 83ccf7d5.
- 2026-12-07T02:01:04Z: parked: Stage 3 overlap refusal; blocked by PR #634
  (I-1796606795-hac-cc15-nesting4-final/P-1796606822-ANA-G4N/E-1796607100-ANA-G4N/_) on 12 overlapping files
  (review_ensemble.py, review_report.py, flow/review/{verdict,loop_state,posting}.py, flow/calibrate_sync.py,
  benchmark/{held_out_review,held_out_tasks}.py, and tests); resume from checkpoint
  apps/holon-agentic-coder/flow-hac-pending-ci-consensus-verdict/.holon/flow/checkpoint-hac-pending-ci-consensus-verdict.json
  when PR #634 merges or releases the files.
- 2026-12-07T02:35:05Z: Resumed flow hac-pending-ci-consensus-verdict from Stage 1+2 checkpoint
  (antigravity-agent/gemini-4-neon, --no-wait-on-overlap) after HAC PR #634 merged and holon rebuilt to 473d98b1.

## Acceptance

- The review summary reports a distinct pending-CI state (not CHANGES_REQUESTED) when every reviewer approved and CI is
  still running.
- The Stage 5 uncommitted-changes warning names the paths it found, and does not fire on a clean worktree.
- pytest covers both.

## Resolution

Delivered via [PR #635](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/635) and merged into `main`
(`42a0a75275a928ac749a5767e7bf25f4e82b9ecd`, flow `hac-pending-ci-consensus-verdict`,
`antigravity-agent/gemini-4-neon`):

- **Key Architectural Deliverables**:
  - Added `ConsensusVerdict.PENDING_CI = "PENDING_CI"` in
    `apps/sandbox-executor/src/sandbox_executor/review_ensemble.py` when all configured reviewers approve without
    findings, `mergeable` is `True`, and `ci_green is None`, preserving `FAILED` and `CHANGES_REQUESTED` precedence.
  - Propagated `PENDING_CI` (distinct `PENDING CI` report heading, `PENDING_CI` trailer, and non-halting loop
    continuation without falsely posting `CHANGES_REQUESTED`) across `review_report.py`, `flow/review/verdict.py`,
    `flow/review/loop_state.py`, and `flow/review/posting.py`, and updated `benchmark/held_out_review.py` +
    `benchmark/held_out_tasks.py` for red CI (`ci_green=False`) vs pending CI.
  - Added `_dirty_worktree_paths` to `restore_starting_branch` in `flow/calibrate_sync.py` so the Stage 5
    uncommitted-changes warning names exact dirty paths from `git status --porcelain` and never fires on a clean
    worktree.
- **Verification & Tests**:
  - Verified via `pr_readiness.py 635 --record`: `READY` (`head` `d5cd09e8542f486faf6c55f74996beee47af5b2e`, consensus
    `APPROVED` on `cd56dabd`, `18/18` CI checks `SUCCESS`, Stage 5 calibration `calibrate=success` at
    `plans/I-1796608508-hac-pending-ci-consensus-verdict/P-1796608538-ANA-G4N-2_calibration.md`,
    `gates: consensus=ok, calibration=ok, pipeline=ok`).
  - Added/updated hermetic tests in `tests/test_review_ensemble.py`, `tests/flow/review/test_loop_state.py`, and
    `tests/test_calibrate_sync.py`; `uv run task test` (`13560 passed, 8 skipped`) and `uv run task lint` (`mypy` `0`
    issues in `450` source files) passed.
- **Holon Flow Traversal**: All 5 stages (`Intent -> Plan -> Execute -> Review Loop -> Calibration`) completed
  successfully.

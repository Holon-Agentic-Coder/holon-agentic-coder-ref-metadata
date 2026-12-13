---
# holon-agentic-coder-ref-metadata-0904
title:
  "Engine leaves its own pending ledger rows uncommitted, so the next Stage 4 target sync and every resume refuse a
  dirty worktree"
status: completed
type: bug
priority: high
tags:
  - flow
  - stage-4
  - stage-5
  - ledger
created_at: 2026-12-10T05:31:39Z
updated_at: 2026-12-13T22:23:29Z
---

## Notes

2026-12-10T05:31:39Z: bean 0713's flow hac-shallow-w1-calibration (HAC PR #756, worktree
flow-hac-shallow-w1-calibration, log todo/flow-hac-shallow-w1-calibration.log) halted twice on its own ledger fragment
holon-knowledge/ledger/pending/executions/I-1796873442-hac-shallow-w1-calibration.jsonl.

1. 05:20:57Z Stage 5's merged-head CI gate on 57f9fa5 failed (one flaky macOS unit test, bean 0905) and
   flow/review/ci_failure_routing.record_routing appended an ACT-CIROUTE row through record_review_action. Stage 5 never
   committed it: calibrate_sync.restore_starting_branch only logs "uncommitted changes remain in the worktree after
   Stage 5 (...); they are carried over".
2. 05:21:02Z the CI-defect restart entered Stage 4. Its stage_start target sync (target_sync_merge.merge_target) refuses
   any tracked dirty path ("the worktree has uncommitted tracked changes; commit them before the target sync"), and
   review_resume_salvage deliberately excludes engine-owned metadata paths (_unnamed_engine_owned_paths; pinned by the
   engine-owned-ledger-file case in tests/flow/test_review_resume_salvage.py). Stage 4 failed in 6 s with no reviewer or
   resolver run; only its exit then committed the row (29c233f9).
3. merged_head_resume.withdraw_after_rejected_restart then logged "The scoped review of the CI fix on 57f9fa5 did not
   approve" (no review ran: the stage_start failure is reported as a rejected scoped review) and consensus_withdrawal
   appended an ACT-WITHDRAW row after the stage-4-exit commit. The run ended with that row uncommitted again.
4. 05:27:29Z the resume hit the same refusal at flow_start. Every further resume will too, and a hand commit in the flow
   worktree is outside the coordinator's remit.

Related: bean 0513 (Stage 5 branch restore on pending ledger rows, todo) is the same class but covers the Stage 5
checkout, not the Stage 4 sync or the post-exit withdrawal row. Bean 0793 item 1 changes whether a failed Stage 4 pushes
its rows, not whether rows written outside a stage's commit point get committed.

HAC homes: flow/target_sync_merge.py (merge_target), flow/review/ci_failure_routing.py,
flow/review/consensus_withdrawal.py, flow/calibrate_sync.py, flow/review/merged_head_resume.py.

- 2026-12-10T06:00:16Z: Intent drafted (HELD on overlap): todo/intent-0904-hac-engine-ledger-rows-committed.json (slug
  hac-engine-ledger-rows-committed). All 4 acceptance items: target_sync_hooks._sync_after_salvage commits pending
  engine ledger rows (push=False) before flow_start/stage_start syncs; calibrate_sync.restore_starting_branch commits
  them at run exit (Stage 5's own call opts out); review_restart.calibrate_with_review_restart reports a stage_start
  sync failure as such and does not withdraw. 6 files (stages/calibrate.py 350/350). Prototype on HAC main e24677ddd:
  full uv run task test 14898 passed, 10 skipped, 0 failed; task lint green; patch
  todo/prototype-hac-engine-ledger-rows-committed.patch; intent-check Missing none. launch_readiness exit 1:
  review_restart.py and target_sync_hooks.py overlap open draft PR #759 (hac-shallow-w1-flow-exports). Re-verify on main
  after #759 merges. Not launched.
- 2026-12-10T07:10:58Z: Re-validated on HAC main b493beacbb78c0578bcdac63d950da5dc8b0ce54 after #757-#762 merged:
  prototype todo/prototype-hac-engine-ledger-rows-committed.patch applies cleanly (rebased, regenerated); scope
  unchanged (6 files; stages/calibrate.py 350/350). uv run task lint green (shallow wrappers 141/310, mypy clean on 471
  files); full NPM_CONFIG_OFFLINE=true uv run task test 14902 passed, 10 skipped, 0 failed; coverage full_suite updated.
  launch_readiness --bean 0904 exit 0, No overlap for 6 file(s), no Refused; open PRs #763-#766 ledger paths are their
  own per-intent pending fragments (no shared */ledger/ file). Sizing: 6 files, ~266 lines, 1 concern (2 source dirs
  flow/ and flow/stages/, one package); predicted EV 32, P(clean) 0.75, slot-hours 1.5, F3 2.9, F4 6.9. READY, not
  launched.
- 2026-12-10T09:14:14Z: PR #767 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/767), head
  a091ca912c47af32951fe05ca2017655998354d3, review approved (3 reviewers, consensus at iteration 2), calibrated
  (calibrated branch), model claude-opus-5-5, MERGEABLE/CLEAN, all checks green
- 2026-12-10T09:23:34Z: PR #767 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/767), head
  a091ca912c47af32951fe05ca2017655998354d3, approved (review loop consensus), calibrated (calibration report in PR
  diff), model claude-opus-5-5 via claude-agent; CI green, MERGEABLE/CLEAN, not draft
- 2026-12-10T11:50:21Z: PR #767 (merge 1b54be0b8a8417925ddd5a8a79d337b25b14ea46) delivers acceptance items 2, 3 and 4
  and the flow_start/stage_start half of item 1 (target_sync_hooks._committed_engine_ledger_rows). Still open, item 1
  calibrate boundary: _PRE_SYNC_BOUNDARIES is only {FLOW_START, STAGE_START}, so a SyncBoundary.CALIBRATE target sync
  does not commit pending engine ledger rows first (the run-exit commit in restore_starting_branch runs after it). Main
  CI on 1b54be0b: Test - Unit still queued at 11:49Z; engine rebuild not yet run. Bean stays in-progress.
- 2026-12-13T21:19:47Z: Launched hac-commit-pending-ledger-rows on pi-agent / Qwen4-35B-A3B-oQ4e-mtp (3 files, 0
  overlap).
- 2026-12-13T22:02:02Z: HAC PR #810 (hac-commit-pending-ledger-rows, head f2d415e8) READY: 3/3 APPROVED (0/0/0) iter 1,
  calibrated, 18/18 CI green, MERGEABLE/CLEAN.
- 2026-12-13T22:23:27Z: PR #810 merged. All acceptance criteria delivered.

## Acceptance

- [ ] Before any target sync (flow_start, stage_start, calibrate) the engine commits its own pending ledger fragments
      (holon-knowledge/ledger/pending/**, ledger *.jsonl it owns) in a ledger-only commit, then syncs; only non-engine
      tracked edits still block the sync.
- [ ] Every engine ledger row written after a stage's last ledger commit (CI routing in Stage 5, consensus withdrawal
      and the on-hold path after Stage 4 exit) is committed before the run exits, so a halted flow leaves a clean tree.
- [ ] A Stage 4 that fails at stage_start (sync refused, no reviewer ran) is reported as that failure, not as "the
      scoped review of the CI fix did not approve", and does not withdraw consensus on that basis.
- [ ] Tests: a CI-defect restart from Stage 5 with an uncommitted routing row reaches the resolver; a resume of a flow
      whose worktree holds only an uncommitted engine ledger row passes flow_start sync; a non-engine tracked edit still
      blocks.

## Resolution

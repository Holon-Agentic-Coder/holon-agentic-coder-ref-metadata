---
# holon-agentic-coder-ref-metadata-0861
title:
  "Stage 3 resume fails when the partial execution branch exists only locally: it reads refs/remotes/origin/<branch>
  after a failed push"
status: in-progress
type: task
priority: normal
created_at: 2026-12-09T11:02:39Z
updated_at: 2026-12-09T14:35:52Z
---

## Notes

2026-12-09, bean 0856 flow hac-tests-npm-offline: the Mac slept mid Stage 3 with the network down, so the executor's
commit 3279a6152efa on I-1796795864-hac-tests-npm-offline/P-1796795924-CLA-CO5.5/E-1796796137-CLA-CO5.5/_ never reached
origin. The resume logged "not adopting candidate execution branch ... (missing execution summary row)" and then failed:
"git worktree add --detach ... refs/remotes/origin/<that branch>" -> "fatal: invalid reference". Bean 0858's flow, whose
branch had been pushed, adopted its unrecorded branch on the same resume path. The coordinator pushed the local branch
by hand (plain push, engine commits only) and resumed. Bean 0826's flow had the same unpushed branch.

- 2026-12-09T11:21:12Z: Second live case 2026-12-09 (bean 0857 flow hac-quota-ensemble-ends-early): after the sleep the
  resume ran the executor again; it committed locally as E-1796814097-CLA-CO5.5 while the checkpoint still tracked
  E-1796796321-CLA-CO5.5 (no summary row), so the engine refused to adopt it and kept it local. The flow was re-cut as
  hac-quota-ensemble-ends-early-v2 from main. Resume after a dead executor needs one consistent execution id.
- 2026-12-09T12:02:17Z: Audit 2026-12-09T11:58:40Z (docs/ecosystem-audit-report-2026-12-09T11-58-40Z.md): the two pushed
  cases adopted fine (hac-ratchets-config-schema-pin E-1796796109 -> committed as E-1796814234;
  hac-resolver-step-down-sticks E-1796796176 -> E-1796814139), but each resume logs 'not adopting candidate execution
  branch ... (missing execution summary row)' and then, 15-20 s later, 'adopted unrecorded execution branch' for the
  same branch; the first line reads as a failure (it was quoted as one above). Each adoption also commits under a new
  execution id and leaves the dead id's branch on origin with an 'execute: record failure row' commit (E-1796796109,
  -176, -137 remain). Add: one adoption line per branch, and the superseded execution branch is named for the post-merge
  prune. Resumed Stage 3 took 1088.8 s and 1164.2 s against 1400.4 s for the flow that survived the sleep: the resumed
  executor re-ran the full verification step (about 10 min).
- 2026-12-09T12:13:50Z: Slice 1 drafted on HAC origin/main a5a8fb32: todo/intent-0861-hac-first-push-survives-prune.json
  (touch set flow/execution_publish.py, flow/git_refs.py, tests/flow/test_first_push_survives_prune.py new). Confirmed
  cause of the 0856 'invalid reference': publish_with_first_row stages refs/remotes/origin/<branch> and the ledger
  worktree is added at that ref, but another flow's Stage 3 admission ('git fetch --prune origin',
  flow/in_flight_liveness.fetch_origin; 0857's admission at 11:01:13Z, 0856 failed 11:01:18Z) deleted it in between.
  Reproduced in a throwaway detached worktree by running that fetch before the ledger worktree add; fix adds the ledger
  worktree at refs/heads/<branch> via an optional base_ref (git_refs.py lands at exactly 350 lines). 3 new tests pass;
  309 related tests pass; full suite 14612 passed; task lint green. holon intent-check Missing none (exit 1 on advisory
  importer proposals only); launch_readiness exit 0; intent_coverage COVERED. The second live case (one execution id
  across a resume after a dead executor) is a later slice. Not launched.
- 2026-12-09T12:43:34Z: PR #714 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/714), head e153979be,
  review consensus APPROVED (3/3 claude-agent/claude-opus-5-5), calibrated
  (plans/I-1796818542-hac-first-push-survives-prune/P-1796818577-CLA-CO5.5_calibration.md), CI green 18/18,
  MERGEABLE/CLEAN, model claude-opus-5-5
- 2026-12-09T12:49:18Z: Slice 2 drafted on HAC origin/main f1b8ee97 (re-checked on fb5e8073):
  todo/intent-0861-hac-resume-one-adoption-line.json (touch set flow/execution_recovery.py,
  tests/flow/test_resume_adoption_log_lines.py new). A candidate branch with no summary row is logged as handed to the
  unrecorded-branch check instead of 'not adopting', so each branch gets one verdict per resume; a recorded
  non-completed run is still 'not adopting'. Prototype: 4 new tests plus execution recovery and salvage tests pass (41),
  task lint green. intent-check Missing none (advisory only); launch_readiness exit 0; intent_coverage COVERED with the
  slice-1 items excluded as out of scope (first-push slice in flight). Still open for a later slice: one execution id
  across a resume after a dead executor, and naming the superseded execution branch for prune.
- 2026-12-09T13:26:54Z: Slice 1 delivered via HAC PR #714 (merge 9378c53d, slug hac-first-push-survives-prune);
  post-merge prune PRUNED CLEAN. Slice 2 open as PR #715 and one further item remains; bean stays in-progress.
- 2026-12-09T13:52:49Z: PR #715 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/715), head
  6d84892d99a3de527bb1ad62d7585ae3e8a92574; review consensus APPROVED (3/3 claude-agent/claude-opus-5-5, iteration 2
  after one resolver pass on 5d7a86dc); calibrated
  (plans/I-1796820113-hac-resume-one-adoption-line/P-1796820143-CLA-CO5.5_calibration.md, /calibrated branch, EV 41.84
  predicted / 35.83 actual); final head CI all pass; MERGEABLE/CLEAN; model claude-opus-5-5 via claude-agent. Workspace
  survival timing-gate failure on 5d7a86dc was rerun by the wrapper and passed.
- 2026-12-09T14:35:52Z: PR #715 merged 2026-12-09T14:01:38Z (merge 852bee08) delivers slice 2 (one adoption verdict per
  candidate branch). Unchecked item (one execution id across a resume after a dead executor) remains open; bean stays
  in-progress.

## Acceptance

- [ ] Stage 3 resume adopts (or pushes, then adopts) an unrecorded execution branch that exists only locally.
- [ ] A test covers the local-only branch after a failed push.

## Acceptance (slice 1: the first push of a local-only branch survives a concurrent prune)

- Stage 3 resume publishes an unrecorded execution branch that exists only locally, with its superseding row, even when
  another flow runs 'git fetch --prune origin' in the shared repository between staging and the ledger append.
- A first push of a local-only branch that fails leaves no staged refs/remotes/origin/<branch>, and the next resume
  publishes the branch with its row; a test covers the local-only branch after a failed push.
- Every other caller of _append_ledger_row and _append_superseding_execution_row passes the same arguments as today and
  the ledger worktree for them is still added at refs/remotes/origin/<branch>.

## Acceptance (slice 2: one adoption verdict per candidate branch on resume)

- On a Stage 3 resume, a candidate execution branch with commits but no execution summary row is logged once as handed
  to the unrecorded-branch check, never as 'not adopting', so a branch the unrecorded-branch check then adopts has one
  adoption line per resume.
- A candidate execution branch whose run recorded a non-completed status is still logged as 'not adopting candidate
  execution branch ... (non-completed status ...)', exactly as today.

## Resolution

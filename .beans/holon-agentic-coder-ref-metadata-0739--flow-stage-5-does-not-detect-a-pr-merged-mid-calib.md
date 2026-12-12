---
# holon-agentic-coder-ref-metadata-0739
title: "Flow Stage 5 does not detect a PR merged mid-calibration and pushes onto the merged branch"
status: completed
type: task
priority: normal
created_at: 2026-12-05T11:50:39Z
updated_at: 2026-12-07T20:34:35Z
---

## Notes

Seen on coherence PR #124 (flow `coh-split-ab-test-command`): the maintainer squash-merged the PR at 11:47:04Z on head
`e4216b1` while Stage 5 was starting. The calibrate conflict gate then merged origin/main (already holding #124) into
the execution branch and pushed `110556f` and the carry-over ledger commit `39747cf` onto the merged branch at
11:47:09Z, waited 3 min and refused with "CI on merged head ... is unknown (no check run on the head could be read)".
The real cause (PR already merged) is not named; the review ledger rows (`261c7cb`) and the calibration report never
reach main.

- Engine gap confirmed (`2026-12-05T11:57:47Z`): resuming `--from-stage calibrate` repeats the push onto the merged
  branch and the "CI unknown" refusal; resuming `--from-stage review` edits merged #124 (`gh pr view <branch>` returns
  it) instead of opening a PR; standalone `holon calibrate` never pushes or opens a PR. No engine code opens a follow-up
  PR.
- Held for this bean (do not prune): coherence remote branches
  `I-1796470700-coh-split-ab-test-command/P-1796470720-CLA-CO5.5/E-1796470868-CLA-CO5.5/_` (head `39747cf`, holds
  `261c7cb` and `110556f`), `.../P-1796470720-CLA-CO5.5/_`, `I-1796470700-coh-split-ab-test-command/_`, and the worktree
  `apps/holon-coherence/flow-coh-split-ab-test-command` (checkpoint at stage calibrate).
- 2026-12-05T14:16:04Z: Slice 1 flow hac-merged-pr-calib-follow-up launched (claude-agent/claude-opus-5-5) on
  origin/main d2c8d6a52: standalone holon calibrate-follow-up command (AC2) in new files only. AC1 and AC3 deferred to
  slice 2 (files held by flow hac-stage5-merged-pr-finish, bean 0716, which adds the PR-state read); AC4 is the harness
  run after merge.
- 2026-12-05T15:08:48Z: Dedupe (merged-head CI gate refusal "CI on merged head ... is unknown" when a PR merges just
  before Stage 5, coherence #124 / flow coh-split-ab-test-command): covered here by AC1, not a new bean. PR #608
  (bean 0716) fixed only the merged-PR finish path (publish + mergeability probe); slice 1 (flow
  hac-merged-pr-calib-follow-up, plan P-1796480221) touches only new modules and adds the standalone calibrate-follow-up
  command, so the gate in flow/stages/calibrate.py still refuses until slice 2 lands AC1. Slice 2 must make the PR-state
  read run before the merged-head CI gate and the conflict-gate push, so a MERGED PR never reaches the 'CI unknown'
  wait.
- 2026-12-06T13:44:43Z: parked 2026-12-06: blocked by red HAC main aac09d5f (test_calibrate_full_stage5.py 14-day TTL
  failure, repair bean 0778); resume from checkpoint on antigravity-agent/gemini-4-neon once 0778 merges and HAC main is
  green.
- 2026-12-06T20:23:49Z: Unparked and resumed from checkpoint on antigravity-agent/gemini-4-neon after HAC PR #613 merged
  (MAIN GREEN at f0381695, holon/agent-antigravity rebuilt to f0381695).
- 2026-12-06T21:21:23Z: PR #609 ready for maintainer merge: head c207bdeb, consensus APPROVED on d5a7105c, Stage 5
  calibrated (P-1796480221-CLA-CO5.5_calibration.md, EV predicted 34.21, actual 58.72, delta +24.51), 18/18 CI green,
  MERGEABLE/CLEAN, zero docstring/non-# why comment regressions. Note: after merge & rebuild, run holon
  calibrate-follow-up on Coherence #124 (flow-coh-split-ab-test-command) to complete AC4.
- 2026-12-06T21:27:33Z: Post-merge: PR #609 (slice 1, head c207bdeb, Stage 5 calibrated) merged into main at 82456afc.
  Remaining: AC1/AC3 slice 2 (PR-state read before merged-head CI gate and conflict-gate push; open_or_update/gh pr
  checks ignoring MERGED/CLOSED PRs) + AC4 (run holon calibrate-follow-up on Coherence #124).
- 2026-12-06T23:27:30Z: Launched AC4 follow-up: running holon calibrate-follow-up on preserved Coherence #124 worktree
  (flow-coh-split-ab-test-command) against green Coherence main 94e7b768.
- 2026-12-06T23:37:09Z: AC4 follow-up PR #145 opened on Coherence main (42002440, branch
  I-1796470700-coh-split-ab-test-command/.../follow-up): carries #124 Stage 5 calibration report + 14 pending execution
  ledger rows, 12/12 CI green after macOS timing rerun; ready for maintainer merge.
- 2026-12-07T00:11:39Z: AC4 completed via Coherence PR #145 (a15fdc84, holon calibrate-follow-up landing #124 Stage 5
  calibration + 14 execution ledger rows); preserved #124 worktree/branches pruned; AC1/AC3 (HAC slice 2) remain.
- 2026-12-07T12:34:49Z: Fifth-merge audit (2026-12-07T11:55:38Z): HAC #655 (0799, merged 11:18:11Z) failed Stage 5 at
  11:26:03Z in calibrate_sync.py:62 (_fetch_execution_branch) with CalibrationSyncError because origin/I-.../_ was
  deleted on merge while stale local refs/remotes/origin/I-.../_ existed, exiting 1 with calib: [] before _read_pr_state
  ran. Also HAC #658 (0713 s7, merged 11:32:04Z) finished Stage 5 onto /calibrated at 11:43:45Z (calib: [] on PR;
  /calibrated then deleted by post_merge_prune, see 0805). Recommend bump to high and checking PR state on
  _fetch_execution_branch HostRemoteError.
- 2026-12-07T16:05:26Z: Fifth-merge audit (2026-12-07T15-57-19Z): Stage 5 on 5/5 merged PRs (#662, #663, #665, #666,
  #667) finished cleanly prior to merge; recommend bump to high for remaining AC1/AC3 slice.
- 2026-12-07T16:27:50Z: Launched HAC Slice 2 flow hac-stage5-merged-pr-fetch-guard (72bf9aab,
  antigravity-agent/gemini-4-neon, HOLON_TURN_STALL_SECONDS=600, --bean 0739) off green main e5ee26ef.
- 2026-12-07T17:51:41Z: PR #675 (50b07acf) APPROVED 3/3, 18/18 CI green, calibrated EV 71.94/81.89, certified in BATCH
  READY: #664 #668 #670 #671 #672 #673 #674 #675 on e5ee26ef; awaiting human merge.

## Acceptance

- Stage 5 and the review loop's ledger commit check the PR state before anything else. A MERGED PR stops with a clear
  "PR merged before calibration" status, pushes nothing to its branch, and the wrapper state records it.
- Follow-up path for a PR merged before calibration: cut a fresh branch off origin/main, append the pending review
  ledger rows (append only, never rewriting a row), run Stage 5 against the merge commit and the original execution
  branch, and open a new PR into main carrying `plans/<intent>/<plan>_calibration.md` plus the reconciliation and ledger
  rows; CI and mergeability are gated on that new PR, never on the merged one.
- PR lookup by branch (`GitHubAdapter.open_or_update`, `gh pr checks <branch>`) ignores MERGED and CLOSED PRs, so no run
  edits a dead PR or reads its CI.
- First real use: resume `coh-split-ab-test-command` from its checkpoint to land #124's calibration report and review
  ledger rows on coherence main.

## Resolution

All 4 acceptance items delivered across
[HAC PR #609](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/609) (`82456afc`, Slice 1),
[COH PR #145](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/145) (`a15fdc84`, AC4 follow-up on Coherence
`#124`), and [HAC PR #675](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/675) (`52af21e4`, Slice 2):

- **Key Architectural Deliverables**: Added standalone `holon calibrate-follow-up` (`#609`), landed `#124` Stage 5
  calibration and pending execution ledger rows (`COH #145`), and added the Stage 5 PR-state / fetch guard in
  `flow/calibrate_sync.py` (`_fetch_execution_branch` raising `CalibrationSyncError` before `_read_pr_state`) plus
  `flow/github/adapter.py` ignoring `MERGED` and `CLOSED` PRs on branch lookup (`#675`).
- **Verification & Tests**: Added hermetic tests in `tests/test_calibrate_sync.py` and
  `tests/flow/github/test_adapter.py`. `pr_readiness` (`--record`) for `#675`: `READY` on head `50b07acf`, consensus
  `APPROVED` on `311d362f`, 18/18 CI `SUCCESS`.
- **Holon Flow Traversal**: All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed for both
  slices; `#675` Stage 5 calibration `success`
  (`plans/I-1796659436-hac-stage5-merged-pr-fetch-guard/P-1796659465-ANA-G4N_calibration.md`).

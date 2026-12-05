---
# holon-agentic-coder-ref-metadata-0739
title: "Flow Stage 5 does not detect a PR merged mid-calibration and pushes onto the merged branch"
status: in-progress
type: task
priority: normal
created_at: 2026-12-05T11:50:39Z
updated_at: 2026-12-05T15:08:48Z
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

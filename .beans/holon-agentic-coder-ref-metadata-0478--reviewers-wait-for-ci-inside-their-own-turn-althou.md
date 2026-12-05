---
# holon-agentic-coder-ref-metadata-0478
title: "Reviewers wait for CI inside their own turn although the engine already gates on CI"
status: completed
type: bug
priority: normal
tags:
  - flow
  - stage-4
  - review
  - ci
  - holon-agentic-coder
created_at: 2026-11-26T05:25:00Z
updated_at: 2026-12-05T14:48:54Z
---

## Problem

The reviewer prompt makes each of the three reviewers verify CI before approving:
`holon-config/prompts/review_loop.template.md:19` ("every CI check passes (`gh pr checks` or the local test suite"). The
engine already owns that gate after the reviewers return (`flow/review/loop.py:388-410`: registration wait, then
`settle_pending_ci`). So on every approving iteration the three reviewer sessions sit in their turn until the pipeline
on the head finishes.

## Evidence

Evidence: flow time audit of 2026-11-26 (git-ignored `todo/flow-time-audit-2026-11-26.md`, scripts and data in
`todo/flow-time-audit-2026-11-26/`), sample PRs #296 to #316 of holon-agentic-coder.

- On all 11 approving iterations in the sample the ensemble container returned 2 to 30 s after the last CI job on the
  reviewed head finished (for example #311 01:59:49 vs CI end 01:59:32; #313 03:28:22 vs 03:28:15; #314 03:58:33 vs
  03:58:31; #309 05:57:32 vs 05:57:26; #316 04:55:56 vs CI end on its head).
- Approving iterations take 6.5 to 10.3 min; blocked iterations of the same flows take 2.8 to 4.8 min (median 3.9 min).
  The difference (median 5.8 min per flow, 58 min over 9 flows) is three agent sessions idling on CI.
- The engine's own CI wait right after them settles in 1 to 3 s, because the reviewers already waited.
- In #308 four blocked iterations carried a reviewer "CI role CHANGES" vote while CI was still pending or the host test
  run (`review_local`) had failed, so the reviewer-side CI check also produces blockers on CI noise the engine gate
  already handles.

## Proposed change

1. Reviewers judge the diff only: drop the CI clause from the reviewer approval rule and the CI role from the reviewer
   verdict; the engine's post-review CI gate stays the single CI authority (it already withdraws consensus on a red
   head).
2. Pass the current CI state to reviewers as information only (a failing check's log excerpt is still useful context).
3. Optionally start Stage 5 preparation (calibration report generation) while the engine waits on the final head's CI.

## Acceptance

- Reviewers judge the diff only: the reviewer approval rule in the review prompt (and its in-code twin) no longer asks a
  reviewer to check CI, the reviewer turn contract tells reviewers not to run, wait on or vote on CI checks and not to
  activate a CI role, and the engine's post-review CI gate stays the single CI authority for consensus.
- Tests pin the new reviewer CI rule in the markdown prompt, the scaffold twin and the reviewer turn contract, and
  `uv run pytest` and lint stay green with module budgets unchanged.

## Out of scope

Out of scope here (follow-ups if still wanted): passing the CI state to reviewers as information (point 2) and starting
Stage 5 preparation during the final CI wait (point 3); both need engine changes in the review loop.

## Expected gain

About 5.8 min x 3 agent sessions (about 17 agent-minutes) per flow, fewer quota stops (limit waits are flow time), and
no blocked iterations from a reviewer's CI vote. Wall time per flow changes little (the CI gate still bounds the
approving iteration) unless point 3 is done.

## Cost

Small: prompt change and verdict parsing in the review container; tests for the verdict.

## Notes

- Related: Bean 0407 (review rerun only when the reviewable diff changes), Bean 0400 (shorter pipeline sets the
  approving iteration), Bean 0450 (`review_local` host runs).

Audit 2026-12-04T05:24:59Z: Stage 4 review iteration 1 on claude-opus-5-5 took 27m (#569), 23m (#570), 45m (#572, ended
in a flaky resolver pre-push halt), 45m (#573), 52m (#574), 14m (#575), 11m (#576); median HAC flow wall rose 45.4m ->
~114m in this wave. Review time is now the largest working-time step.

parked 2026-12-05T11:03:17Z: blocked by PR #597 (main-red fix, bean 0727) on
apps/sandbox-executor/tests/flow/review/test_loop_modules.py; resume from checkpoint when #597 merges:
`python3 .agents/skills/holon_flow/scripts/run_holon_flow.py todo/intent-0478-hac-reviewers-skip-ci-wait.json --target-worktree apps/holon-agentic-coder/main --agent claude-agent --model claude-opus-5-5 --no-wait-on-overlap --checkpoint apps/holon-agentic-coder/flow-hac-reviewers-skip-ci-wait/.holon/flow/checkpoint-hac-reviewers-skip-ci-wait.json`.
Stage 3 attempt 1 (E-1796465305) did the five in-scope edits (prompt, scaffold twin, reviewer_contract, two tests; 12971
passed) but also patched the known main-red (test_loop_modules.py, flow_export_map.py, lazy_exports.json) out of scope;
the touch-set guard sent it back to Stage 2, whose re-plan P-1796468048 widened the touch set to test_loop_modules.py
and so hit #597. After #597 merges those edits should become no-ops; check the PR diff carries none of them. Both
container exits also hung ~13 min in Docker "Dead/removing" state (bean 0733).

resumed 2026-12-05T12:47:03Z: #597 and #598 merged, HAC main green at d2c8d6a. Resuming with --from-stage plan on the
checkpoint (adopts P-1796468048; Stage 3 refreshes the plan onto origin/main, so the conditional baseline repair in its
Step 6 should be a no-op). Runner claude-agent/claude-opus-5-5. The PR diff must carry no edits to test_loop_modules.py,
flow_export_map.py, lazy_exports.json, flow/review/workspace.py or tests/test_flow_default_branch_worktree.py; checked
before Stage 4.

- 2026-12-05T13:12:13Z: completed: PR #600 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/600) resumed
  from plan; Stage 3 refreshed onto origin/main d2c8d6a and touched only the 5 scoped files (no main-red files).
  Consensus 3/3 at review iteration 1 (0 critical/important/nit), final head CI green, calibrated (EV predicted 52.78,
  actual 63.71), MERGEABLE/CLEAN. Awaiting maintainer merge.

## Resolution (merged)

Delivered via [PR #600](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/600), merged into `main`
(`22cf877`) on 2026-12-05 in the #599-#607 sweep.

- **Deliverables**: Reviewer approval rule no longer asks reviewers to check CI (review_loop.template.md, scaffold twin,
  review_ensemble reviewer contract); engine post-review CI gate stays the single CI authority; pinned by
  test_prompt_templates.py and test_review_ensemble.py. Acceptance met; points 2-3 out of scope.
- **Verification**: consensus approval and Stage 5 calibration recorded in the notes above; batch readiness for the
  sweep recorded (harness e48ccd1).
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed.

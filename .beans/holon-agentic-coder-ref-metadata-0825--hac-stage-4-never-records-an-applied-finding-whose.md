---
# holon-agentic-coder-ref-metadata-0825
title:
  "HAC Stage 4 never records an applied finding whose fix is already committed, so a 3/3 APPROVED loop halts
  no-convergence"
status: completed
type: bug
priority: high
tags:
  - hac
  - stage-4
created_at: 2026-12-08T10:46:43Z
updated_at: 2026-12-09T03:37:47Z
---

## Notes

Found resuming bean 0814 (flow `hac-ci-startup-failure-detect`, HAC PR #681) on 2026-12-08.

### Evidence

- The iteration-1 resolver fixed Testing nit `R1-F1` but its pre-push test run failed on an unrelated registry TLS
  error, so the fix stayed uncommitted. A resume then refuses at `flow_start` (`flow/target_sync_merge.py:159`: "the
  worktree has uncommitted tracked changes; commit them before the target sync"), so the fix had to be committed outside
  a resolver push (`66c42c3a`).
- Iterations 2, 3 and 4 each returned 3/3 APPROVED (0/0/0) with green head CI, and each was blocked by
  `flow/review/verdict.py:93`: "2 finding(s) without a resolver outcome (applied with a commit or rejected with a
  reason): R1-F1, FIND-CI-001".
- Each resolver pass answered both findings `disposition: applied` with evidence naming the existing commit and a
  passing `uv run task test` (13969 passed), but had no diff to push. `flow/review/carried_findings.py`
  `resolve_carried_first` counts an `applied` disposition only when `outcome.pushed`, and `_clear_stale_ci_finding`
  clears a stale `FIND-CI-*` only when every carried finding is a CI finding.
- The loop halted at iteration 4: "finding set unchanged across 3 consecutive iterations with no diff change (rejected:
  no-convergence)". Three full ensemble reviews and three resolver passes (about 35 min) were spent on a change every
  reviewer had approved.

### Proposed Change

1. On resume, the engine salvages a halted resolver's uncommitted in-scope edits itself as a resolver commit bound to
   the findings it answered (see bean 0432), instead of refusing the target sync.
2. An `applied` disposition on a clean tree counts as decided when the reviewers no longer raise the finding on the
   current head and head CI is green (or when the resolver names an existing commit on the branch that touches the
   finding's path); a stale `FIND-CI-*` is cleared on green CI even when other carried findings exist.
3. A consensus of 3/3 APPROVED with green CI is never ended as `no-convergence` solely on carried bookkeeping.

Related: 0432, 0681, 0722, 0630.

- 2026-12-08T11:05:29Z: Backfill readiness (HAC origin/main dc6692f9): skipped, not launched. Acceptance items
  undelivered (carried_findings._stamp_clean_tree_applied still returns unstamped when last_reviewed_head equals the
  head; _clear_stale_ci_in_loop still needs every carried finding to be FIND-CI). The change reverses behaviour pinned
  by tests/flow/review/test_carried_finding_clean_tree.py
  (test_clean_tree_carried_applied_blocks_approval_on_same_reviewed_head,
  test_mixed_multi_ci_and_code_carried_findings_do_not_auto_clear,
  test_in_loop_preserves_carried_finding_when_mixed_or_ci_not_green), a file in the plan touch set of live flow
  hac-s4-diffgate-reuse-v2 (bean 0810); launch_readiness exit 1 on it. For the brief after 0810 merges:
  carried_findings.py is 339 of 350 lines so the intent must name a new module (plus flow/lazy_exports.json if it has
  public names), the consensus call site is loop_iteration.py:213, and the resume salvage item lives in
  flow/target_sync_hooks.py at_flow_start and flow/target_sync_merge.py merge_target.
- 2026-12-08T13:23:25Z: Readiness on HAC origin/main e400dc51 (throwaway detached worktree only): sliced. Slice 1 =
  acceptance item 2 (applied with no diff must not block consensus); flow hac-s4-settle-applied-green-ci. Design: the
  pre-iteration clean-tree stamp is deferred, not dropped: carried_findings._stamp_clean_tree_applied records answers
  given on a head that differs from last_reviewed_head while CI is not yet green, and the existing in-loop call
  carried_findings._clear_stale_ci_in_loop settles them (new leaf module flow/review/carried_settlement.py) once CI is
  green and all 3 reviewers approve cleanly. loop_iteration.py is NOT touched (349 lines;
  tests/flow/review/test_loop_modules.py needs it strictly below 350, so the earlier hint to edit its call site was
  wrong). A first prototype that settled every unpushed applied answer broke the pinned every-finding-needs-an-outcome
  tests (test_loop_gates_and_ci.py TestEveryFindingNeedsAResolverOutcome, test_review_carried_findings.py) and was
  dropped; same-head unpushed answers keep blocking. Prototype of the launched design: full suite 14089 passed, only
  test_clean_tree_carried_applied_blocks_approval_when_ci_not_green (2 cases, in scope) changes; ratchet and export-map
  tests green; the bean 0814 scenario (carried R1-F1 + FIND-CI-001, pre-pass CI red, loop CI green) approves in 1 pass.
  intent-check Missing: none; launch_readiness exit 0. Left for later slices of this bean: (a) acceptance item 1, resume
  salvage of a halted resolver's uncommitted edits (flow/target_sync_hooks.py at_flow_start, flow/target_sync_merge.py
  merge_target); (b) clearing a stale FIND-CI-* on green CI while other carried findings stay unanswered. Runner:
  claude-agent / claude-fable-5-2 per coordinator-relayed maintainer switch of 2026-12-08 (antigravity out of quota).
- 2026-12-08T14:46:05Z: Flow hac-s4-settle-applied-green-ci (slice 1, acceptance item 2) completed all 5 stages on
  claude-agent / claude-fable-5-2: HAC PR #692, head 7d098fd6, Stage 4 APPROVED 3/3 at iteration 2 (iteration 1: one
  Important from reviewer 1, awaited answers matched by bare id; resolver pushed efcdcb99 matching by finding
  signature), calibration plans/I-1796736246-hac-s4-settle-applied-green-ci/P-1796736276-CLA-CF5.2_calibration.md in the
  PR diff (EV predicted 60.19, actual 60.58), CI green on the final head, MERGEABLE/CLEAN, no docstrings or non-why
  comments in the diff. Awaiting maintainer merge. Bean stays open after the merge for the later slices: resume salvage
  of a halted resolver's uncommitted edits (acceptance item 1) and clearing a stale FIND-CI-* while other carried
  findings stay unanswered.
- 2026-12-08T22:18:34Z: PR #692 (slice 1, flow hac-s4-settle-applied-green-ci, acceptance item 2) merged into main as
  b9650fe8; pr_readiness --record: head 7d098fd61bbf4d42a020abf92e6dbfdf6e4a220c, APPROVED on ad4768cc, Stage 5
  calibration present, 18/18 merge-time checks SUCCESS, no outstanding gates; post_merge_prune PRUNED CLEAN; role images
  rebuilt and holon reinstalled from bc9eec7d. Bean stays in-progress. Remaining: (a) acceptance item 1, resume salvage
  of a halted resolver's uncommitted in-scope edits (flow/target_sync_hooks.py at_flow_start, flow/target_sync_merge.py
  merge_target); (b) clearing a stale FIND-CI-* on green CI while other carried findings stay unanswered; hermetic tests
  for both. Not launched by this post-merge run.
- 2026-12-08T23:50:37Z: Slice 2 drafted on HAC origin/main bc9eec7d: todo/intent-0825-hac-s4-resume-salvage-edits.json
  (touch set flow/target_sync_hooks.py, flow/review_resume_salvage.py new, tests/flow/test_review_resume_salvage.py
  new). Design: at a REVIEW flow start the engine commits and pushes a halted resolver's uncommitted paths that lie
  inside the plan touch set before the target sync; anything tracked outside it keeps today's merge_target refusal. Not
  prototyped. Companions not added: the five tests importing target_sync_hooks keep passing because only REVIEW at
  FLOW_START changes and no test pins the refusal text. Left for later: binding the salvage commit to findings; clearing
  a stale FIND-CI beside unanswered findings. launch_readiness exit 1 only on the solo whole-tree-ratchet flow
  hac-complexity-final-s5b (it holds the scan roots until it lands); exit 0 with --exclude-slug
  hac-complexity-final-s5b. holon intent-check: Missing none, no violation, exit 1 on advisory companion proposals only;
  intent_coverage COVERED (todo/intent-coverage-0825.json). Pairwise disjoint from the other nine drafted HAC intents.
  Not launched.
- 2026-12-09T00:50:42Z: Slice 2 (flow hac-s4-resume-salvage-edits): intent re-validated on HAC origin/main 8a937b51 in a
  throwaway detached worktree (holon intent-check Missing: none, 5 advisory companions as before; launch_readiness exit
  0, no open PRs; main CI green). Main moved only in scripts/check_no_harness_references.py,
  tests/test_complexity_gate.py, docs/architecture.md and PR #694 artefacts, none in the touch set: intent unchanged.
  Launching on claude-agent / claude-fable-5-2 with HOLON_TURN_STALL_SECONDS=600.
- 2026-12-09T03:22:53Z: PR #702 ec9d5add head, review approved 3/3 (opus-5-5 after fable quota step-down), calibrated,
  CI green, MERGEABLE/CLEAN, awaiting maintainer merge
- 2026-12-09T03:25:48Z: Live case 2026-12-09 (bean 0829 flow): halted resolver left 4 tracked files dirty, blocking
  resume; coordinator saved the patch and restored the tree by hand. Salvage would have applied here.
- 2026-12-09T03:37:47Z: Slice 2 (resume salvage of a halted resolver's uncommitted in-scope edits) merged as PR #702,
  main bbf2d221; slice 1 (applied-with-no-diff does not block consensus) merged as PR #692, main b9650fe8. Both
  acceptance sections are delivered, so the bean is completed.

## Acceptance

- A resume after a resolver pre-push halt with uncommitted in-scope edits reaches consensus without a hand commit.
- A carried finding answered `applied` with no new diff, no longer raised by any reviewer and with green head CI, does
  not block consensus.
- Hermetic unit tests cover both cases; `uv run pytest` and `uv run task lint` pass.

## Acceptance (slice 2: resume salvage of a halted resolver's uncommitted in-scope edits)

- A resume after a resolver pre-push halt with uncommitted in-scope edits reaches the review loop without a hand commit:
  the engine commits and pushes the edits before the flow-start target sync; a hermetic test covers it on a real
  temporary repository.
- Uncommitted tracked changes outside the plan touch set are never committed and the flow start is refused with the same
  message as today; a test covers it.
- Hermetic unit tests cover the salvage, the refusal, the untracked-file rules, the dry run and the stages that never
  salvage.
- apps/sandbox-executor/tests/flow/test_target_sync.py and apps/sandbox-executor/tests/flow/test_resume_guard.py pass
  unchanged, and apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.json is byte-identical.
- uv run pytest and uv run task lint pass.

## Resolution

Delivered via [PR #692](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/692) (merged as `b9650fe8`,
acceptance item 2: an applied carried finding with no new diff no longer blocks consensus) and
[PR #702](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/702) (merged into `main` as `bbf2d221`, slice
2: a resume salvages a halted resolver's uncommitted in-scope edits before the flow-start target sync):

- **Key Architectural Deliverables**: the clean-tree applied answer settles once CI is green and the reviewers approve;
  the resume salvage commits and pushes in-scope edits at REVIEW flow start; out-of-scope tracked edits keep the
  refusal.
- **Verification & Tests**: hermetic tests for both slices; CI green on the merged heads (`pr_readiness --record`: 18/18
  SUCCESS on #692 and #702).
- **Holon Flow Traversal**: both slices completed all 5 stages on claude-agent / claude-fable-5-2 (Stage 4 consensus 3/3
  APPROVED, Stage 5 calibration present).

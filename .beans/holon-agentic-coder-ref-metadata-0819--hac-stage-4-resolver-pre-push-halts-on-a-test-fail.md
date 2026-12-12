---
# holon-agentic-coder-ref-metadata-0819
title: "HAC Stage 4 resolver pre-push halts on a test failure the engine itself classified pre-existing"
status: completed
type: bug
priority: high
tags:
  - hac
  - flow
  - stage-4
  - resilience
created_at: 2026-12-08T10:12:38Z
updated_at: 2026-12-08T22:18:35Z
---

## Notes

Logged by the session-start self-improvement audit (`docs/ecosystem-audit-report-2026-12-08T10-08-58Z.md`). Target:
`holon-agentic-coder` (through the Holon flow only). Child slice of `0813` (root-cause classification of test failures);
the environmental trigger itself is `0817`.

- **Evidence:** in `todo/flow-hac-ci-startup-failure-detect.log` (bean `0814`, PR `#681`) the Stage 3 test run failed
  only
  `apps/sandbox-executor/tests/test_formatting.py::test_pr_586_paragraph_reaches_a_fixed_point_under_the_resolved_prettier`
  (npm `UNABLE_TO_VERIFY_LEAF_SIGNATURE`), the engine recorded
  `Test failure blocked: test failure pre-existing (blocked): pre-existing failure, not caused by this change`
  (`ACT-1796682711-ee9dc77f`) and Stage 3 completed `success` (`13,941` passed, `1` failed).
- In Stage 4 the same test failed the resolver pre-push run (`1 failed, 13942 passed, 8 skipped in 291.73s`); the engine
  again logged `Test failure classification: pre-existing` (`ACT-1796684573-8e1b038f`) and then halted:
  `Halting review loop at iteration 1: resolver failed: Resolver pre-push test failed (exit code 1)`. The resolver's fix
  for the one real nit (`test_calibrate_final_head_ci.py`) was left uncommitted in the worktree and the PR stayed draft
  at `2/3 APPROVED`.
- **Inconsistency across flows:** `todo/flow-hac-s4-capacity-cancel-reruns.log` (bean `0815`, PR `#680`) carried the
  identical pre-existing failure in its Stage 3 evidence and was approved `3/3` and merged, while on `#681` reviewer 1's
  Testing role returned `CHANGES` for `CI checks failed in iteration 1: local_tests` on that same failure.
- **Cost:** `30.7 min` of Stage 4 (`14.7 min` ensemble + `15.3 min` resolver incl. a `291.7 s` test run) ended in a halt
  with no pushed head; PR `#681` is parked until `0817` lands.
- **Proposed change:** the resolver pre-push gate applies the same classification Stage 3 already applies: a failing
  test whose id is already recorded as pre-existing for this execution (same failure signature, red on the base check,
  file untouched by the diff) does not block the push or halt the loop; it is recorded, surfaced in the PR evidence, and
  excluded from the Testing-role verdict input. Any new or changed failing test still halts or returns to the resolver
  as today.
- **Expected gain:** an environmental or base-red test no longer discards a finished resolver turn; saves one halted
  Stage 4 (`~30 min`) plus a manual resume per affected flow.
- **Cost:** one flow touching the resolver pre-push gate and the Testing-role evidence input, with hermetic tests.
- 2026-12-08T10:27:31Z: Slice 1 launched as HAC flow hac-resolver-preexisting-pass (antigravity-agent/gemini-4-neon,
  --bean 0819) off green main f238db02: resolver pre-push gate clears a pre-existing-only failure (base-matched
  signature, test files untouched), entrypoint/resolver_test_failure.py + test_failure_classify.py +
  test_failure_loop.py and tests; file-disjoint from 0810/0814/0816/0817/0820/0424 (launch_readiness exit 0,
  intent-check proposals review_loop.py/conftest.py left out on purpose: gate already accepts a cleared verdict).
  Acceptance item 2 (Testing-role reviewer input marks pre-existing failures) is slice 2: needs
  flow/review/local_tests.py, flow/test_evidence.py, entrypoint/executor_test_run.py and reuses this slice's helper, so
  it runs after this slice merges.
- 2026-12-08T11:15:25Z: Slice 1 flow hac-resolver-preexisting-pass completed all 5 stages: HAC PR #684 (head deb7f441)
  3/3 APPROVED at iteration 1, Stage 5 calibrated
  (plans/I-1796725671-hac-resolver-preexisting-pass/P-1796725699-ANA-G4N_calibration.md, EV predicted 63.62 / actual
  67.0), CI 18/18 green, MERGEABLE/CLEAN; awaiting maintainer merge. Delivers acceptance items 1, 3, 4, 5. Item 2
  (Testing-role reviewer input marks pre-existing failures) remains for slice 2 after #684 merges:
  flow/review/local_tests.py, flow/test_evidence.py, entrypoint/executor_test_run.py, reusing
  changed_paths_since_merge_base / failing_files_untouched / signatures_match_base from test_failure_classify.py.
- 2026-12-08T12:38:04Z: PR #684 (slice 1, flow hac-resolver-preexisting-pass) merged into main as 5ef90b91 (GitHub
  mergedAt 2026-12-08T12:24:06Z); pr_readiness --record: head deb7f441e424547e197661b17b260248c979d8b8, APPROVED on
  f9debe06, Stage 5 calibration present, 18/18 merge-time checks SUCCESS, no outstanding gates; push-to-main CI on sweep
  head 4aa9dc52 MAIN GREEN; post_merge_prune PRUNED CLEAN; role images rebuilt and holon reinstalled. Delivered: the
  resolver pre-push gate clears a failure that is pre-existing on the base with the same signature and whose test files
  the change does not touch (resolver_test_failure._pre_existing_cleared;
  test_failure_classify.changed_paths_since_merge_base / failing_files_untouched / signatures_match_base), acceptance
  items 1, 3, 4, 5. Bean stays in-progress for slice 2 (acceptance item 2: the Testing-role reviewer input marks
  pre-existing failures): flow/review/local_tests.py, flow/test_evidence.py, entrypoint/executor_test_run.py, reusing
  the slice 1 helpers; not launched by this post-merge run.
- 2026-12-08T12:48:32Z: Slice 2 launching as HAC flow hac-testing-preexisting-mark (antigravity-agent/gemini-4-neon,
  --bean 0819) off green main 4aa9dc52: Testing-role input marks pre-existing-only failures (acceptance item 2; items 1
  and 3 excluded as delivered by PR #684). Scope (all REQUIRED): entrypoint/test_failure_classify.py (shared decision),
  resolver_test_failure.py (uses it, pure move), executor_test_run.py (Stage 3 marker), flow/test_evidence.py (carry),
  flow/review/local_tests.py (gate) plus 7 test files incl. tests/flow/stages/test_plan_decision.py (exact payload key
  set; measured in a throwaway detached worktree: adding the keys fails only that test, 14037 passed). File-disjoint
  from PR #689 (no shared file; lazy_exports.json untouched by design), 0383 and 0832; no ratchet path, no budget file;
  flow->entrypoint import sites stay 15 (name added to existing import statement). intent-check Missing none (20
  advisory companions left out: no behaviour change needs them); launch_readiness exit 0.
- 2026-12-08T12:56:09Z: parked 2026-12-08: slice 2 flow hac-testing-preexisting-mark parked_quota at Stage 3 (no PR):
  antigravity-agent/gemini-4-neon account-wide quota exhausted ('Plan execution failed with exit code 3 (quota (resets
  2026-12-13T10:28Z): account-wide)') 1.6 min into execute, after Stage 1 (16 s) and Stage 2 (3.8 min, plan
  P-1796734167-ANA-G4N, EV 68.39, Touch Set lists all 12 scope files). Account-wide, so the gemini ladder cannot help;
  no cross-runner switch without the maintainer. Worktree apps/holon-agentic-coder/flow-hac-testing-preexisting-mark,
  branches I-1796734139-hac-testing-preexisting-mark/P-1796734167-ANA-G4N/E-1796734417-ANA-G4N/_ (step 1 commit 68bac9c7
  plus failed-run commits) and checkpoint kept. Resume from checkpoint (never a fresh launch) after 2026-12-13T10:29Z,
  or earlier on a maintainer-approved runner: run_holon_flow.py todo/intent-0819-hac-testing-preexisting-mark.json
  --checkpoint
  apps/holon-agentic-coder/flow-hac-testing-preexisting-mark/.holon/flow/checkpoint-hac-testing-preexisting-mark.json.
  Holds files: entrypoint/test_failure_classify.py, resolver_test_failure.py, executor_test_run.py,
  flow/test_evidence.py, flow/review/local_tests.py and 7 test files.
- 2026-12-08T13:00:31Z: Slice 2 flow hac-testing-preexisting-mark resumed from its checkpoint (no fresh launch) on
  claude-agent/claude-fable-5-2 with HOLON_TURN_STALL_SECONDS=600 (maintainer-approved runner switch 2026-12-08;
  antigravity out of quota account-wide until 2026-12-13T10:28Z). The wrapper accepted the early resume with
  --agent/--model/--checkpoint; state file not edited by hand. Re-enters Stage 3 on the kept plan P-1796734167-ANA-G4N.
- 2026-12-08T13:37:08Z: Slice 2 resume: Stage 3 completed on claude-agent/claude-fable-5-2 in 21.3 min, continuing the
  partial work; execution branch I-1796734139-hac-testing-preexisting-mark/P-1796734167-ANA-G4N/E-1796735794-CLA-CF5.2/_
  (10 paths). Stage 4 review loop started.
- 2026-12-08T14:34:45Z: Slice 2 flow hac-testing-preexisting-mark completed all 5 stages after the checkpoint resume on
  claude-agent/claude-fable-5-2: HAC PR #691, head 99fa0dea, Stage 4 APPROVED 3/3 at iteration 2 (iteration 1: 1
  Important + 2 Nits, all resolved by the resolver; no stall-budget error), Stage 5 calibrated
  (plans/I-1796734139-hac-testing-preexisting-mark/P-1796734167-ANA-G4N_calibration.md, EV predicted 68.39, actual
  69.48), CI green on the final head, MERGEABLE/CLEAN. Diff holds 10 of the 12 scope files
  (test_resolver_pre_existing.py and test_review_local_tests.py unchanged), no file outside scope, no docstrings or
  non-why comments in the Python diff. Awaiting maintainer merge; bean stays in-progress until post-merge.

## Acceptance

- A resolver pre-push failure consisting only of tests already classified pre-existing for the execution (matching
  failure signature, untouched by the diff) does not halt Stage 4: the resolver commit is pushed and the loop continues.
- The Testing-role reviewer input marks such failures as pre-existing so the same base failure yields the same verdict
  on every flow.
- A new failing test, or a pre-existing test whose file the diff touches, still blocks the push.
- Hermetic tests cover the three cases; `uv run pytest` and `uv run task lint` pass.
- No docstrings and no explanatory comments; only `# why:` comments where the code cannot show the reason.

## Resolution

Delivered in two slices, both merged into `main`:
[PR #684](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/684) (`5ef90b91`) and
[PR #691](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/691) (`4fc6925a`).

- **Key Architectural Deliverables**: slice 1 (#684) makes the resolver pre-push gate clear a failure that is
  pre-existing on the base with the same signature and whose test files the change does not touch (acceptance items 1,
  3, 4, 5). Slice 2 (#691) moves that decision into `entrypoint/test_failure_classify.py` as the shared classification,
  has Stage 3 (`executor_test_run.py`) mark pre-existing-only failures, carries the mark through `flow/test_evidence.py`
  and has the Testing-role gate (`flow/review/local_tests.py`) read it, so the same base failure yields the same verdict
  on every flow (acceptance item 2).
- **Verification & Tests**: hermetic tests in both PRs; `pr_readiness.py --record` for #691: head
  `99fa0dea7b5d8a4ae942aaa53fa8ded6d56a358b`, APPROVED on `26833daf`, Stage 5 calibration present
  (`plans/I-1796734139-hac-testing-preexisting-mark/P-1796734167-ANA-G4N_calibration.md`), 18/18 merge-time checks
  SUCCESS, no outstanding gates.
- **Holon Flow Traversal**: both flows (`hac-resolver-preexisting-pass`, `hac-testing-preexisting-mark`) completed all 5
  stages; slice 2 finished after a checkpoint resume on `claude-agent` / `claude-fable-5-2`.

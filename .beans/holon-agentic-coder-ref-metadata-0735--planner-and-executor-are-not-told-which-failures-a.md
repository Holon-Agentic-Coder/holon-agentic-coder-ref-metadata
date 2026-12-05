---
# holon-agentic-coder-ref-metadata-0735
title: "Planner and executor are not told which failures are pre-existing main-red and out of scope"
status: todo
type: feature
priority: high
tags:
  - self-improvement
  - flow
  - stage-3
created_at: 2026-12-05T11:02:47Z
updated_at: 2026-12-05T11:51:51Z
---

## Notes

### Symptom

On 2026-12-05 HAC `main` was known red (bean 0727, critical, in progress: `test_loop_modules.py` imports the removed
`flow.lazy_exports_review`), and flow `hac-main-red-batch-fix` was already fixing it. Flow `hac-reviewers-skip-ci-wait`
(bean 0478, prompt and reviewer-contract change) ran Stage 3 from 10:08:24Z; its executor saw the red tests and "fixed"
them, editing `apps/sandbox-executor/src/sandbox_executor/flow_export_map.py` and
`apps/sandbox-executor/tests/flow/review/test_loop_modules.py` (and `flow/lazy_exports.json`). At 10:53:57Z the engine
logged "the execution changed 2 file(s) outside the plan's touch set ... the plan returns to Stage 2 to widen its touch
set" and started re-plan attempt 1 of 2 (`todo/flow-hac-reviewers-skip-ci-wait.log`, lines 117 to 143). The guard
worked, but the run lost a 32-minute executor turn, a re-plan, and now risks widening the touch set into another flow's
files (overlap with `hac-main-red-batch-fix`).

### Cause

Nothing tells the planner or executor that a failing test is pre-existing on the base. The engine classifies
pre-existing failures only after the fact (`entrypoint/test_failure_classify.py` `FailureClass.PRE_EXISTING`, and
`test_failure_record.py` blocks them in the resolver), and the harness knows main is red (`main_ci_check` HOLD, an open
critical main-red bean), but neither reaches the Stage 2 or Stage 3 prompt. An executor that runs the full suite sees
red and, following "make the suite pass", repairs it.

### Proposal

1. Before Stage 2 and Stage 3, the engine reads the base state: the latest CI result on the base head (the same check
   `main_ci_check` makes) and, when red, the failing test ids (from the CI log or one local collection/run on the base).
2. It passes them to the planner and executor as a "known pre-existing failures, out of scope" block: do not edit files
   to fix them; verify with the touched tests plus the full suite, treating exactly these ids as expected failures.
3. Stage 3 verification compares the failing set against that baseline (new failures only), reusing
   `test_failure_classify`.
4. The out-of-touch-set guard message names the case: an edit that only fixes a listed pre-existing failure is reverted
   in place, without a re-plan.

### Audit evidence, 2026-12-05T11:51:47Z (fifth-merge audit, high: repeat)

Five HAC flows hit this in one hour (0478, 0702, 0715, 0717, 0723; 0722 too): executor turns 2776.8, 2953.4, 2972.8,
2238.6 and 3213.6 s (**236 min**) each patched `flow_export_map.py` and `test_loop_modules.py`, then five re-plans
(**19.6 min**), then Stage 3 admission refused all five on overlap with #597 and they parked (CF-0121 to CF-0127). The
harness-side launch gate is bean 0740; this bean remains the engine fix so a flow already running when `main` turns red
does not repair it.

## Acceptance

- With a base that has a known failing test outside the touch set, the planner and executor prompts carry the
  pre-existing failure list, the executor leaves those files alone, and Stage 3 passes on the in-scope change without a
  re-plan (test with a fixture repo).
- A new failure introduced by the change is still reported as a failure.

## Notes

- Same failure in flow `hac-resolver-out-of-set-widen` (bean 0722): its executor also edited `test_loop_modules.py`.
  Coordinator ledger CF-0121 and CF-0122 record the brief-side rule (name known failing tests in the intent); this bean
  is the engine-side fix so the rule no longer depends on each brief. Outcome for 0478: the re-plan widened the touch
  set to `test_loop_modules.py` and Stage 3 admission refused on overlap with the main-red fix PR #597 (flow parked).
- Related: bean 0727 (the main-red fix), 0725 (batch-merged PRs breaking main), 0596 (Stage 4/5 diff stays inside intent
  scope), 0607 (parking on pre-existing failures after the ladder).

## Resolution

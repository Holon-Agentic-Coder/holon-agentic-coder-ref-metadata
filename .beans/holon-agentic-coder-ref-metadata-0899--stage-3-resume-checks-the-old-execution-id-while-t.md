---
# holon-agentic-coder-ref-metadata-0899
title:
  "Stage 3 resume checks the old execution id while the executor writes a new one, so a finished execution is reported
  as missing"
status: completed
type: task
priority: normal
created_at: 2026-12-10T02:29:53Z
updated_at: 2026-12-10T23:27:23Z
---

## Notes

2026-12-10: bean 0409's flow (hac-unchanged-diff-recheck) was resumed after a Stage 3 failure. The executor started a
new execution E-1796866342, completed it, committed "execute: E-1796866342 completed" and the host pushed that branch,
but the stage then checked E-1796865076 (the failed run's id from the checkpoint) and halted with "executor exited 0 but
... carries no executions.jsonl summary row for E-1796865076". The finished work sat on a pushed branch the flow
ignored. The coordinator re-cut the flow as hac-unchanged-diff-recheck-v2.

- 2026-12-10T17:00:54Z: Intent drafted: todo/intent-0899-hac-resume-adopts-new-exec-id.json (slug
  hac-resume-adopts-new-exec-id, coverage file alongside, prototype patch
  todo/prototype-hac-resume-adopts-new-exec-id.patch). Root cause: failed run's local-only unrecorded branch counted as
  newly held after dispatch, held_execution_failure named the older id and halted although the new execution recorded
  and pushed. Fix: exclude pre-dispatch local execution branches from the held set, log the adopted id; 3 files
  (execute.py 429/430, new flow/stages/execute_resume_id.py, new
  tests/flow/stages/test_execute_resume_new_execution.py). Base 88476499; full suite 15008 passed, 0 failed, 10 skipped;
  lint exit 0; launch_readiness exit 0, no Refused line. Predicted EV 38, P(clean) 0.82. Not launched.
- 2026-12-10T17:38:57Z: PR #790 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/790), head
  23400810c8fa300737eede8eadd8469442262563; approved (review consensus, 3 reviewers 0 critical/important/nit, approved
  head 6e798dd1); calibrated (calibration report covers execution head de38689a153e,
  plans/I-1796922308-hac-resume-adopts-new-exec-id/P-1796922355-CLA-CO5.5_calibration.md); model claude-opus-5-5 via
  claude-agent; CI all SUCCESS; MERGEABLE/CLEAN, not draft

## Acceptance

- [x] On a Stage 3 resume the stage verifies the execution id the executor actually ran (or adopts a completed newer
      execution on the plan), not only the checkpoint's old id.
- [x] A test resumes a failed execute whose new execution completes and asserts the flow proceeds to review.

## Resolution

Delivered via [PR #790](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/790) and merged into `main`
(`ef7281bb0`):

- **Key Architectural Deliverables**: Stage 3 resume verifies the execution the executor actually ran
  (`execute_resume_id.py` and `execute.py`); a completed newer execution on the plan is adopted instead of the
  checkpoint's old id.
- **Verification & Tests**: `tests/flow/stages/test_execute_resume_new_execution.py` resumes a failed execute whose new
  execution completes (stale-checkpoint and no-checkpoint cases) and asserts the stage completes with no failure; a
  rowless new execution still halts naming the new id.
- **Holon Flow Traversal**: Flow `I-1796922308-hac-resume-adopts-new-exec-id`, calibration succeeded (pr_readiness
  READY).

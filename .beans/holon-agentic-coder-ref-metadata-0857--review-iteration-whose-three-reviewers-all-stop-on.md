---
# holon-agentic-coder-ref-metadata-0857
title: "Review iteration whose three reviewers all stop on quota still runs about 15 minutes before it fails"
status: completed
type: task
priority: high
created_at: 2026-12-09T03:45:42Z
updated_at: 2026-12-09T12:41:08Z
---

## Notes

Found by the 2026-12-09T03:41:32Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-09T03-41-32Z.md`). Related: `0793` (the ledger head a quota abort pushes), `0844`
(pre-flight quota probe), `0858`.

### Evidence

- When `claude-fable-5-2` hit its monthly spend limit, all three reviewers exited within `3 s` with `stop reason: quota`
  (`flow-hac-replan-keeps-scope-files.log`: `02:12:54Z`, `02:12:57Z`, `02:13:00Z`), but the review container went on
  until `02:28:03Z`, waiting on `17` CI checks (`11` pending), before it reported `Ensemble FAILED`. The iteration took
  `15.9 min` and produced no verdict.
- Same shape on `hac-s4-resume-salvage-edits` (`02:18:27Z` -> `02:33:29Z`, `15.9 min`) and on
  `hac-noise-rerun-after-run-ends` iteration 2 (`03:26:51Z` -> `03:42:13Z`, `15.4 min`). Eight flows met the spend
  limit; the quota step-down then worked as designed.

### Proposed change

When every reviewer of an iteration has stopped with stop reason `quota`, end the iteration at once (no CI wait, no
summary wait), report `FAILED` with the quota reason, and hand straight to the step-down.

### Expected gain and cost

- Gain: about `15 min` per quota event per flow (`8` flows, `9` events in this window).
- Cost: one early exit in the review container and a test.
- 2026-12-09T05:37:22Z: Intent drafted: todo/intent-0857-hac-quota-ensemble-ends-early.json. Cause (from code on
  bd506a63): the 15 min is the review-loop local test measurement, not a CI wait: with --skip-post the CI settle is
  deferred, but _fast_probe still asks the test gate for evidence and, with CI pending and Stage 3 not measured, it runs
  the whole suite (900 s). Fix: ensemble._quota_stopped sets infra_failed for an all-quota ensemble (one-argument change
  in loop_iteration.py, which must stay below 350 lines). Prototype: full suite 14396 passed.
- 2026-12-09T12:19:49Z: Flow PR #711 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/711), head
  8c9b62c33f04fe9cb7da08cc835e0f94ed53a697; review consensus APPROVED 3/3 (opus-5-5, claude-agent) on b081f273, carried
  over to the final head; calibrated (report
  plans/I-1796815403-hac-quota-ensemble-ends-early-v2/P-1796815461-CLA-CO5.5_calibration.md, calibrated branch created);
  final-head CI success; MERGEABLE/CLEAN; model claude-opus-5-5

## Acceptance

- [ ] An iteration whose three reviewers all exit with stop reason `quota` ends within `60 s` of the last exit.
- [ ] A test covers it; an iteration with at least one live reviewer still waits for CI as before.

## Resolution

Delivered via [PR #711](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/711) and merged into `main`
(`fb5e8073`):

- **Key Architectural Deliverables**: an all-quota review ensemble sets `infra_failed` at once, so the iteration hands
  straight to the quota step-down instead of running the local test gate for about 15 minutes.
- **Verification & Tests**: `apps/sandbox-executor/tests/flow/review/test_quota_stopped_ensemble.py`; the PR's
  final-head CI succeeded.
- **Holon Flow Traversal**: all 5 stages completed (intent, plan, execute, review loop with consensus 3/3, calibration).

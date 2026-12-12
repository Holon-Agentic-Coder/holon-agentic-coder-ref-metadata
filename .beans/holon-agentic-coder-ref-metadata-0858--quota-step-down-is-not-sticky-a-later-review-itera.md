---
# holon-agentic-coder-ref-metadata-0858
title: "Quota step-down is not sticky: a later review iteration dispatches the exhausted model again"
status: completed
type: task
priority: high
created_at: 2026-12-09T03:45:42Z
updated_at: 2026-12-09T12:01:58Z
---

## Notes

Found by the 2026-12-09T03:41:32Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-09T03-41-32Z.md`). Related: `0857`, `0844` (account-wide marker before Stage 1),
`0855`.

### Evidence

- `flow-hac-noise-rerun-after-run-ends.log` (one wrapper run, no resume in between): `02:25:16Z`
  `Quota step-down: claude-agent / claude-fable-5-2 is out of quota ...; continuing on claude-opus-5-5.` Then at
  `03:26:51Z` the next review iteration is dispatched on `claude-fable-5-2` again, fails on the spend limit after
  `15.4 min` (`03:42:13Z`), commits a ledger-only head (`ac6cf9e3`) and steps down a second time at `03:42:32Z`.
- The step-down names no reset time ("no reset time was named"), so nothing tells the engine when the first model is
  usable again; it should stay stepped down for the rest of the flow.

### Proposed change

Record the step-down in the flow checkpoint and dispatch every later agent of the flow (resolver, later iterations,
Stage 5, resumes) on the stepped-down model until a named reset time passes or the run ends.

### Expected gain and cost

- Gain: one failed iteration (`~15 min`) and one ledger-only CI head per extra iteration after a step-down.
- Cost: a checkpoint field and a test.
- 2026-12-09T05:37:22Z: Intent drafted: todo/intent-0858-hac-resolver-step-down-sticks.json. Cause (from code on
  bd506a63): the 02:25Z step-down happened inside the resolver container; its result carries model_step_downs, but host
  _dispatch_review_resolver never reads the key, so context.model (used by the next ensemble dispatch and saved in the
  checkpoint) stayed on fable. Fix: new flow/review/resolver_step_down.py adopts the records into context.model and
  review_state. Prototype: full suite 14396 passed.
- 2026-12-09T11:55:36Z: PR #705 https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/705, head
  65b2c9ef2cbd152204d94aad4f83fbb04b270f57, review approved (3/3 reviewers, critical 0 important 0 nit 0), calibrated
  (plans/I-1796795881-hac-resolver-step-down-sticks/P-1796795938-CLA-CO5.5_calibration.md), final head CI success,
  MERGEABLE/CLEAN, model claude-opus-5-5 via claude-agent

## Acceptance

- [ ] After a quota step-down, no later dispatch in the same flow (including a resume) uses the exhausted model unless a
      named reset time has passed.
- [ ] A test covers a second review iteration after a step-down.

## Resolution

Delivered via [PR #705](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/705) and merged into `main`
(`f1b8ee97`):

- **Key Architectural Deliverables**: new `flow/review/resolver_step_down.py` adopts the resolver's `model_step_downs`
  into `context.model` and `review_state`, so a quota step-down sticks for later review iterations and resumes.
- **Verification & Tests**: PR head `65b2c9ef` approved by review consensus (3/3 reviewers, no critical, important or
  nit findings); `main` CI green on merged head `f1b8ee97` (`main_ci_check.py`).
- **Holon Flow Traversal**: Stage 5 calibration recorded at
  `plans/I-1796795881-hac-resolver-step-down-sticks/P-1796795938-CLA-CO5.5_calibration.md`; all 5 stages completed.

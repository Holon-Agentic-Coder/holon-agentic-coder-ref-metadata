---
# holon-agentic-coder-ref-metadata-0767
title:
  "--from-stage plan re-plans from the stale I-branch intent row while the plan-scope check reads the refreshed JSON
  scope, so a narrowed scope can never pass; Stage 2 failure summary repeats a stale Stage 3 error"
status: todo
type: task
priority: normal
created_at: 2026-12-05T13:25:52Z
updated_at: 2026-12-05T13:26:05Z
---

## Notes

Engine bug (holon-agentic-coder, flow engine and wrapper), seen on the bean 0743 re-scope (CF-0135). Related but
distinct: bean 0490 (`--checkpoint` ignores an amended intent file) and bean 0723 (re-cut blocked by its own superseded
PR); neither covers the split-brain below. CF-0109 (bean 0700, completed) fixed only the planner prompt's Scope
Expansion heading.

### Evidence

- Flow coh-exit-boundary-return-typing: `tests/test_coherence.py` was dropped from the intent JSON scope and the flow
  resumed with `--from-stage plan --checkpoint ...`. After the old plan was backed up and deleted, the planner cut a
  fresh plan P-1796476690-CLA-CO5.5 (4.4 min, opus) on I-1796476339, which still listed `tests/test_coherence.py` in its
  Touch Set: the planner container is handed the I-branch, whose pending intents row still carries the old scope. The
  engine's post-plan scope check reads the refreshed JSON scope and failed Stage 2: "lists ## Touch Set path(s) outside
  intent.scope without a recorded scope expansion: tests/test_coherence.py". Two sources of truth for one intent: a
  narrowed scope can never pass `--from-stage plan`.
- The same run's Holon Flow Summary and the wrapper's final error line printed the earlier run's Stage 3 overlap refusal
  ("execute: failed ... Stage 3 refused: the touch set overlaps local flow ... coh-lazy-package-root") read back from
  the checkpoint, and the wrapper classified the exit as "Stage 3 admission refused ... not retrying", although this run
  failed in Stage 2 and never reached Stage 3. Log: todo/flow-coh-exit-boundary-return-typing.log, 13:22:43Z.

## Acceptance

- `--from-stage plan` (and `--checkpoint`) with an intent JSON whose scope differs from the I-branch intents row either
  (a) records the amended intent as a new append-only intents row on the I-branch and plans from it, or (b) refuses
  before dispatching the planner with a message telling the operator to re-cut from Stage 1. The planner and the
  plan-scope check always read the same scope. Test covers a narrowed scope.
- The flow summary and wrapper failure classification report only the stages of the current run: a stage not reached in
  this run is shown as not run (or carries a "from earlier run" marker), and a Stage 2 failure is never classified as a
  Stage 3 overlap refusal. Test covers a checkpoint holding an earlier Stage 3 error.

## Resolution

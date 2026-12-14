---
# holon-agentic-coder-ref-metadata-0939
title: "Executor discard halt reported as no-changes and resumed unchanged"
status: todo
type: task
priority: normal
created_at: 2026-12-11T00:14:58Z
updated_at: 2026-12-14T03:22:57Z
---

## Notes

- Seen on the holon-coherence flow `coh-ty-beside-mypy` (plan `P-1796947565-CLA-CO5.5`). Both Stage 3 runs
  (`E-1796947763-CLA-CO5.5`, `E-1796947931-CLA-CO5.5`) halted on purpose at plan Step 1 under the plan's discard
  criterion ("An unfixable or out-of-scope diagnostic is found, in which case the run halts with a report"): ty found a
  40th diagnostic in out-of-scope `scripts/ci_timing_verdict.py:113`. Each wrote an execution record with
  `success_actual 0.00` and the reason, and exited 0.
- The engine reported both only as the generic
  `Execution produced no changes outside holon-knowledge/ledger/, plans/ and executions/ ...; the executor agent exited with code 0 and the container already recorded status 'failed'`.
  The reason was only visible in the 500-char agent output tail and the execution record.
- The checkpoint resume printed by the wrapper re-ran Stage 3 on the same intent and plan, so the second run was a
  certain repeat of a deterministic halt (one wasted run, about 2.2 min plus container start-up).
- HAC home: flow engine Stage 3 result classification and checkpoint resume (execute stage and flow checkpoint modules),
  plus the flow summary line; the harness wrapper should stop offering a plain resume for this status.
- 2026-12-14T00:01:03Z: Flow hac-executor-discard-halt halted: diagnose the flow failure and resume from the checkpoint
- 2026-12-14T01:13:08Z: Flow hac-executor-discard-halt completed (PR #1172, ready).
- 2026-12-14T01:22:50Z: PR #1172 READY (head 0d834cc4, APPROVED on 4ee33a05, Stage 5 calibrated, 18/18 CI green,
  MERGEABLE/CLEAN); awaiting maintainer merge.
- 2026-12-14T03:22:57Z: PR #1172 merged (f58c17a); closure unverified (Bean 0939 cannot close: 1 of 4 acceptance item(s)
  have no merged PR in the coverage ledger:).

## Acceptance

- When the executor's execution record reports a deliberate halt (discard criterion met, `success_actual` 0 with a halt
  reason) and the diff is empty, Stage 3 ends with a distinct status (for example `halted-needs-recut`) and the stage
  error and flow summary quote the execution record's halt reason, not only the "no changes" text.
- Resuming from a checkpoint whose last execute result has that status refuses to re-run Stage 3 unless the intent or
  plan changed (new intent id or plan id), and says a re-cut is required.
- The wrapper's "To resume this flow manually" hint is replaced by a re-cut hint for that status.
- A test covers each of the three behaviours.

## Resolution

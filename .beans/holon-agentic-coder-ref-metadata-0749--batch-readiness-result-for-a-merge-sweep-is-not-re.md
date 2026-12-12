---
# holon-agentic-coder-ref-metadata-0749
title: "Batch readiness result for a merge sweep is not recorded, so the combined check cannot be audited"
status: completed
type: task
priority: low
tags:
  - self-improvement
  - harness
  - merge
created_at: 2026-12-05T11:50:47Z
updated_at: 2026-12-05T12:01:35Z
---

## Notes

Found by the 2026-12-05T11:47:50Z fifth-merge self-improvement audit
([docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md](../docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md)).

### Evidence

Bean 0725 (completed) added `combined_check.py` and the batch form of `pr_readiness.py` (`BATCH READY:`), and
`.agents/pr-merging.md` requires it before a merge sweep. The maintainer merged coherence #119 to #124 in 73 s
(11:45:51Z to 11:47:04Z), but no `BATCH READY` or `batch not ready` line appears in any bean or `todo/` file, so the
audit cannot tell whether the combined check ran for this sweep. Main CI on the sweep heads was green for every
completed job at audit time.

### Acceptance

- `pr_readiness.py` appends its batch verdict (repo, PR numbers and heads, verdict, timestamp from the clock) to a
  harness ledger, and the readiness report links it.
- The post-merge check warns when a sweep of two or more PRs has no matching batch verdict.

### Gain and cost

Makes rule 0725 auditable. Small harness change.

## Resolution

Done in the harness. New `.agents/scripts/batch_ledger.py`; `pr_readiness.py` appends every batch verdict (ready, not
ready, or could not run) to the append-only `.agents/ledger/batch-readiness.jsonl` with repo, PR numbers and heads, base
SHA, verdict, summary line and a clock-read `recorded_at` (`stamp.current_stamp`), and prints the ledger path above the
verdict line. `main_ci_check.py` (post-merge Step 1b) now reads each merged PR's head and prints
`WARN: no BATCH READY verdict recorded for sweep ...` when a sweep of two or more PRs has no `ready` row covering the
same heads. Registered as `batch-readiness-verdict-recorded` in `.agents/invariants.yml`; tests in
`tests/test_batch_ledger.py` (failed before: module missing); documented in `.agents/pr-merging.md` and the
post_pr_merge skill.

For the record (coordinator report, not backfilled into the ledger because the heads and run times were not captured):
the coherence #119 to #123 combined check ran green on origin/main `a58dc6d`, and #119 to #122 before it; #124 and #125
were in no batch check.

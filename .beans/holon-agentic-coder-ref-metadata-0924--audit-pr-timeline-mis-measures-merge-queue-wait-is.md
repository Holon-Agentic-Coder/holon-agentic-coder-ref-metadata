---
# holon-agentic-coder-ref-metadata-0924
title:
  "Audit pr_timeline mis-measures: merge-queue wait is a 150-PR median (0.3 min vs 34 min in window) and review
  iterations count posted consensus reviews (always 1)"
status: completed
type: bug
priority: high
tags:
  - audit
  - harness
  - economics
created_at: 2026-12-10T12:12:34Z
updated_at: 2026-12-10T12:30:56Z
---

## Notes

Found by the self-improvement audit of 2026-12-10T12:06:21Z (`docs/ecosystem-audit-report-2026-12-10T12-06-21Z.md`).
Target: the harness audit script (`.agents/skills/ecosystem_audit/scripts/gh_pr_timeline.py`,
`measure_slice_economics.py`); no target-repository change. HAC home: the per-attempt executions-ledger rows and
`holon status` (as for 0911), ported with 0887.

### Evidence

- `slice_merge_queue_wait_median` reads 0.3 min for both repositories. It is the median over the latest 150 PRs, most of
  which left the queue in seconds before the required-checks rulesets existed (2026-12-09T20:55Z). For the 13 HAC PRs
  merged since the last audit (#763-#780) enqueue to merge is: median 34.2 min, longest 110.2 min; COH #171 and #172 28
  min. The report says the queue costs nothing while it is the largest wait after Stage 4 CI.
- `slice_review_iterations_median` reads 1 in both repositories and 1 for every window PR, because it counts posted
  `Ensemble Consensus Review` reviews, and the engine posts one consensus at the end (a halted loop keeps its report
  local). The window flow logs give 1 x13, 2 x9, 3 x1, 4 x1 (`[Review Loop] Starting review iteration N`).
- The 07:06Z audit had to fill both figures by hand (19.2 min queue median, review median 2).

### Proposed change

1. Report each `pr_timeline` figure twice: over the window since the previous snapshot in `--snapshot-dir` (or the last
   24 h when there is none) and over all PRs read, and label both.
2. Count review iterations from the flow's own record (the ACT-REV iteration rows of the executions ledger, or the
   `Starting review iteration` lines of `todo/flow-<slug>.log`), not from posted reviews; keep the gh count as
   `consensus_reviews_posted`.
3. Add a `stage4_ci_wait_slot_hours` figure (sum of `CI wait settled after`) with the slowest-check runner split, so the
   macOS queue cost (bean 0883) is in the rubric, not found by hand.

### Expected gain and cost

- Gain: Aspect 12 reads the queue and review churn as they are now; the two hand fills per audit go away, and the macOS
  queue (8 slot-hours of Stage 4 CI wait in this 5-h window) becomes a measured signal.
- Cost: one harness script change and its tests.

## Acceptance

- With a previous snapshot in `--snapshot-dir`, `pr_timeline` gives window and all-PR medians for merge-queue wait and
  ready-to-queue; a test with recorded PR nodes shows the window median differs from the all-PR one.
- Review iterations per merged flow come from the flow's iteration records, and a test where gh shows one consensus
  review but the log shows three iterations reports 3.
- `stage4_ci_wait_slot_hours` and the share whose slowest check ran on macOS are in the snapshot and the report.
- Tests run under `uv run pytest`; code is self-explaining: no docstrings and no comments except `# why:`.

## Resolution

Delivered on the harness branch. The audit window is the latest snapshot's `generated_at` in `--snapshot-dir` (else
`--out-dir`), or the last 24 h, recorded as `audit_window` (`flow_log_signals.window_start`). `pr_timeline` now gives
`slice_merge_queue_wait_median` over merged flow PRs that went through the queue in the window (with `window_queued_prs`
and `slice_merge_queue_wait_longest`) beside `slice_merge_queue_wait_median_all`, and `slice_ready_to_queue_median`
beside `slice_ready_to_queue_median_all`. Review iterations come from the `[Review Loop] Starting review iteration`
lines of each merged flow's log (all and window medians); the gh count stays as `consensus_reviews_posted_median`.
`stage4_ci_wait` sums `CI wait settled after` seconds in the window split by the slowest check's runner (macOS, other,
unattributed) with `stage4_ci_wait_macos_share`; each figure is `NOT_MEASURED` with a reason when its data is missing,
and the Aspect 12 note prints them. Real check with the 07:06:21Z window: HAC queue median 34.2 min, longest 110.2 min
over 13 PRs (all-PR 0.3), review iterations median 1, Stage 4 CI wait 5.69 h (macOS 5.17 h, share 0.948, 18 waits); COH
queue 23.0 min over 4 PRs, Stage 4 CI wait 3.69 h (macOS 3.65 h). Tests: `tests/test_ecosystem_audit_slice_window.py`,
`tests/test_ecosystem_audit_slice_economics.py`. Code: `.agents/skills/ecosystem_audit/scripts/flow_log_signals.py`
(new), `gh_pr_timeline.py`, `measure_slice_economics.py`, `measure_agent_loop.py`, `ecosystem_audit.py`,
`ecosystem_audit_aspects.py`; SKILL.md updated. HAC home: the per-attempt executions-ledger rows and `holon status`
(with 0887).

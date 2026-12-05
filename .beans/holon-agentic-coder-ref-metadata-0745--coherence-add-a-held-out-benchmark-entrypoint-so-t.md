---
# holon-agentic-coder-ref-metadata-0745
title: "Coherence: add a held-out benchmark entrypoint so the audit measures coherence pass@1"
status: completed
type: feature
priority: normal
tags:
  - self-improvement
  - coherence
  - benchmark
created_at: 2026-12-05T11:50:47Z
updated_at: 2026-12-05T14:50:44Z
---

## Notes

Found by the 2026-12-05T11:47:50Z fifth-merge self-improvement audit
([docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md](../docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md)).

### Evidence

`ecosystem_audit.py` reports coherence `held_out_pass_at_1` as NOT_MEASURED: no `src/<pkg>/benchmark/__main__.py`
entrypoint. Bean 0715 delivered the per-repo discovery and an explicit reason, and HAC has a 42-task held-out suite
(pass@1 0.952), but coherence has no held-out measure, so Self-improvement efficacy stays at 8.6 with no way to show a
capability gain or a regression.

## Acceptance

- `holon_coherence.benchmark` runs as
  `uv run --frozen python -m holon_coherence.benchmark --commit-sha <sha> --out <report.json>` and writes a
  `PassAtOneReport`.
- Tasks come from real merged coherence history (no synthetic data), never shown to the planner, with pass@1 below 0.9.
- The audit reports a coherence pass@1 row.

## Gain and cost

Moves coherence Self-improvement towards 9.5. One feature flow plus task curation.

## Progress

- 2026-12-05T12:38:20Z: flow `coh-heldout-benchmark` launched (claude-agent/claude-opus-5-5) on coherence main 5b3e6ef
  with five open defects verified on main (scrub_payload x-api-key and openai_api_key, scrub_string
  client_secret/password query values, scrub_payload depth fail-open, merge_consecutive_roles dropping tool_calls).
  Stage 2 failed once on a directory touch set (bean 0463, CF-0130); resumed with a scope_expansion for the new package
  directory; Stage 3 admitted.
- 2026-12-05T12:50:22Z: [PR #132](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/132) approved 3/3 in
  review iteration 1 (0 findings), calibrated (EV predicted -1.11, actual -0.01), report in diff, MERGEABLE/CLEAN, all
  CI green; awaiting maintainer merge. 35 tasks (30 regression from #6, #11, #19, #44, #61, #75, #83, #84, #97; 5 open
  defects), pass@1 0.857143; the audit's held_out_benchmark discovery reads MEASURED on the flow head ba476d9. Close on
  merge via post-pr-merge.

## Resolution

Delivered via [PR #132](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/132), merged into `main` as
`96544f1` (2026-12-05T14:44:02Z):

- **Key Architectural Deliverables**: `holon_coherence.benchmark` package (`__main__`, `pass_at_1`, `held_out_suite`,
  task and handler modules): 35 held-out tasks from merged coherence history (30 regression tasks from #6, #11, #19,
  #44, #61, #75, #83, #84, #97 plus 5 open defects verified on main).
- **Verification & Tests**: `ecosystem_audit.py --repo apps/holon-coherence/main --ref origin/main` on `50f52d0` reports
  `held_out_benchmark` `MEASURED`: pass@1 0.857143 (30/35, below 0.9), entrypoint `holon_coherence.benchmark`.
  Post-merge: push-to-main CI `MAIN GREEN` on sweep head `50f52d0d` (sweep #130 #131 #132 #133 #134 #136);
  `pr_readiness.py --record` merge-time CI all `SUCCESS`; holon-coherence image and CLI reinstalled from `50f52d0`.
- **Holon Flow Traversal**: all 5 stages completed (review 3/3 APPROVED at iteration 1, calibrated EV -1.11 predicted,
  -0.01 actual).

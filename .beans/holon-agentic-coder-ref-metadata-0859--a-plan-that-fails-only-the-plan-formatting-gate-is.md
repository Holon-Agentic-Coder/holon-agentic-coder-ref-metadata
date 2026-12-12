---
# holon-agentic-coder-ref-metadata-0859
title: "A plan that fails only the plan formatting gate is discarded and the resume re-plans from scratch"
status: completed
type: task
priority: normal
created_at: 2026-12-09T03:45:42Z
updated_at: 2026-12-09T20:56:17Z
---

## Notes

Found by the 2026-12-09T03:41:32Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-09T03-41-32Z.md`). Related: `0854` (the image pin that caused these halts, fixed
by HAC `#695`), `0418`.

### Evidence

- Four Coherence flows (beans `0849`-`0852`) halted at the end of Stage 2 when the plan Prettier gate could not reach
  the registry (`UNABLE_TO_VERIFY_LEAF_SIGNATURE`, `CF-0169`): planner turns of `801.0`, `732.6`, `917.9` and `869.9 s`
  (`3,321 s` in total) whose plans were complete.
- On resume each log reads `Stage 2: incomplete plan branch '...' ignored (no plans.jsonl row).` and dispatches a new
  planner: `485.2`, `487.3`, `730.0`, `936.2 s` (`2,639 s`), for plans of the same intent.
- The failure was in the formatting tool, not in the plan; the plan file was on the branch.

### Proposed change

On resume, when an incomplete plan branch holds a plan file and lacks only its `plans.jsonl` row, re-run the plan gates
on that file and write the row; dispatch a new planner only when a gate fails on the plan's content.

### Expected gain and cost

- Gain: one planner turn (`8-16 min` on fable) per Stage 2 gate failure caused by the environment.
- Cost: a branch in the Stage 2 resume path and a test.
- 2026-12-09T05:37:22Z: Intent drafted: todo/intent-0859-hac-plan-kept-on-env-format.json. The proposed resume-side
  change cannot work alone: on PlanFormatError the planner deletes the untracked plan file and exits
  (planner_helpers._fail_plan_attempt), so nothing is on the branch to reuse. The slice keeps the plan inside the
  planner run instead: an environment-only Prettier failure (no Prettier, could not run, npm error) commits the plan
  with its plans.jsonl row, so Stage 2 completes and any resume adopts it; content failures still re-plan. Review-stage
  repair_flow_markdown formats the plan later. Prototype: full suite 14396 passed.
- 2026-12-09T12:49:19Z: Re-checked on HAC origin/main fb5e8073: the scope files and test companions of
  todo/intent-0859-hac-plan-kept-on-env-format.json are byte-identical since bd506a63; intent-check Missing none,
  launch_readiness exit 0, intent_coverage COVERED. Not launched: the plan-keeping design waits on the maintainer.
- 2026-12-09T18:01:21Z: PR https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/723, head
  b11d6c0f091211806200dc4473fd9470c8bbd939 (OPEN, not draft, MERGEABLE/CLEAN), review approved (consensus), calibrated
  (calibration covers execution head d2dbfd933104), model claude-opus-5-5 via claude-agent, CI 18/18 pass on final head

## Acceptance

- [x] A resume after a plan-gate failure caused by the environment reuses the plan file and dispatches no planner.
- [x] A plan whose content fails a gate is still re-planned; tests cover both.

## Resolution

Delivered via [PR #723](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/723): a resume after an
environment-caused plan-gate failure reuses the plan file, and a plan failing a content gate is still re-planned.

Merged into `main`: PR #723 (`0f3b602`).

---
# holon-agentic-coder-ref-metadata-0723
title: "Stage 3 admission blocks a re-cut flow on its own superseded open PR; no supersede path short of closing it"
status: in-progress
type: task
priority: normal
created_at: 2026-12-04T13:16:05Z
updated_at: 2026-12-05T11:06:45Z
---

## Notes

Seen on the bean 0714 re-cut (flow hac-calibrate-plan-ev-v2): Stage 3 admission (`flow/in_flight.py`
open_flow_pull_requests + `admission_decision.py`) treats the superseded first-cut PR #592 as an in-flight blocker
because its head ref is on origin and the PR is OPEN, so a re-cut authorised for a touch-set omission can never pass
Stage 3 until the old PR is closed. The brief ("do not close #592") and the re-cut rule therefore contradict each other,
costing one intent+plan run and a parked flow.

## Acceptance

- A re-cut can declare the PR it supersedes (wrapper flag or intent field kept out of the target ledger), and Stage 3
  admission ignores that PR's overlap, logging the exemption; or the re-cut rule in the harness states the old PR must
  be closed (maintainer decision) before launch.
- Coordinator re-cut briefs check for this before launch.

## Notes (flow)

- parked 2026-12-05: blocked by PR #597 (hac-main-red-batch-fix) on
  apps/sandbox-executor/tests/flow/review/test_loop_modules.py (re-plan P-1796468542-CLA-CO5.5 widened the touch set to
  the main-red files after the executor patched them); resume from checkpoint when #597 merges:
  `python3 .agents/skills/holon_flow/scripts/run_holon_flow.py todo/intent-hac-supersede-pr-admission.json --target-worktree apps/holon-agentic-coder/flow-hac-supersede-pr-admission --agent claude-agent --model claude-opus-5-5 --no-wait-on-overlap --checkpoint apps/holon-agentic-coder/flow-hac-supersede-pr-admission/.holon/flow/checkpoint-hac-supersede-pr-admission.json`.
  Harness side already landed (commit 54cae07): `run_holon_flow.py --supersedes` passthrough and the re-cut rule in
  coordination.md.

## Resolution

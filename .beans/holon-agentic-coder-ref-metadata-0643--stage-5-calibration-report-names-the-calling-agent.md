---
# holon-agentic-coder-ref-metadata-0643
title:
  "Stage 5 calibration report names the calling agent and model instead of the one that ran calibration after a
  checkpoint resume"
status: completed
type: bug
priority: normal
tags:
  - holon-agentic-coder
  - calibration
created_at: 2026-11-30T23:36:48Z
updated_at: 2026-12-01T07:12:41Z
---

## Notes

### Evidence

- holon-coherence PR #95, flow I-1795823828-coherence-root-import-cycle, plan P-1795823850-ANA-G4N. Stage 4 and Stage 5
  ran on `claude-agent` / `claude-fable-5-2` after a checkpoint resume with a different `--agent` / `--model` than the
  plan was created with.
- The Stage 5 calibration report on the PR branch
  (`plans/I-1795823828-coherence-root-import-cycle/P-1795823850-ANA-G4N_calibration.md`) names its evaluating agent as
  `antigravity-agent` / `gemini-4-neon`, the plan's original runner, not the runner that performed calibration.
- Consequence: the report misattributes who evaluated the plan, so the calibration ledger cannot be used to compare
  runners.

### Proposed Change

1. Stage 5 records the agent and model that actually ran calibration (the resumed runner/model) as the evaluating agent
   in the report header and in the calibration ledger row.
2. The plan's original agent and model are recorded separately, under their own labels (for example `plan_agent` /
   `plan_model` vs `calibration_agent` / `calibration_model`).
3. A resume with a changed `--agent` or `--model` is logged once at resume time so the two values can be traced.

## Acceptance Criteria

- A resumed run that changes runner or model produces a calibration report whose evaluating agent equals the runner and
  model that executed Stage 5; the plan's original agent is shown separately.
- A test covers a checkpoint resume with a different agent/model and asserts both labels in the report.
- No report names an evaluating agent that did not run the calibration step.

## Resolution

Delivered via [PR #468](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/468), merged into `main`
(`1ecfcee68`) on 2026-12-01T07:11:31Z by the maintainer; one intent (I-1796100493-stage5-evaluator-plan-ev-sync, plan
P-1796100517-CLA-CO5.5) covered beans 0643 and 0644.

- **Readiness record** (`pr_readiness.py --record`): head `23d73381`, consensus=ok, calibration=ok (calibrate=success),
  pipeline=ok; all 16 PR checks SUCCESS. Main CI on the merge commit: Test - Unit and Test - Stress success.
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed.
- **Deliverables**: Stage 5 passes the flow context agent/model (the resumed runner) as
  `evaluating_agent`/`evaluating_model` through `run_calibrate` -> `generate_calibration`; the report header labels the
  evaluator and adds a separate "Plan Agent" line; ACT-CAL rows gain `calibration_agent`, `calibration_model`,
  `plan_agent`, `plan_model`.
- **Tests**: `test_calibration_evaluating_agent.py` covers a resumed Stage 5 with a different runner/model asserting
  both labels; standalone `holon calibrate` keeps the execution-row attribution.
- **Acceptance**: all three criteria delivered. Proposed-change item 3 (log the resume once) was not an acceptance
  criterion and is not part of this PR.

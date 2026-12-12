---
# holon-agentic-coder-ref-metadata-0717
title: "Plan scope guard counts prose bullets under ## Touch Set as touch paths; planner adds unlisted new modules"
status: completed
type: task
priority: normal
created_at: 2026-12-04T05:28:45Z
updated_at: 2026-12-05T14:48:57Z
---

## Notes

- parked 2026-12-04T07:07:45Z: blocked by HAC PR #579 (hac-derive-lazy-exports) on
  apps/sandbox-executor/src/sandbox_executor/flow/stages/plan_scope_guard.py; Stage 1-2 done
  (I-1796367793-hac-touchset-prose-bullets, plan P-1796367834-CLA-CO5.5, EV 41.27); resume from checkpoint
  apps/holon-agentic-coder/flow-hac-touchset-prose-bullets/.holon/flow/checkpoint-hac-touchset-prose-bullets.json when
  #579 merges.
- resumed 2026-12-05T10:23:58Z: #579 merged 2026-12-05T09:56:12Z; no open PR overlaps the touch set; resuming Stage 3
  from checkpoint on claude-agent/claude-opus-5-5 (Stage 3 target-sync picks up the 21 newer main commits).
- parked 2026-12-05T11:06:28Z: blocked by HAC PR #597 (hac-main-red-batch-fix) on
  apps/sandbox-executor/tests/flow/review/test_loop_modules.py and by local flow hac-supersede-pr-admission on
  apps/sandbox-executor/src/sandbox_executor/flow_export_map.py. The executor finished plan steps 1-5 (execution branch
  I-1796367793-hac-touchset-prose-bullets/P-1796367834-CLA-CO5.5/E-1796466366-CLA-CO5.5/_ on origin) but also patched
  those main-red files, so the out-of-set guard re-planned (P-1796468551-CLA-CO5.5, EV 45.92) with them in the touch set
  (CF-0121 pattern). Resume from checkpoint
  apps/holon-agentic-coder/flow-hac-touchset-prose-bullets/.holon/flow/checkpoint-hac-touchset-prose-bullets.json only
  after #597 merges and hac-supersede-pr-admission releases flow_export_map.py; check that the widened touch set no
  longer needs those files (otherwise re-cut with an intent that names them as must-not-touch).
- 2026-12-05T13:18:25Z: resumed: #597 merged (HAC main green at d2c8d6a); #602 (0723) does not touch flow_export_map.py.
  Open PRs #592/#599/#600/#601/#602 and local flows (agy-ladder, calibrate-plan-ev(-v2), heldout-open-defects,
  resolver-flaky-rerun, resolver-out-of-set-widen) checked: none touch plan_scope_guard.py, plan.py,
  test_plan_scope_guard.py, test_plan_touch_set_format.py. Retired widened re-plan P-1796468551-CLA-CO5.5 (backup
  refs/backup/I-1796367793-hac-touchset-prose-bullets/P-1796468551-CLA-CO5.5) per CF-0134; resuming --from-stage plan to
  adopt the original file-only plan P-1796367834-CLA-CO5.5, fresh Stage 3 on claude-agent/claude-opus-5-5.
- 2026-12-05T13:55:18Z: PR #605 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/605) approved 3/3
  (0/0/0) on review iteration 1 and calibrated (EV predicted 41.27, calibrated 50.31); 18/18 CI green; MERGEABLE/CLEAN;
  calibration report in diff. Execution E-1796476896-CLA-CO5.5 changes plan.py, plan_scope_guard.py, new
  test_plan_touch_set_format.py, plus a one-line regeneration of the derived flow/lazy_exports.json for the new public
  constant PLAN_TOUCH_SET_MALFORMED (git_paths.GENERATED_PATHS; intent assumption A5 predated the derived map). No edits
  to test_loop_modules.py, flow_export_map.py, flow/review/workspace.py or test_flow_default_branch_worktree.py.
  Awaiting maintainer merge.

## Resolution

## Notes

Flow coh-split-ab-evaluation Stage 2 (2026-12-04) failed: plan_scope_guard._plan_touch_set_paths takes every bullet up
to the next `##` heading, so a planner prose bullet listing verified-but-unchanged files (`ab_testing/__init__.py`, a
short path) was read as a touch path; the planner also named two new modules not in intent.scope without a
`## Scope expansion` section (related: planner prompt bean on the scope-expansion heading).

## Acceptance

- The planner prompt states that `## Touch Set` holds only full repository-relative paths that change, and that new
  files outside intent.scope go under `## Scope expansion`.
- The scope guard reports a short or non-path bullet as a formatting error naming the line, not as an out-of-scope path.

## Resolution (merged)

Delivered via [PR #605](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/605), merged into `main`
(`1b60f66`) on 2026-12-05 in the #599-#607 sweep.

- **Deliverables**: Plan scope guard reports a short or non-path `## Touch Set` bullet as a formatting error naming the
  line (`PLAN_TOUCH_SET_MALFORMED`), not an out-of-scope path; planner prompt states the Touch Set / Scope Expansion
  rules; new test_plan_touch_set_format.py. Acceptance met.
- **Verification**: consensus approval and Stage 5 calibration recorded in the notes above; batch readiness for the
  sweep recorded (harness e48ccd1).
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed.

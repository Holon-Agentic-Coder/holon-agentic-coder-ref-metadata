---
# holon-agentic-coder-ref-metadata-0702
title:
  "HAC: resolver pre-push halts Stage 4 on xdist worker crashes it classifies as flaky instead of rerunning the crashed
  tests"
status: completed
type: task
priority: normal
created_at: 2026-12-04T04:26:43Z
updated_at: 2026-12-05T14:48:55Z
---

## Notes

- parked 2026-12-04T05:10:00Z: blocked by PR #568 (flow hac-split-review-loop-entry) on
  apps/sandbox-executor/src/sandbox_executor/entrypoint/review_loop.py (Stage 3 admission refusal; intent + plan done,
  plan P-1796360698-CLA-CO5.5 in checkpoint). The pre-push gate's only call site is _verify_before_push in
  review_loop.py, so the overlap cannot be designed out. Resume from checkpoint (--checkpoint
  apps/holon-agentic-coder/flow-hac-resolver-flaky-rerun/.holon/flow/checkpoint-hac-resolver-flaky-rerun.json) when PR
  #568 merges.
- resumed 2026-12-05T10:12:06Z: PR #568 merged 2026-12-05T09:55:34Z; no open PR overlaps the touch set. Resumed from
  checkpoint on claude-agent/claude-opus-5-5 (flow hac-resolver-flaky-rerun).
- parked 2026-12-05T11:05:43Z: blocked by PR #597 (flow hac-main-red-batch-fix, bean 0727) on
  apps/sandbox-executor/tests/flow/review/test_loop_modules.py. Stage 3 run 1 (E-1796465653-CLA-CO5.5, pushed, 12979
  passed) did the planned work but also patched the known HAC main-red (test_loop_modules.py, flow_export_map.py,
  lazy_exports.json) outside its touch set; the guard re-planned (P-1796468552-CLA-CO5.5, widened to
  test_loop_modules.py) and admission refused on #597. Resume from checkpoint
  (apps/holon-agentic-coder/flow-hac-resolver-flaky-rerun/.holon/flow/checkpoint-hac-resolver-flaky-rerun.json) when
  #597 merges; the main-red edits should then reduce to no-ops against origin/main.
- 2026-12-05T13:15:02Z: resumed: PR #597 merged, HAC main green at d2c8d6a; resumed --from-stage plan with --checkpoint
  on claude-agent/claude-opus-5-5 (no open PR overlaps; #600 disjoint).
- 2026-12-05T13:42:39Z: PR #603 approved (3/3 at review iteration 2; R3-F1 Nit rejected by resolver as out of touch set)
  and calibrated (EV pred 52.17, actual 63.33); MERGEABLE/CLEAN, CI green; diff free of former main-red files. Awaiting
  maintainer merge.

## Resolution

## Problem

The Stage 4 resolver's pre-push `uv run task test` (xdist) saw two worker crashes ("worker 'gw13' crashed while running
`test_ref_names.py::test_stage_one_fails_before_any_branch_exists`", "worker 'gw3' crashed while running
`flow/test_dispatch.py::TestFlowRoleDispatch::test_dry_run_never_dispatches`"; 12112 passed). The engine classified the
failure as `flaky` yet halted the review loop at iteration 1 ("resolver failed: Resolver pre-push test failed"), so a
one-line Nit fix stayed uncommitted and the flow stopped after 44.8 min although CI on the head was green.

## Evidence

- Flow `hac-typecheck-ci-job` (PR #572, 2026-12-04): `todo/flow-hac-typecheck-ci-job.log` lines ~370-420; ledger rows
  ACT-1796357601-d6bf63d7, ACT-1796357664-c2f80826, ACT-1796357752-e07bb06a.

## Proposed Change

When every pre-push failure is an xdist worker crash (or is classified flaky), rerun only the crashed tests serially
(`-n 0`) once before deciding; push when they pass, halt only on a reproducible failure.

## Acceptance Criteria

- [ ] A resolver pre-push run whose only failures are xdist worker crashes reruns those tests serially and pushes when
      they pass.
- [ ] A reproducible failure on the serial rerun still halts with the failing test names; hermetic tests cover both;
      `uv run pytest` and `uv run task lint` pass.

## Resolution (merged)

Delivered via [PR #603](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/603), merged into `main`
(`6f86122`) on 2026-12-05 in the #599-#607 sweep.

- **Deliverables**: Resolver pre-push reruns xdist-crashed tests serially once and pushes when they pass; a reproducible
  serial failure still halts with the test names; hermetic tests cover both. Acceptance met.
- **Verification**: consensus approval and Stage 5 calibration recorded in the notes above; batch readiness for the
  sweep recorded (harness e48ccd1).
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed.

---
# holon-agentic-coder-ref-metadata-0702
title:
  "HAC: resolver pre-push halts Stage 4 on xdist worker crashes it classifies as flaky instead of rerunning the crashed
  tests"
status: todo
type: task
priority: normal
created_at: 2026-12-04T04:26:43Z
updated_at: 2026-12-04T04:26:43Z
---

## Notes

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

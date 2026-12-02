---
# holon-agentic-coder-ref-metadata-0617
title: "Stage 5 calibrate must fail closed unless execute succeeded and review consensus is posted"
status: completed
type: bug
priority: high
tags:
  - flow
  - stage-5
  - holon-agentic-coder
created_at: 2026-11-27T07:49:17Z
updated_at: 2026-12-02T22:52:33Z
---

## Notes

### Evidence (2026-11-27T07:49Z fifth-merge audit)

- On `holon-coherence#66` (`coherence-metrics-unification`, `CF-0044`), Stage 3 execute `E-1795762157` failed on frozen
  `holon-config/hygiene/module_budgets.json` (`d46244705`) and `E-1795762823` recorded a failed execution row
  (`94ecffdc5`), and Stage 4 failed at `07:16:26Z` when `gh pr comment` / `gh pr review` hit a proxy connection reset
  (`reviews: []`, `comments: []`).
- At `07:16:58Z`, `holon flow --from-stage calibrate` was invoked by the `flash_lite` driver (`84d630b7`). Stage 5
  logged `"Merged-head CI gate skipped: no Stage 4 approval recorded"`, generated and pushed calibration commits
  (`e3d8256da`, `31201f262`, `46cf64b0b`), waited `114.54 s` for CI, and exited `calibrate: ok (2.6 min)`
  (`status=success`) on an unreviewed PR carrying an unauthorized `module_budgets.json` change.
- In the same window, `holon-agentic-coder#410` (`diff-stays-in-intent-scope`) halted in Stage 4 (`ac158b80`) and was
  manually salvaged (`4e6bb14f`) and merged at `07:39:41Z` with `reviews: []` and no calibration commit.

### Proposed Change

- Enforce fail-closed prerequisites on Stage 5 (`run_calibrate` / stage entry): refuse `CALIBRATE` with non-zero exit
  unless `stage_results["execute"].status == "success"` and `stage_results["review"].status == "approved"`, and verify a
  posted GitHub consensus review (or valid carried fingerprint on a reviewed PR) exists before calibrating or exiting 0.
- Remove `"Merged-head CI gate skipped: no Stage 4 approval recorded"` silent pass-through.
- Update `.agents/skills/holon_flow/SKILL.md` (or wrapper guard) to reject `--from-stage calibrate` when checkpoint
  `stage_results` shows `execute` or `review` did not succeed/approve.

### Expected Gain & Cost

- Eliminates unreviewed/unapproved PRs passing Stage 5 calibration and falsely appearing complete (`CF-0044`;
  `verification` repeated twice in `CF-0043`–`CF-0044`, 6x total).
- Cost: small prerequisite check in Stage 5 + wrapper guard + unit tests.

## Acceptance Criteria

- Stage 5 (`run_calibrate` / `stage5.py`) refuses calibration with non-zero exit unless `execute` succeeded and `review`
  reached consensus approval with a posted GitHub consensus review (or valid carried fingerprint on a reviewed PR).
- Stage 5 removes the silent `"Merged-head CI gate skipped: no Stage 4 approval recorded"` pass-through so unreviewed or
  unexecuted runs cannot exit `0`.
- Unit tests in `apps/sandbox-executor/tests/flow/test_stage5_fail_closed.py` fail without the guard and pass with
  `uv run pytest`, and `uv run task lint` passes cleanly; self-explaining code invariant holds.

## Flow Status

- parked 2026-11-27T16:17:42Z: blocked by local flow `I-1795756527-stage1-requires-assumptions/P-1795795713-ANA-G4N/_`
  (`apps/holon-agentic-coder/flow-stage1-requires-assumptions`) on `apps/sandbox-executor/tests/flow/test_dispatch.py`,
  `apps/sandbox-executor/tests/flow/test_git_refs.py`, `apps/sandbox-executor/tests/flow/test_pipeline.py`; resume from
  checkpoint
  `apps/holon-agentic-coder/flow-stage5-fail-closed-calibrate/.holon/flow/checkpoint-stage5-fail-closed-calibrate.json`
  (`--checkpoint`) when `stage1-requires-assumptions` merges or releases those files.
- **Worktree pruned (`2026-11-27`, `CF-0073`):** Pre-Stage-3 parked worktree `flow-stage5-fail-closed-calibrate`
  (`P-1795795893`, zero Stage 3 code) and its local/remote branches were pruned to break a mutual Stage 3 overlap
  deadlock where `P-1795795893` blocked `Bean 0590` (`stage1-requires-assumptions`, `P-1795797356`) on
  `test_dispatch.py` and `test_pipeline.py`. Remains `in-progress` and will re-cut fresh from `main` once `0590` and
  `0535` clear.

- **PR #463 merged (`2026-12-01T02:45:59Z`, merge commit `769b4d15`):** the Stage 5 resume fail-closed guard
  (`flow_guard.py`, `flow/pipeline.py`, `tests/flow/test_stage5_fail_closed.py`) is on `main`; merge-time CI and Stage 5
  calibration gates were green. Bean stays `in-progress`: the acceptance item removing the "no Stage 4 approval
  recorded" pass-through (asserted by `test_merged_head_ci_gate.py`, held by bean 0619) remains open until 0619 merges.
- bean 0619 merged (PR #462, `d70cb875`, `2026-12-01T03:50:32Z`): the remaining acceptance item (removing the
  `"no Stage 4 approval recorded"` pass-through asserted in `test_merged_head_ci_gate.py`) is now unblocked and can be
  picked up from current `main`.

## Resolution

Delivered across two PRs merged into `main`:
[PR #463](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/463) (`769b4d15`) and
[PR #472](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/472) (`8305645c`):

- **Readiness (`pr_readiness.py --record`, PR #472)**: Head `d9dec04f` (MERGED), Review Verdict `APPROVED` on
  `0cc7ab5b`, Stage 5 Calibration `calibrate=success`
  (`plans/I-1796129423-stage5-no-approval-refusal/P-1796129447-CLA-CO5.5_calibration.md`),
  `gates: consensus=ok, calibration=ok, pipeline=ok` (`16/16` CI jobs `SUCCESS`).
- **Key Architectural Deliverables**:
  - **PR #463 (`769b4d15`)**: Added the Stage 5 resume fail-closed guard (`flow_guard.py`, `flow/pipeline.py`,
    `tests/flow/test_stage5_fail_closed.py`).
  - **PR #472 (`8305645c`)**: Removed the `"Merged-head CI gate skipped: no Stage 4 approval recorded"` silent
    pass-through in `flow/review_restart.py` (`NO_APPROVAL`, `_refuse_unapproved`, `_settled_before_head_check`),
    returning a failed `CALIBRATE` `StageResult` (`state: refused`, `reason: no Stage 4 approval recorded`) while
    preserving dry-run, `skip_push`, and no-execution-branch skips.
- **Verification & Tests**: Updated `tests/calibrate_scenarios.py` (`record_stage4_approval`, `approve_execution_head`,
  `approved_at_execution_head`) and affected Stage 5 suites; rewrote `tests/test_merged_head_ci_gate.py` refusal
  assertions; added `tests/flow/test_stage5_no_approval_refusal.py` (8 passed); `uv run task lint` exit 0;
  `uv run task test` 11212 passed, 8 skipped.
- **Holon Flow Traversal**: All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed
  successfully (`I-1796129423-stage5-no-approval-refusal`).

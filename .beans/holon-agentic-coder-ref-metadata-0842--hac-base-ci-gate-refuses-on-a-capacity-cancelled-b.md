---
# holon-agentic-coder-ref-metadata-0842
title: "HAC: base CI gate refuses on a capacity-cancelled base job after the full wait instead of re-running it"
status: completed
type: bug
priority: high
tags:
  - flow
  - ci
  - holon-agentic-coder
created_at: 2026-12-08T22:14:40Z
updated_at: 2026-12-09T05:21:03Z
---

## Notes

Found by the 2026-12-08T22:10:34Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-08T22-10-34Z.md`).

### Evidence

- `CF-0166`: flow `hac-devhost-prettier-pin` (PR `#690`) entered Stage 3 at `2026-12-08T12:55:32Z`. `HAC #689` had
  merged at `12:53:12Z` and moved `main` to `e400dc51`. The base CI gate waited `803.9 s` and then logged
  `Base CI gate: base main e400dc5 is cancelled: build (macos-latest); refusing`
  (`todo/flow-hac-devhost-prettier-pin.log` line 89). The wrapper run ended `exit 1` after `1067.2 s`.
- The cancelled job was `Run Make` / `build (macos-latest)`, cancelled by GitHub for macOS runner capacity with no step
  run. The coordinator re-ran it by hand (`gh run rerun --failed`); attempt `2` passed at `13:15:00Z` and the flow was
  resumed from its checkpoint at `13:15:16Z`.
- The same cancelled base job held the resume of `hac-testing-preexisting-mark` (PR `#691`) in the wrapper's
  `preflight:base-ci` for `964.3 s` (`12:59:24Z -> 13:15:28Z`).
- `base_ci_gate.py` on `origin/main@bc9eec7d` maps the checks class `cancelled` to the verdict `CANCELLED` and refuses
  on it like `FAILED`. Stage 4 already tells a capacity cancel from a defect (`noise_cancelled` in
  `flow/review/ci_noise_rerun.py`); the base gate does not.

### Proposed change

In the engine's base CI gate (`apps/sandbox-executor/src/sandbox_executor/base_ci_gate.py`): when the base head's only
non-green checks are cancelled jobs in which no step ran, re-run the failed jobs of that run once (the classification
and rerun that Stage 4 uses), keep waiting inside the existing pending budget, and refuse only when the rerun ends red
or cancelled again. The refusal text then says that a capacity cancel was re-run. The harness wrapper's
`preflight:base-ci` (`.agents/skills/holon_flow/scripts/flow_base_ci.py`) reports a capacity cancel by name, so a
coordinator who sees it knows a rerun is the fix.

### Expected gain and cost

- Gain: about `30 min` in this window (`803.9 s` gate wait, `380 s` stopped, `964.3 s` pre-flight wait on the sibling
  resume) and one wasted wrapper run; removes the hand rerun that the `CF-0166` rule asks the coordinator to do.
- Cost: one engine flow (the gate, a hermetic test with a fake checks probe) plus a small harness edit.
- 2026-12-08T23:50:38Z: Slice 1 drafted on HAC origin/main bc9eec7d: todo/intent-0842-hac-base-ci-capacity-rerun.json
  (touch set base_ci_gate.py, base_ci_capacity.py new, flow/github/ci_head_checks.py, flow/lazy_exports.json generated,
  tests/test_base_ci_capacity.py new, tests/flow/github/test_ci_head_checks.py). Design: a probe wrapper in a new leaf
  module re-runs a no-step cancelled run once and shows it pending inside the existing budget; base_ci_gate.py (343 of
  350 lines) changes by at most 6 lines and gains no flow import; pipeline.py is not touched. Not prototyped. This is
  the only drafted intent that regenerates lazy_exports.json. The harness wrapper part (flow_base_ci.py names a capacity
  cancel) is a separate harness edit. Disjoint from the 0843 slice, so the two may run together. launch_readiness exit 1
  only on the solo whole-tree-ratchet flow hac-complexity-final-s5b (it holds the scan roots until it lands); exit 0
  with --exclude-slug hac-complexity-final-s5b. holon intent-check: Missing none, no violation, exit 1 on advisory
  companion proposals only; intent_coverage COVERED (todo/intent-coverage-0842.json). Pairwise disjoint from the other
  nine drafted HAC intents. Not launched.
- 2026-12-09T01:19:48Z: Launched flow hac-base-ci-capacity-rerun on claude-agent/claude-fable-5-2 from HAC origin/main
  8a937b51 (intent re-validated: intent-check Missing none, launch_readiness exit 0, the six scope files unchanged since
  bc9eec7d). Worktree apps/holon-agentic-coder/flow-hac-base-ci-capacity-rerun, intent branch
  I-1796777486-hac-base-ci-capacity-rerun/_. Stage 1 ok (23 s), Stage 2 ok (1072.6 s), Stage 3 admitted with no overlap;
  executor running.
- 2026-12-09T01:56:18Z: Stage 3 ended success (2763.1 s) but the execution record says it stopped at its Step 4: one
  full-suite failure outside the touch set,
  apps/sandbox-executor/tests/test_import_cycle.py::test_module_import_cycles_are_ratcheted (MAX_MODULE_IMPORT_CYCLES =
  1; the function-local import of gh_run_rerunner inside ci_head_checks.capacity_rerun adds a second cycle
  ci_head_checks <-> ci_head_reruns). Intent assumption A5 falsified: it was checked only against
  tests/test_import_cycle_ratchet.py. PR #697 opened; Stage 4 running, not stopped.
- 2026-12-09T04:53:29Z: PR #697 head 291a713e7d2aac0839468f476c9d3cb509b78f4c approved (3/3 reviewers, iteration 3,
  claude-opus-5-5 after fable quota step-down), calibrated, model claude-opus-5-5, CI green, MERGEABLE/CLEAN

## Acceptance

- A base head whose only non-green check is a cancelled job with no executed step is re-run once by the gate, and the
  flow proceeds when the rerun is green; a hermetic test covers it.
- A base head with a failed job, or a cancelled job that ran steps, is refused as today; a test covers both.
- A second cancel after the rerun is refused with a message that names the capacity cancel and the rerun.
- `uv run pytest` and `uv run task lint` pass in the target.

## Acceptance (slice 1: the base CI gate re-runs a capacity-cancelled job once)

- A base head whose only non-green check is a cancelled job with no executed step is re-run once by the gate, and the
  flow proceeds when the re-run is green; a hermetic test covers it.
- A base head with a failed job, or a cancelled job that ran steps, is refused as today; a test covers both.
- A second cancel after the re-run is refused with a message that names the capacity cancel and the re-run.
- apps/sandbox-executor/src/sandbox_executor/base_ci_gate.py stays at or below 350 lines and imports nothing from
  sandbox_executor.flow; apps/sandbox-executor/tests/test_base_ci_gate.py and
  apps/sandbox-executor/tests/flow/test_pipeline_base_ci_gate.py pass unchanged.
- uv run pytest and uv run task lint pass.

## Resolution

Delivered via [PR #697](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/697) and merged into `main`
(`b383a44f`):

- **Key Architectural Deliverables**: new leaf module `base_ci_capacity.py` wraps the base CI gate's head-checks probe.
  A cancelled job with no executed step is re-run once (per run id); a failed job, a cancelled job that ran steps, or a
  cancel without run id is refused as before. A second cancel after the re-run is refused with a message naming the
  capacity cancel and the re-run. `capacity_rerun` in `ci_head_checks.py` supplies the step check and the rerunner.
- **Verification & Tests**: hermetic `tests/test_base_ci_capacity.py` and `tests/flow/github/test_ci_head_checks.py`
  additions; `main_ci_check` reports `MAIN GREEN` on `9011e896` after the merge.
- **Holon Flow Traversal**: all 5 stages completed; Stage 5 calibration `success` (`pr_readiness.py`: consensus,
  calibration and pipeline gates ok, review verdict APPROVED).

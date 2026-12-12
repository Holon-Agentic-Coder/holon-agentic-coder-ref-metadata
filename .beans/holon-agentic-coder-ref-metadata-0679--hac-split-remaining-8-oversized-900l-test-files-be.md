---
# holon-agentic-coder-ref-metadata-0679
title: "HAC: split remaining 8 oversized (>900L) test files below 800L and migrate them off unittest"
status: completed
type: task
priority: normal
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - tests
  - modularity
created_at: 2026-12-03T07:29:08Z
updated_at: 2026-12-04T02:39:53Z
---

## Problem

At `holon-agentic-coder@f009800b7`, Aspect 7 still has `tests.files_over_900 == 8` oversized test modules (including
`tests/flow/test_pipeline.py` `985L`, `tests/test_host_worktree_sandbox.py` `964L`, `tests/test_review_ci_wait.py`
`964L`, `tests/flow/review/test_loop.py` `952L`, `tests/test_calibrate_rerun.py` `950L`), risking >1,000-line ceiling
breaches whenever new regression tests are added (`CF-0080`).

## Proposed Change

Split each of the `8` `>900L` test files into cohesive `<800L` feature-focused modules using pure `pytest` (introducing
zero new `unittest` imports) via disjoint per-file Holon flows.

## Acceptance Criteria

- [x] All `8` `>900L` test files in `apps/sandbox-executor/tests/` are split into `<800L` modules using pure `pytest`
      (`tests.files_over_900 == 0` in `ecosystem_audit.py` and zero new `unittest` imports).
- [x] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Notes

- Target repository: `holon-agentic-coder` (`origin/main@f009800b7`).
- Source: `/ecosystem-audit` Aspect 7 gap (`8.3 / 10 -> 9.5+ / 10`).
- **Audit update (`2026-12-03`, `holon-agentic-coder@3fdece020`):** `tests.files_over_900` grew **`8 -> 9`** because
  `PR #482` (`69a6be173`) grew `apps/sandbox-executor/tests/test_preflight.py` from `870L` to **`999L`** (temporarily
  hitting `1,024L` in Stage 4 iter 2). Include `tests/test_preflight.py` (`999L`, splitting image-commit tests into
  `tests/test_preflight_image_commit.py`) in this split wave so `tests.files_over_900 == 0`.

## Resolution

- **Slice 1 ([PR #510](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/510), merged `ed6adc0f4c` at
  `2026-12-03T20:44:38Z`, `hac-split-test-preflight-pytest`):** Completed all 5 stages (`antigravity-agent` /
  `gemini-4-neon`) splitting `tests/test_preflight.py` (`999L`) into `<750L` pure-`pytest` modules. Verified via
  `pr_readiness.py 510 --record` (`READY`, head `3634b0a4ca94ad23634c45d59802a1c3712813a2`, merge commit
  `ed6adc0f4c65340e4a658a9b555bcc584cf8d378`, consensus `APPROVED` 3/3 `0/0/0` on `aa1f9c18` carried over, `18/18` CI
  `SUCCESS`, calibration at `plans/I-1796301134-hac-split-test-preflight-pytest/P-1796301158-ANA-G4N_calibration.md`,
  Predicted EV `33.75`, Actual EV `43.44`, ΔEV `+9.69`).
- **Slice 2 ([PR #523](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/523), merged into `main` as
  `db509f25ee` at `2026-12-03T21:10:28Z`, `hac-split-sandbox-ci-gate-tests`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`), splitting `tests/test_host_worktree_sandbox.py` (`964L`, removing
  `unittest.mock` while keeping `_host_writable` / `_mount_pairs`) and `tests/test_ci_bookkeeping_gate.py` (`948L`) into
  `<=650L` pure-`pytest` modules (`test_host_worktree_sandbox_exec.py` and `test_ci_bookkeeping_gate_macos.py`).
  Verified via `pr_readiness.py 523 --record` (`READY`, head `dc9204c6f7d3d31d8c5586afc6666ea338a9e943`, consensus
  `APPROVED` on `782fad6a`, `18/18` CI `SUCCESS`, calibration at
  `plans/I-1796311475-hac-split-sandbox-ci-gate-tests/P-1796311498-ANA-G4N_calibration.md`, Predicted EV `35.68`, Actual
  EV `43.31`, ΔEV `+7.63`). Worktree `flow-hac-split-sandbox-ci-gate-tests`, local/remote branches, and state file
  pruned.
- **Slice 3 ([PR #527](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/527), merged into `main` as
  `90d04a0790` at `2026-12-03T21:11:06Z`, `hac-split-flow-loop-pipeline`):** Completed all 5 stages (`antigravity-agent`
  / `gemini-4-neon`), splitting `tests/flow/test_pipeline.py` (`985L -> 633L` + `test_pipeline_budgets_and_worktree.py`
  `471L`) and `tests/flow/review/test_loop.py` (`952L -> 506L` + `test_loop_gates_and_ci.py` `505L`) with zero
  `unittest` / `unittest.mock` imports. Verified via `pr_readiness.py 527 --record` (`READY`, head
  `01ee5c2ec118a4e4f8c3b1e5e3aae74502cfe4de`, consensus `APPROVED` on `3f2014a6`, `18/18` CI `SUCCESS`, calibration at
  `plans/I-1796312694-hac-split-flow-loop-pipeline/P-1796312717-ANA-G4N_calibration.md`, Predicted EV `56.35`, Actual EV
  `70.89`, ΔEV `+14.54`). Worktree `flow-hac-split-flow-loop-pipeline`, local/remote branches, and state file pruned.
- **Slice 4 ([PR #526](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/526), merged into `main` as
  `6b5a5cb07b` at `2026-12-03T21:11:06Z`, `hac-split-ci-wait-rerun-tests`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`), splitting `tests/test_review_ci_wait.py` (`964L`, extracting
  loop/fast-path/settle tests into `test_review_ci_wait_loop.py` while keeping `EXEC_TARGET`, `PENDING`, `FakeTime`,
  `_context`, `_github`) and `tests/test_calibrate_rerun.py` (`950L`, extracting warning/trigger tests into
  `test_calibrate_rerun_warnings.py` while keeping external helper imports), keeping all 4 files `<=650L` with zero
  `unittest` / `unittest.mock` imports. Verified via `pr_readiness.py 526 --record` (`READY`, head
  `4d689192a29c3ba22f56f03255bfe911c2ef1bcf`, consensus `APPROVED` 3/3 on `63322b62`, `18/18` CI `SUCCESS`, calibration
  at `plans/I-1796312988-hac-split-ci-wait-rerun-tests/P-1796313023-ANA-G4N_calibration.md`, Predicted EV `53.24`,
  Actual EV `65.44`, ΔEV `+12.20`). Worktree `flow-hac-split-ci-wait-rerun-tests`, local/remote branches, and state file
  pruned.
- **Slice 5 ([PR #544](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/544), merged into `main` as
  `a91ffcbca9` at `2026-12-03T22:52:50Z`, `hac-split-test-turn-supervisor`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`), splitting `tests/test_turn_supervisor.py` (`917L -> 640L`, `<= 650L`) and
  extracting `tests/test_turn_supervisor_sampler.py` (`262L`, `<= 400L`) with zero `unittest` / `unittest.mock` imports
  while preserving all shared helper exports used by `test_turns.py` and `test_turn_live_children.py`. Verified via
  `pr_readiness.py 544 --record` (`READY`, head `0e6938f5d2f95d3fe7a61235063c961bd8579d8d`, consensus `APPROVED` on
  `c4eb3f24`, `18/18` CI `SUCCESS`, calibration at
  `plans/I-1796334714-hac-split-test-turn-supervisor/P-1796334737-ANA-G4N_calibration.md`, Predicted EV `26.52` / Actual
  EV `33.32`, ΔEV `+6.80`). Worktree `flow-hac-split-test-turn-supervisor`, local/remote branches, and state file
  pruned; `tests/test_turns.py` (`966L`) and `tests/test_planner.py` (`940L`) remain `>900L`.
- **Audit update (`2026-12-03T21:50:23Z`, `holon-agentic-coder@37380da37`):** `PR #513` (`1cd11e860`, Bean `0680`
  Slice 1) added `111` lines to `apps/sandbox-executor/tests/test_turns.py`, growing it to **`966L`** (`>900L`).
  Currently `tests.files_over_900 == 3`: `tests/test_turns.py` (`966L`), `tests/test_planner.py` (`940L`), and
  `tests/test_turn_supervisor.py` (`917L`). Include `tests/test_turns.py` (`966L`) in this split wave so
  `tests.files_over_900 == 0`.
- **Slice 6 ([PR #553](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/553), merged into `main` as
  `8ffa6e624f1e9cf7688a2ef2e218734f26cbdc2c`, `hac-split-test-planner`):** Completed all 5 stages (`antigravity-agent` /
  `gemini-4-neon`), splitting `tests/test_planner.py` (`940L -> 463L`, `<= 500L`) and extracting
  `tests/test_planner_main.py` (`520L`, `<= 520L`) while migrating both completely off `unittest` / `unittest.mock` to
  pure `pytest` (`0` external importer breakage). Verified via `pr_readiness.py 553 --record` (`READY`, head
  `e71b9df210176e925f197987a852da3bd1530c9c`, consensus `APPROVED` on `3ba5e284`, `18/18` CI `SUCCESS`, Stage 5
  calibration `calibrate=success` at `plans/I-1796338937-hac-split-test-planner/P-1796338960-ANA-G4N_calibration.md`,
  Predicted EV `33.19` / Actual EV `40.38`, ΔEV `+7.19`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-split-test-planner`, local/remote `I-1796338937-hac-split-test-planner/*` branches, and state file pruned.
- **Slice 7 ([PR #555](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/555), merged into `main` as
  `5574ad58d8f85058ba88b457953beae0ca68f20d`, `hac-split-test-turns`):** Completed all 5 stages (`antigravity-agent` /
  `gemini-4-neon`), splitting the final `>900L` test module `tests/test_turns.py` (`966L -> 542L`, `<= 550L`) and
  extracting `tests/test_turns_telemetry.py` (`474L`, `<= 500L`, `TestTurnTokenAndTimingTelemetry`) while migrating both
  completely off `unittest` / `unittest.mock` to pure `pytest` (`0` `unittest` references). Verified via
  `pr_readiness.py 555 --record` (`READY`, head `1b6106ad28192a0a0c0b8839c5a7e7d66fe19bd0`, consensus `APPROVED` on
  `94efebcb`, `18/18` CI `SUCCESS`, Stage 5 calibration `calibrate=success` at
  `plans/I-1796340011-hac-split-test-turns/P-1796340033-ANA-G4N_calibration.md`, Predicted EV `35.73` / Actual EV
  `40.78`, ΔEV `+5.05`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree `flow-hac-split-test-turns`,
  local/remote `I-1796340011-hac-split-test-turns/*` branches, and state file pruned. Verified `tests > 900L == 0` on
  `main` (`693f81789`).

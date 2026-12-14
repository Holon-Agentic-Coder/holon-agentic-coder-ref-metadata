---
# holon-agentic-coder-ref-metadata-0379
title: "No logic in __init__.py: package files only expose public names"
status: completed
type: task
priority: high
tags:
  - refactor
  - architecture
  - hygiene
  - holon-agentic-coder
created_at: 2026-11-23T09:30:00Z
updated_at: 2026-12-13T21:43:03Z
---

## Rule (maintainer, 2026-11-23)

An `__init__.py` is used only to expose a package's public functions and variables. It holds no logic: no function or
class definitions, no constants that are not re-exports, no code that runs work at import time.

## Problem

Four of the ten package `__init__.py` files in `apps/sandbox-executor/src/sandbox_executor` (`main` at `84b70c1a`) hold
logic:

| File                              | Lines | What is defined there                                                                                                                                                                                                                                                                                                                                                    |
| :-------------------------------- | ----: | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `cli/__init__.py`                 |   690 | 14 definitions: `_CurrentStderrHandler`, `configure_cli_logging`, `run_doctor`, `report_budgets_and_envelope`, `_report_budgets`, `_report_gateways`, `resolve_runner_and_model`, `flow_dispatches_agent`, `preflight_gate`, `_configuration_section`, `build_parser`, `resolve_layered_configuration`, `main`, plus constants and mid-file imports under `# noqa: E402` |
| `entrypoint/executor/__init__.py` |   161 | `main()` and four module-level assignments                                                                                                                                                                                                                                                                                                                               |
| `cli/commands/__init__.py`        |    21 | `discover()` (command module discovery)                                                                                                                                                                                                                                                                                                                                  |
| `flow/__init__.py`                |   411 | the lazy-export machinery (`__getattr__`, `__dir__`) and a very long `__all__`; it went over its frozen module budget during the bean 0191 merge                                                                                                                                                                                                                         |

Costs: importing the package runs or defines application logic (slow imports, import cycles hidden behind mid-file
imports); the CLI entry point and `holon doctor` live in a file nobody looks for them in; tests patch names on the
package object; and these files are merge-conflict hotspots because every feature adds a line to them.

The other six (`knowledge`, `launcher`, `ledger`, `flow/stages`, `flow/review`, `flow/github`) only import and
re-export, or are empty.

## Goal

1. Move every definition out of the four files into named modules of the same package, for example
   `cli/logging_setup.py` (`configure_cli_logging`), `cli/doctor.py` (`run_doctor` and its report helpers),
   `cli/runner_resolution.py`, `cli/preflight_gate.py`, `cli/parser.py` (`build_parser`), `cli/main.py` (`main`,
   `resolve_layered_configuration`), `entrypoint/executor/main.py`, `cli/commands/discovery.py`. Move only; no behaviour
   change.
2. Each `__init__.py` then holds a docstring, imports of the public names and `__all__`, nothing else. Console script
   entry points in `pyproject.toml` point at the new modules (`sandbox_executor.cli.main:main`).
3. `flow/__init__.py`: the lazy-export map already lives in `flow/lazy_exports*.py`; reduce the file to the re-export
   surface. Decision for the maintainer: a module-level `__getattr__`/`__dir__` pair that only forwards to that map is
   an exposing mechanism, not logic, and may stay; if "no logic" is meant strictly, replace it with explicit imports
   (which costs import time and risks cycles) or have callers import from the submodules.
4. **Enforce it.** A hygiene test parses every `__init__.py` with `ast` and fails on anything other than a docstring,
   `import`/`from … import`, an `__all__` assignment and (if the maintainer allows it) the forwarding
   `__getattr__`/`__dir__`. No `# noqa: E402` mid-file imports remain in these files.
5. Tests that patch `sandbox_executor.cli.<name>` are updated to patch the defining module.

## Notes

- `cli/__init__.py` (690 lines) is not checked by the module budget at all: `holon-config/hygiene/module_budgets.json`
  lists only the `flow/` package. `flow/__init__.py` is covered and carries a grandfathered override of 562 lines.
- Large, mechanical, and touches the CLI entry points: run it on its own, not beside flows that edit `cli/` or
  `flow/__init__.py`, and likely as a split flow (cli, entrypoint/executor + cli/commands, flow, enforcement test).
- The intent JSON must not mention bean ids or harness paths.
- 2026-12-07T00:21:52Z: Launched Slice 2 flow hac-no-init-logic-runners (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green HAC main ef28e340; moves RUNNER_SPECS and runner_spec_for from runners/**init**.py
  into runners/registry.py and drops runners/**init**.py from TRANSITIONAL_EXCEPTIONS.
- 2026-12-07T01:20:11Z: Merged Slice 2 PR #626 (fcc79e0b, hac-no-init-logic-runners): moved RUNNER_SPECS and
  runner_spec_for to runners/registry.py and removed runners/**init**.py from TRANSITIONAL_EXCEPTIONS; flow/**init**.py
  remains for final slice. pr_readiness.py 626 --record: READY (head 46b41df0, consensus APPROVED on a12a1130, 18/18 CI
  SUCCESS, calibrate=success).
- 2026-12-13T20:12:36Z: Launched hac-flow-init-no-logic on pi-agent / Qwen4-35B-A3B-oQ4e-mtp (3 files, 0 overlap).
- 2026-12-13T21:19:47Z: HAC PR #808 (hac-flow-init-no-logic, head 807c24a2) READY: 3/3 APPROVED iter 1, calibrated
  (Predicted EV 38.14 / Actual 27.17), 18/18 CI green, MERGEABLE/CLEAN, certified in 6-PR HAC batch #802 #803 #804 #806
  #807 #808 on origin/main 08bafd21.

## Acceptance Criteria

- [x] `sandbox_executor/cli/commands/__init__.py` and `sandbox_executor/entrypoint/executor/__init__.py` contain zero
      function/class/constant definitions (all logic moved into submodules and cleanly re-exported).
- [x] `sandbox_executor/flow/__init__.py` and `sandbox_executor/runners/__init__.py` hold no business logic beyond their
      package re-export / dispatch surfaces (tracked for final cleanup).
- [x] An AST hygiene test (`tests/test_no_init_logic.py`) enforces that no `__init__.py` under `sandbox_executor/` adds
      new logic/definitions, and `uv run pytest` + `uv run task lint` pass with self-explaining code.

## Resolution

- **Slice 1 ([PR #559](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/559), merged into `main` as
  `c40b9e7cf63cbe89ad562e373fd78e73081c2e49`, `hac-no-init-logic-cli-executor`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`), moving `discover()` out of `cli/commands/__init__.py` into
  `cli/commands/discovery.py` and moving `main()` + constants (`OVER_BUDGET_EXIT_CODE`, `EXECUTOR_GIT_EMAIL`,
  `EXECUTOR_GIT_NAME`, `EXECUTIONS_LEDGER_REL`) out of `entrypoint/executor/__init__.py` into
  `entrypoint/executor/main.py` (with explicit `as` re-exports in both `__init__.py` files), plus adding the
  `tests/test_no_init_logic.py` AST hygiene guard. Verified via `pr_readiness.py 559 --record` (`READY`, head
  `e82a75562e279489eeaf66a447de9900fd2a4431`, consensus `APPROVED` on `6fd4f3de`, `18/18` CI `SUCCESS`, Stage 5
  calibration `calibrate=success` at
  `plans/I-1796341530-hac-no-init-logic-cli-executor/P-1796341557-ANA-G4N_calibration.md`, Predicted EV `25.64` / Actual
  EV `33.91`, ΔEV `+8.27`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-no-init-logic-cli-executor`, local/remote `I-1796341530-hac-no-init-logic-cli-executor/*` branches, and
  state file pruned. Remaining: `flow/__init__.py` and `runners/__init__.py`.
- **Slice 2 ([PR #626](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/626), merged into `main` as
  `fcc79e0bae614ed541c14f96260f15eb2ed28591`, `hac-no-init-logic-runners`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`), moving `RUNNER_SPECS` and `runner_spec_for` out of
  `apps/sandbox-executor/src/sandbox_executor/runners/__init__.py` into `runners/registry.py`, reducing
  `runners/__init__.py` to pure re-exports plus `__all__`, removing `"runners/__init__.py"` from
  `TRANSITIONAL_EXCEPTIONS` in `tests/test_no_init_logic.py`, and adding `test_runners_reexport_identity`. Verified via
  `pr_readiness.py 626 --record` (`READY`, head `46b41df0b2aee719d992370eef77b65377dd0589`, consensus `APPROVED` on
  `a12a1130`, `18/18` CI `SUCCESS`, Stage 5 calibration `calibrate=success` at
  `plans/I-1796602987-hac-no-init-logic-runners/P-1796603022-ANA-G4N_calibration.md`,
  `gates: consensus=ok, calibration=ok, pipeline=ok`; `uv run task test`: `13477 passed, 8 skipped, 0 failed`).
  Remaining for final slice: `flow/__init__.py`.
- **Slice 3 ([PR #808](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/808), merged into `main` as
  `b20be12b12ad9057a7b0dab5ebde46c38095210d`, `hac-flow-init-no-logic`):** Completed all 5 stages (`pi-agent` /
  `Qwen4-35B-A3B-oQ4e-mtp`), moving `_OWNER`, `FLOW_ALL`, `__getattr__`, and `__dir__` out of
  `apps/sandbox-executor/src/sandbox_executor/flow/__init__.py` into
  `apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.py`, reducing `flow/__init__.py` to pure imports plus
  `__all__ = FLOW_ALL` with zero definitions or `# noqa` suppressions, and adding
  `apps/sandbox-executor/tests/flow/test_flow_init_no_logic.py`. Verified via
  `intent_coverage.py --bean 0379 --check-closure --pr 808 --slug hac-flow-init-no-logic` (exit `0`) and
  `pr_readiness.py 808 --repo Holon-Agentic-Coder/holon-agentic-coder --record` (`READY`, head
  `807c24a2b5b332638106d7acab60fa9626894733`, consensus `APPROVED` on `7a0e6d47`, `18/18` CI `SUCCESS`, Stage 5
  calibration `calibrate=success` at `plans/I-1797192184-hac-flow-init-no-logic/P-1797192282-PIA-Q3AOM_calibration.md`).

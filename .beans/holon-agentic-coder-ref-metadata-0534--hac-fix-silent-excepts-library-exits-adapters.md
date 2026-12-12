---
# holon-agentic-coder-ref-metadata-0534
title: "Eliminate silent except-pass catches, library sys.exit calls, and GitHub/Git adapter error gaps"
status: completed
type: bug
priority: normal
tags:
  - holon-agentic-coder
  - resilience
  - error-handling
created_at: 2026-11-26T13:35:00Z
updated_at: 2026-12-07T01:20:11Z
---

## Problem

Three `except Exception: pass` blocks silently swallow failures (including temporary credential cleanup), library
modules call `sys.exit(1)` instead of raising domain exceptions, `GitHubAdapter` bypasses `parse_gh_json` and drops
`self.proxy_env` in `gh()`, and `git.py` raises untyped `RuntimeError` exceptions.

## Evidence

- Silent `except Exception: pass` at `apps/sandbox-executor/src/sandbox_executor/launcher/containers.py:211` (temp
  credential cleanup), `agent_runner.py:433`, and `flow/pipeline.py:430` (among 133 broad `except Exception` blocks).
- `sys.exit(1)` inside library modules: `agent_runner.py:380,686` and `launcher/mounts.py:84`.
- `flow/github/adapter.py:91` calls raw `json.loads` rather than `parse_gh_json`; `GitHubAdapter.gh()` at lines
  `114-116` omits `self.proxy_env`.
- `git.py:43`: raises generic `RuntimeError` instead of a structured `GitCommandError`.

## Proposed Change

1. Replace the 3 silent `except Exception: pass` blocks with narrowed exception types and explicit warning/cleanup
   logging (and triage/narrow the highest-risk remaining broad `except Exception` catches).
2. Replace `sys.exit(1)` in `agent_runner.py` and `launcher/mounts.py` with typed exceptions handled at the CLI
   entrypoint boundary.
3. Update `flow/github/adapter.py:91` to use `parse_gh_json` and pass `self.proxy_env` through `GitHubAdapter.gh()`.
4. Introduce a typed `GitCommandError` in `git.py` carrying `returncode`, `cmd`, and `stderr`.

## Acceptance Criteria

- Zero silent `except Exception: pass` blocks remain in `src/sandbox_executor/`.
- No library module calls `sys.exit(...)` outside CLI/script entrypoints.
- `GitHubAdapter.gh()` respects `proxy_env` and surfaces malformed `gh` JSON via `parse_gh_json`; `git.py` raises
  `GitCommandError`.

## Notes

- Target repository: `holon-agentic-coder` (evaluated at `HEAD f1e18bcd`).
- Source: 2026-11 ecosystem architecture & source-code review (`docs/ecosystem-audit-report-2026-11.md`).
- 2026-12-07T00:21:52Z: Launched final AC2 slice flow hac-agent-runner-exit-error (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green HAC main ef28e340; replaces remaining two sys.exit(1) calls in agent_runner.py with
  CliRefusal and clears _PENDING_LIBRARY_SYS_EXIT.

## Flow

- **Slice 1 (`hac-silent-except-agent-runner`):** Merged into `main` via
  [PR #453](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/453) (`579c13e245`) via
  `todo/intent-0534-silent-except-agent-runner.json` (`todo/intent-coverage-0534.json`), replacing the silent
  `except Exception: pass` in `agent_runner.py` with narrowed handling and tests in `tests/test_agent_runner.py`
  (`16/16` CI checks `SUCCESS`).
  - **Readiness (`pr_readiness.py --record`)**: Head `df65de5f`, Consensus `APPROVED` (`8e241c9e`), Stage 5 calibration
    `calibrate=success` (`plans/I-1795817858-hac-silent-except-agent-runner/P-1795817889-ANA-G4N_calibration.md`),
    `gates: consensus=ok, calibration=ok, pipeline=ok`. Bean stays `in-progress` for remaining catches, `sys.exit`,
    adapter, and `git.py` slices.
- Remaining `launcher/containers.py` / `flow/pipeline.py` except-pass catches, `sys.exit(1)` refactors, and
  `GitHubAdapter` / `GitCommandError` slices are deferred (`todo/intent-coverage-0534.json`).
- **Audit update (`2026-11-28T00:01Z`, `27b4197e7`):** `PR #444` (`ec16d88c3`, narrow broad excepts) + `PR #453`
  (`579c13e24`, `agent_runner.py`) reduced `except Exception` in `src/` from `137` (`3` silent `pass`) to **`131` (`2`
  silent `pass` at `flow/pipeline.py:392` and `launcher/containers.py:255`)**.
- **Slice 2 ([PR #492](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/492), merged into `main` as
  `fc4d1654d908fafeae8b656a2c3ddd455ba93327` at `2026-12-03T07:08:31Z`):** Introduced typed
  `GitCommandError(RuntimeError)` in `apps/sandbox-executor/src/sandbox_executor/git.py` (with leaf helpers in
  `git_paths.py`), replaced the silent `except Exception: pass` in `flow/pipeline.py`, and added tests in
  `tests/test_git_error.py` and `tests/flow/test_pipeline.py`.
  - **Readiness (`pr_readiness.py 492 --record`)**: Head `0cd94a673e0833b63683b0c01f62cb6fe9901a6c`, Consensus
    `APPROVED` (`467f4dc5`), `18/18` CI `SUCCESS`, Stage 5 calibration at
    `plans/I-1796266195-hac-git-error-pipeline-except/P-1796266219-ANA-G4N_calibration.md`.
  - **Status**: Worktree and branches pruned. Bean stays `in-progress` for remaining silent catch
    (`launcher/containers.py`), library `sys.exit(...)` removals (`agent_runner.py`, `launcher/mounts.py`), and
    `GitHubAdapter.gh()` `parse_gh_json` / `proxy_env` fixes.
- **Slice 3 ([PR #515](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/515), merged into `main` as
  `6cab63f358` at `2026-12-03T21:04:56Z`):** Completed all 5 stages (`antigravity-agent` / `gemini-4-neon`,
  `todo/intent-0534-hac-containers-silent-except-gh-adapter.json`, run as `hac-containers-silent-except-gh`) replacing
  the final silent `except Exception: pass` in `launcher/containers.py` with redacted warning logging and hardening
  `flow/github/adapter.py` (`parse_gh_json` in `open_or_update()` and `self.proxy_env` in `gh()`), with unit tests in
  `tests/flow/github/test_adapter.py` and `tests/test_container_cleanup_logging.py`. Worktree
  `flow-hac-containers-silent-except-gh`, local/remote branches, and state file pruned.
  - **Readiness (`pr_readiness.py 515 --record`):** Head `fcca44f5ece3c7764552b9d63b824aefabeaa581`, Consensus
    `APPROVED` (`2d654838`, 3/3 reviewers), `18/18` CI `SUCCESS`, Stage 5 calibration at
    `plans/I-1796303284-hac-containers-silent-except-gh/P-1796303309-ANA-G4N_calibration.md`,
    `gates: consensus=ok, calibration=ok, pipeline=ok`.
- **Slice 4 ([PR #530](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/530), merged into `main` as
  `c011a9704a` at `2026-12-03T21:12:03Z`, `hac-fix-silent-except-pass`):** Completed all 5 stages (`antigravity-agent` /
  `gemini-4-neon`), eliminating all 5 remaining uncontested silent `except: pass` handlers across
  `config_env_report.py`, `entrypoint/agent_output_block.py`, `flow/partial_salvage.py`, `launcher/coherence.py`, and
  `scripts/check_ci_runtime_budget.py` (keeping hub `scripts/pre_commit_check.py` out of scope), with AST +
  fallback-behavior tests in `tests/test_silent_except_pass_guard.py`. Verified via `pr_readiness.py 530 --record` (head
  `4a5797698aad67823f072a5682796bb7e9124f5f`, consensus `APPROVED` 3/3 on `b78516307b986906f2917018ced2f298ca2f184b`,
  `18/18` CI `SUCCESS`, calibration at
  `plans/I-1796321059-hac-fix-silent-except-pass/P-1796321082-ANA-G4N_calibration.md`, Predicted EV `43.71`, Actual EV
  `52.72`, ΔEV `+9.01`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree `flow-hac-fix-silent-except-pass`,
  local/remote branches, and state file pruned; library `sys.exit(1)` removal in `agent_runner.py` stays deferred to
  Slice 5.
- **Audit update (`2026-12-03T21:50:23Z`, `holon-agentic-coder@37380da37`):** `silent_except_pass` dropped `8 -> 2`,
  leaving only `apps/sandbox-executor/src/sandbox_executor/turns.py:199` (`process_name` `/proc/<pid>/comm` `OSError`
  fallback to `ps`) and `scripts/pre_commit_check.py:89` (`get_git_files` `except Exception: pass`); include both in
  Slice 5 alongside library `sys.exit(1)` removals so `silent_except_pass == 0`.
- **Slice 5 ([PR #550](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/550), merged into `main` as
  `b7995ecaaf439f8e758e32f07a3fe393cdbacd6e`, `hac-zero-silent-except-pass`):** Verified via
  `pr_readiness.py 550 --record` (`READY`, head `f0099ac0d8d094e35897b8231b5da43302f8e939`, consensus `APPROVED` on
  `62b11e2b`, `18/18` CI `SUCCESS`, Stage 5 calibration `calibrate=success` at
  `plans/I-1796336788-hac-zero-silent-except-pass/P-1796336814-ANA-G4N_calibration.md`, Predicted EV `50.12`, Actual EV
  `64.12`, ΔEV `+14.00`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Eliminates the remaining
  `silent_except_pass` sites in `turns.py` and `scripts/pre_commit_check.py` (`silent_except_pass == 0`). Worktree
  `flow-hac-zero-silent-except-pass`, local/remote `I-1796336788-hac-zero-silent-except-pass/*` branches, and state file
  pruned; library `sys.exit(1)` removal in `agent_runner.py` and `launcher/mounts.py` stays open on this bean.

- Progress (`2026-12-05T10:05:49Z`): [HAC PR #577](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/577)
  (`304878a232`) (`hac-library-sys-exit`, READY) merged 2026-12-05: 12 library `sys.exit` calls replaced by
  `exit_errors.py` domain exceptions handled once in `cli/main.py`, guard `tests/test_library_sys_exit_guard.py`.
  Remaining for AC 2: `agent_runner.py` lines 384 and 661 (`sys.exit(1)`), held in the guard's pending set.

## Resolution

All acceptance criteria delivered across seven slices in `Holon-Agentic-Coder/holon-agentic-coder`:

- **Delivered Slices**:
  - [PR #453](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/453) (`579c13e245`,
    `hac-silent-except-agent-runner`): replaced silent `except Exception: pass` in `agent_runner.py`
    (`pr_readiness.py 453 --record`: `READY`, head `df65de5f`, consensus `APPROVED` on `8e241c9e`, Stage 5 calibration
    `calibrate=success`, `16/16` CI `SUCCESS`).
  - [PR #492](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/492) (`fc4d1654d9`,
    `hac-git-error-pipeline-except`): introduced typed `GitCommandError` in `git.py` and replaced silent
    `except Exception: pass` in `flow/pipeline.py` (`pr_readiness.py 492 --record`: `READY`, head `0cd94a67`, consensus
    `APPROVED` on `467f4dc5`, Stage 5 calibration `calibrate=success`, `18/18` CI `SUCCESS`).
  - [PR #515](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/515) (`6cab63f358`,
    `hac-containers-silent-except-gh`): replaced silent `except Exception: pass` in `launcher/containers.py` and
    hardened `flow/github/adapter.py` (`parse_gh_json` + `self.proxy_env`) (`pr_readiness.py 515 --record`: `READY`,
    head `fcca44f5`, consensus `APPROVED` on `2d654838`, Stage 5 calibration `calibrate=success`, `18/18` CI `SUCCESS`).
  - [PR #530](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/530) (`c011a9704a`,
    `hac-fix-silent-except-pass`): eliminated 5 uncontested `except: pass` handlers and added
    `tests/test_silent_except_pass_guard.py` (`pr_readiness.py 530 --record`: `READY`, head `4a579769`, consensus
    `APPROVED` on `b7851630`, Stage 5 calibration `calibrate=success`, `18/18` CI `SUCCESS`).
  - [PR #550](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/550) (`b7995ecaaf`,
    `hac-zero-silent-except-pass`): eliminated remaining `silent_except_pass` sites in `turns.py` and
    `scripts/pre_commit_check.py` (`silent_except_pass == 0`; `pr_readiness.py 550 --record`: `READY`, head `f0099ac0`,
    consensus `APPROVED` on `62b11e2b`, Stage 5 calibration `calibrate=success`, `18/18` CI `SUCCESS`).
  - [PR #577](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/577) (`304878a232`,
    `hac-library-sys-exit`): replaced 12 library `sys.exit` calls with `exit_errors.py` domain exceptions handled in
    `cli/main.py` and added `tests/test_library_sys_exit_guard.py` (`READY`).
  - **Final Slice — [PR #627](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/627) (`39b5dd5c`,
    `hac-agent-runner-exit-error`)**: replaced the last two library `sys.exit(1)` calls in
    `apps/sandbox-executor/src/sandbox_executor/agent_runner.py` (`StandardAgentRunner.validate` and `get_runner`) with
    `raise CliRefusal()`, added `"agent_runner.py"` to `_CONVERTED_MODULES`, and emptied `_PENDING_LIBRARY_SYS_EXIT` in
    `apps/sandbox-executor/tests/test_library_sys_exit_guard.py`.
- **Verification & Tests (`#627`)**:
  - `uv run pytest apps/sandbox-executor/tests/test_library_sys_exit_guard.py apps/sandbox-executor/tests/test_agent_runner.py apps/sandbox-executor/tests/test_gemini_runner_purged.py`:
    `51 passed, 10 skipped, 0 failed`.
  - `uv run task test`: `13476 passed, 8 skipped, 0 failed`; `uv run task lint` and `scripts/check_module_budgets.py`
    passed (`agent_runner.py` 675 <= 782 lines).
- **Readiness (`pr_readiness.py 627 --record`) & Holon Flow Traversal (`#627`)**:
  - `READY`: head `da87c9ecfc5ec667646906caf228bedd65f2f5b8`, consensus `APPROVED` on `03c492d4`, `18/18` CI checks
    `SUCCESS`, Stage 5 calibration `calibrate=success`
    (`plans/I-1796602988-hac-agent-runner-exit-error/P-1796603023-ANA-G4N_calibration.md`),
    `gates: consensus=ok, calibration=ok, pipeline=ok`.
  - All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed cleanly across all slices.

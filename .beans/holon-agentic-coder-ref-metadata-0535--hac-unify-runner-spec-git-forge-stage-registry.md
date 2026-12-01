---
# holon-agentic-coder-ref-metadata-0535
title: "Make RunnerSpec single-source runner registration and add GitForge Protocol + stage registry"
status: completed
type: task
priority: normal
tags:
  - holon-agentic-coder
  - extensibility
  - architecture
created_at: 2026-11-26T13:35:00Z
updated_at: 2026-12-01T03:52:33Z
---

## Problem

Adding a new coding-agent runner still requires coordinated edits across ~8 files spanning Python, shell, and Docker
configs. Meanwhile, GitHub CLI (`gh`) calls are hardcoded with no forge `Protocol`, `flow/pipeline.py` dispatches stages
via hardcoded `if/elif`, only 2 `Protocol` classes exist across 341 modules, and `subprocess` is imported directly in 50
modules.

## Evidence

- Adding a runner spans `agent_runner.py`, `agent_defaults.py`, `launcher/mounts.py`, `entrypoint/role_dispatcher.sh`,
  `Dockerfile`, `docker-bake.hcl`, `env_registry.py`, and docs despite `runners/spec.py` (`RunnerSpec`).
- `flow/pipeline.py:176-199`: hardcoded `if/elif` stage dispatch.
- Only 2 `Protocol` definitions across 341 source files; no `GitForge` `Protocol` decoupling PR/CI operations from `gh`
  JSON; `subprocess` imported directly in 50 modules.

## Proposed Change

1. Make `RunnerSpec` (`runners/spec.py`) the single source of truth driving `agent_defaults.py`, `launcher/mounts.py`,
   and generated/manifested role-dispatcher runner metadata.
2. Define a `GitForge` `Protocol` implemented by `GitHubAdapter` so stage code depends on the protocol rather than `gh`
   subprocess internals.
3. Replace the `if/elif` stage dispatch in `flow/pipeline.py:176-199` with a declarative stage registry mapping stage
   enum/keys to handlers.

## Acceptance Criteria

- Runner mounts, defaults, and model-discovery hooks read from `RunnerSpec` without duplicating per-runner tables in
  `agent_defaults.py`.
- Pipeline stage dispatch uses a registry table and PR/CI consumers type against `GitForge`.

## Notes

- Target repository: `holon-agentic-coder` (evaluated at `HEAD f1e18bcd`).
- Related: Bean `0270` (dynamic model discovery).
- Source: 2026-11 ecosystem architecture & source-code review (`docs/ecosystem-audit-report-2026-11.md`).
- parked 2026-11-27: blocked by PR #412
  (`I-1795767086-stage4-carried-finding-clean/P-1795767114-ANA-G4N/E-1795767405-ANA-G4N/_`) on
  `apps/sandbox-executor/src/sandbox_executor/flow/review/loop.py`; resume from checkpoint
  `apps/holon-agentic-coder/flow-hac-stage-registry-git-forge/.holon/flow/checkpoint-hac-stage-registry-git-forge.json`
  when PR #412 merges.

## Flow

- **Slice 1 (`2026-11-27`, `hac-stage-registry-git-forge`):** Completed all 5 stages on `antigravity-agent` /
  `gemini-4-neon` and merged via [PR #431](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/431)
  (`755f49bbd8`):
  - **Deliverables**: Added `GitForge` `Protocol` in `flow/github/forge.py` implemented by `GitHubAdapter`, wired
    `flow/github/{ci,ci_final_head_seams,ci_head_reruns,ci_timing_rerun,merge,pr,review_post}.py` and
    `flow/review/loop.py` to depend on `GitForge`, and replaced the `if/elif` dispatch in `flow/pipeline.py` with a
    declarative stage registry (`flow/lazy_exports.py`, tested in `tests/flow/github/test_forge_protocol.py` and
    `tests/flow/test_pipeline_registry.py`).
  - **Readiness (`pr_readiness.py --record`)**: Head `0c1c1186`, Consensus `APPROVED` (`e6f7e7f7`), Stage 5 calibration
    `calibrate=success` (`plans/I-1795796484-hac-stage-registry-git-forge/P-1795796523-ANA-G4N_calibration.md`), `16/16`
    CI `SUCCESS`, `gates: consensus=ok, calibration=ok, pipeline=ok`. Bean stays `in-progress` for Slice 2.
- **Slice 2 (`2026-11-27`, `hac-runnerspec-single-source`):** Launched covering AC #1 (`RunnerSpec` single-source
  mounts, defaults, and model-discovery hooks across `runners/*.py`, `agent_defaults.py`, `launcher/mounts.py`, tested
  in `tests/test_agent_defaults.py` and `tests/test_runner_specs.py`, `todo/intent-coverage-0535.json`). Opened
  [PR #441](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/441), which halted at Stage 4 iter 1
  (`touch_set_violation`: resolver delegated `launcher/antigravity_mounts.py` and `launcher/pi_mounts.py` to
  `runners/`). Closed `#441` (`CF-0077`) and re-cut Slice 2 with the expanded 15-file scope including
  `launcher/antigravity_mounts.py`, `launcher/pi_mounts.py`, `tests/test_antigravity_mounts.py`, and
  `tests/test_pi_mounts.py`. Stage 3 execution (`E-1795813140-ANA-G4N`) passed `10875` tests but modified
  `apps/sandbox-executor/tests/test_self_doc_runners_launcher.py`; re-plan (`P-1795815148-ANA-G4N`) added it and parked
  cleanly at Stage 3 admission (`admission.state = "blocked"`, `CF-0078`) behind open
  [PR #428](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/428) (`prune-self-doc-test-copies`, which
  deletes `test_self_doc_runners_launcher.py`). Worktree `apps/holon-agentic-coder/flow-hac-runnerspec-single-source`
  and checkpoint
  `apps/holon-agentic-coder/flow-hac-runnerspec-single-source/.holon/flow/checkpoint-hac-runnerspec-single-source.json`
  preserved for immediate resume once PR #428 merges.

## Resolution

Slice 2 delivered via [PR #460](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/460) and merged into
`main` (`4f46380e5`); Slice 1 was delivered via
[PR #431](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/431) (`755f49bbd8`). Both acceptance criteria
are met:

- **Key Architectural Deliverables**: `RunnerSpec` (`runners/spec.py`) and the runner definitions
  (`runners/{antigravity,claude,codex,opencode,pi}.py`) now carry each runner's mounts, defaults and model-discovery
  metadata; `agent_defaults.py`, `launcher/mounts.py`, `launcher/antigravity_mounts.py` and `launcher/pi_mounts.py`
  derive from `RUNNER_SPECS` / `runner_spec_for()` with no per-runner tables (AC #1). `GitForge` `Protocol` and the
  pipeline stage registry landed in Slice 1 (AC #2).
- **Verification & Tests**: `tests/test_runner_specs.py`, `tests/test_agent_defaults.py`,
  `tests/test_antigravity_mounts.py`, `tests/test_pi_mounts.py`.
- **Readiness (`pr_readiness.py --record`)**: Head `43b9d772`, Consensus `APPROVED` (`b83f1d07`), Stage 5 calibration
  `calibrate=success` (`plans/I-1795823716-hac-runnerspec-single-source/P-1795823742-ANA-G4N_calibration.md`), `16/16`
  CI `SUCCESS`, `gates: consensus=ok, calibration=ok, pipeline=ok`.
- **Holon Flow Traversal**: all 5 stages completed (plan `P-1795823742-ANA-G4N`, execution `E-1796084131-CLA-CF5.2`).
- **Not covered**: item 1 of the proposed change also names generated role-dispatcher runner metadata
  (`entrypoint/role_dispatcher.sh`); no acceptance criterion requires it and neither slice changed it.

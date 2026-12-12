---
# holon-agentic-coder-ref-metadata-0531
title: "Break flow/entrypoint and ledger/knowledge import cycles and decompose ExecutionRun, planner, turns"
status: in-progress
type: task
priority: high
tags:
  - holon-agentic-coder
  - architecture
  - complexity
  - refactor
created_at: 2026-11-26T13:35:00Z
updated_at: 2026-12-10T09:14:24Z
---

## Problem

Bidirectional import cycles link `flow` ↔ `entrypoint` (11 imports each way) and `ledger` ↔ `knowledge`, while
`FlowContext.__post_init__` triggers proxy-resolution side effects during dataclass instantiation and `ExecutionRun`,
`entrypoint/planner.py:main`, and `turns.py:run_turn` carry extreme state/complexity counts.

## Evidence

- Bidirectional `flow` ↔ `entrypoint` cycle (11 imports in each direction, e.g.
  `apps/sandbox-executor/src/sandbox_executor/entrypoint/review_loop.py:51-56`, `flow/review/loop.py:16`,
  `flow/stages/execute.py:20`).
- `ledger` ↔ `knowledge` cycle (`ledger/rows.py:324` imports `CredentialRedactor` from `knowledge.records`).
- `review_target.py:12,127,159,186,223`: deferred private imports from `flow`.
- `flow/github/token_scopes.py:7`: imports from `launcher.mounts`.
- `flow/context.py:189-194`: `FlowContext.__post_init__` calls side-effecting `coherence.resolve_flow_proxy_choice()`.
- `entrypoint/executor/run.py:89-141`: 5-mixin god object `ExecutionRun` holding 42 mutable attributes.
- Complexity hotspots outside `run_review_loop` (Bean `0192`) and `calibration.py` (Bean `0197`):
  `entrypoint/planner.py:329` (`main`, CC=50, 321 lines) and `turns.py:543` (`run_turn`, CC=49, 189 lines, 18
  parameters).

## Proposed Change

1. Extract shared contracts, redaction interfaces, and review-target models into leaf modules to break `flow` ↔
   `entrypoint`, `ledger` ↔ `knowledge`, `flow/github` → `launcher`, and `review_target` → `flow._*` cycles, guarded by
   an automated import-layer test.
2. Move `coherence.resolve_flow_proxy_choice()` out of `FlowContext.__post_init__` into an explicit factory/builder.
3. Replace `ExecutionRun`'s 5-mixin inheritance with composed collaborators, and decompose `entrypoint/planner.py:main`
   and `turns.py:run_turn` using typed config/request parameter objects.

## Acceptance Criteria

- Automated import-layer test verifies zero circular dependencies across `flow`, `entrypoint`, `ledger`, `knowledge`,
  `launcher`, and `runners`.
- `FlowContext(...)` construction is pure (zero proxy/network/subprocess side effects).
- `planner.py:main`, `turns.py:run_turn`, and `ExecutionRun` meet Ruff complexity limits without bloated parameter lists
  or 5-mixin state bags.

## Notes

- Target repository: `holon-agentic-coder` (evaluated at `HEAD f1e18bcd`; re-verified at `2a83e4cc7`).
- Related existing beans: Bean `0192` (`run_review_loop`/`run_review_stage`), Bean `0197` (`calibration.py`), Bean
  `0152`/`0489` (module budgets).
- Source: 2026-11 ecosystem architecture & source-code review (`docs/ecosystem-audit-report-2026-11.md`).
- **Audit update (2026-11-27T11:52Z, `2a83e4cc7`):** `entrypoint <-> flow` (`12<->15`) and `knowledge <-> ledger`
  (`4<->1`) cycles remain (PR `#415` / `0615` import-cycle ratchet is `3/3 APPROVED` + `CLEAN`, awaiting merge);
  `flow/review/loop.py` (`run_review_loop`) grew after `#412` to `947` lines (`3` lines below its `950`-line budget
  override) and `CC=219` (up from `207`), while `planner.py:main` (`49`) and `turns.py:run_turn` (`49`) stay elevated.
- 2026-12-07T07:24:41Z: Launched Slice 9 flow hac-decompose-execution-run (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green HAC main 7984828a: replaces ExecutionRun 5-mixin inheritance in
  entrypoint/executor/run.py with composed collaborators while keeping PrePushSteps/test seams compatible (intent
  todo/intent-0531-hac-decompose-execution-run.json, coverage todo/intent-coverage-0531.json).
- 2026-12-07T08:12:21Z: Slice 9 READY: HAC PR #642 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/642,
  head 16c80f241007f78b8d773d889883a5e64f9beda5, MERGEABLE/CLEAN) completed all 5 stages on
  antigravity-agent/gemini-4-neon. pr_readiness.py 642 --record: consensus APPROVED on 4f3b4878, Stage 5 calibrated
  (plans/I-1796628326-hac-decompose-execution-run/P-1796628352-ANA-G4N_calibration.md, Predicted EV 58.20 / Actual EV
  59.48, delta +1.28), 18/18 CI checks SUCCESS (gates: consensus=ok, calibration=ok, pipeline=ok); awaiting maintainer
  merge.
- 2026-12-07T08:16:55Z: Slice 9 (PR #642, hac-decompose-execution-run) merged into main
  (de54ca82c94a9352dce9f023a1ce77e88a2a6e47) at 2026-12-07T08:12:37Z; pr_readiness.py 642 --record: READY (head
  16c80f24, APPROVED on 4f3b4878, Stage 5 calibrated
  plans/I-1796628326-hac-decompose-execution-run/P-1796628352-ANA-G4N_calibration.md, 18/18 CI SUCCESS, gates:
  consensus=ok, calibration=ok, pipeline=ok); MAIN GREEN (de54ca82); rebuilt holon images/CLI. Keep status: in-progress
  because flow <-> entrypoint import cycle and pure FlowContext still remain.
- 2026-12-10T09:14:24Z: Drafter 2026-12-10 (no intent): the remaining 15-module cycle (flow package hub with git_refs,
  review_target, review_ensemble, context, run_lock ...) needs git_refs split into a leaf module and its pinned/derived
  names moved, which edits flow/lazy_exports.json and flow_export_map.py EXTRA_EXPORTS (held by the running 0713
  shallow-exports-b flow). Cuts identified: run_lock imports process_reaper from the flow package -> import the
  submodule; review_target's lazy imports from the flow package -> flow.git_refs (alone this splits the one cycle into
  two, so it must land with the git_refs leaf split); git_refs is the hub of 4 sub-cycles (combined_base,
  execution_workspace->partial_head, review_target, context->review_ensemble->review_target). Draft once exports-b
  merges.

## Flow

- **Slice 1 (`2026-11-27`, `hac-ledger-knowledge-cycle`):** Merged into `main` via PR
  [`#439`](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/439) (`c1125726a1`). Extracts
  `CredentialRedactor` into acyclic leaf module `sandbox_executor/credential_redactor.py`, re-exports it from
  `knowledge/records.py`, updates `ledger/rows.py` so `sandbox_executor.ledger` has zero imports from
  `sandbox_executor.knowledge`, and verifies via AST + parity tests in `tests/test_ledger_knowledge_acyclic.py`
  (`todo/intent-0531-hac-ledger-knowledge-cycle.json`, `todo/intent-coverage-0531.json`).
  - **Readiness (`pr_readiness.py --record`)**: Head `ab0c8a2c`, Consensus `APPROVED` (`e486a73c`), Stage 5 calibration
    `calibrate=success` (`plans/I-1795800327-hac-ledger-knowledge-cycle/P-1795800376-ANA-G4N_calibration.md`), `16/16`
    CI checks `SUCCESS`, `gates: consensus=ok, calibration=ok, pipeline=ok`. Bean stays `in-progress` for remaining
    slices (`flow <-> entrypoint`, `flow/github -> launcher`, pure `FlowContext`, and hotspot decompositions).
- **Slice 2 (`2026-11-27`, `hac-turns-run-turn-decompose`):** Merged into `main` via PR
  [#442](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/442) (`da6a156107`). Decomposes
  `turns.py:run_turn` into cohesive helpers backed by a typed config/request dataclass while preserving 100%
  backward-compatible kwargs, verified in `tests/test_turns.py` (`todo/intent-0531-hac-turns-run-turn-decompose.json`).
  - **Readiness (`pr_readiness.py --record`)**: Head `b62396f2`, Consensus `APPROVED` (`ea3a7ddb`), Stage 5 calibration
    `calibrate=success` (`plans/I-1795801599-hac-turns-run-turn-decompose/P-1795801622-ANA-G4N_calibration.md`), `16/16`
    CI checks `SUCCESS`, `gates: consensus=ok, calibration=ok, pipeline=ok`. Bean stays `in-progress` for remaining
    slices (`flow <-> entrypoint`, `flow/github -> launcher`, pure `FlowContext`, `planner.py:main`, `ExecutionRun`).
- **Slice 3 ([PR #496](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/496), merged into `main` as
  `d17425568994f0e40ee256d9a014ee7f407d9d30` at `2026-12-03T11:25:56Z`):** Extracted `CommandRunner` and
  `resolve_github_token` into leaf module `apps/sandbox-executor/src/sandbox_executor/github_token.py`, re-exported from
  `launcher/mounts.py`, updated `flow/github/token_scopes.py` to import only from `sandbox_executor.github_token`, and
  added an AST import-boundary test in `tests/flow/github/test_token_scopes.py`.
  - **Readiness (`pr_readiness.py 496 --record`):** Head `bfac6fa89a18935a70b91fa0fb731beb1fde7c20`, Consensus
    `APPROVED` (`f99524ea`), Stage 5 calibration at
    `plans/I-1796268023-hac-flow-github-launcher-acyclic/P-1796268316-ANA-G4N_calibration.md`, `18/18` CI `SUCCESS`,
    `gates: consensus=ok, calibration=ok, pipeline=ok`.
- **Slice 4 ([PR #500](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/500), merged into `main` as
  `2021b96f6a12aec05e67ebe9181e615077f1fc54` at `2026-12-03T11:26:32Z`):** Broke the three 2-module import cycles across
  `flow/review/conflict_gate <-> flow/review/posting`, `flow/stage_conflict_resolution <-> flow/stage_conflicts`, and
  `ledger/query <-> ledger/rows`.
  - **Readiness (`pr_readiness.py 500 --record`):** Head `7171347ba8b411d67efcbb1b7814cede8ec558ce`, Consensus
    `APPROVED` (`03de605a`), Stage 5 calibration at
    `plans/I-1796282675-hac-break-three-pair-cycles/P-1796282702-ANA-G4N_calibration.md`, `18/18` CI `SUCCESS`,
    `gates: consensus=ok, calibration=ok, pipeline=ok`.
- **Status:** Worktrees and branches for Slices 3–4 pruned. Bean stays `in-progress` for remaining cycles
  (`flow <-> entrypoint`, `review_target`, pure `FlowContext`, `ExecutionRun`, `planner.py:main`).
- **Slice 5 ([PR #512](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/512), merged into `main` as
  `3517667927` at `2026-12-03T21:04:18Z`):** Completed all 5 stages (`antigravity-agent` / `gemini-4-neon`,
  `todo/intent-0531-hac-break-calibration-scc.json`) breaking the 3-module
  `calibration <-> calibration.run <-> calibration_self_check` SCC (`calibration_self_check.py` +
  `tests/test_import_cycle.py`).
  - **Readiness (`pr_readiness.py 512 --record`):** Head `3f11a9525806cd1d9cb190cca83ea011710633c0`, Consensus
    `APPROVED` (`3182134f`), `18/18` CI `SUCCESS`, Stage 5 calibration at
    `plans/I-1796302194-hac-break-calibration-scc/P-1796302218-ANA-G4N_calibration.md`,
    `gates: consensus=ok, calibration=ok, pipeline=ok`. Worktree `flow-hac-break-calibration-scc`, local/remote
    branches, and state file pruned.
- **Slice 6 ([PR #519](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/519), merged into `main` as
  `4095bc45aa` at `2026-12-03T21:09:51Z`, `hac-break-config-env-preflight`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`, `todo/intent-0531-hac-break-config-env-preflight-cycle.json`) breaking the
  `{config_env, preflight, launcher}` SCC via zero-dependency `config_env_keys.py` (`test_config_env_inheritance.py` +
  `tests/test_config_env_preflight_acyclic.py`).
  - **Readiness (`pr_readiness.py 519 --record`):** Head `70eeb67f22bd85ab97952d79f5533c96226bd613`, Consensus
    `APPROVED` (`9b8952eb`), `18/18` CI `SUCCESS`, Stage 5 calibration at
    `plans/I-1796309315-hac-break-config-env-preflight/P-1796309337-ANA-G4N_calibration.md` (Predicted EV `43.64`,
    Actual EV `56.47`, ΔEV `+12.83`), `gates: consensus=ok, calibration=ok, pipeline=ok`. Worktree
    `flow-hac-break-config-env-preflight`, local/remote branches, and state file pruned.
- **Slice 7 ([PR #524](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/524), merged into `main` as
  `38416ff5f9` at `2026-12-03T21:10:28Z`, `hac-break-flow-stage-sccs`):** Verified via `pr_readiness.py 524 --record`
  (head `dc017da20f85264556e103225952bf9540b717db`, consensus `APPROVED` 3/3 on `c4c91197`, `18/18` CI `SUCCESS`,
  calibrated `plans/I-1796311478-hac-break-flow-stage-sccs/P-1796311500-ANA-G4N_calibration.md`, Predicted EV `58.09` /
  Actual EV `71.87`, ΔEV `+13.78`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Broke both 4-module `flow` stage
  SCCs (`{flow.calibrate_rerun, flow.review.loop, flow.stages.calibrate, flow.stages.review}` via new leaf
  `flow/stages/branch_checkout.py`, and
  `{flow.pipeline, flow.stages.children, flow.stages.decomposition, flow.stages.execute}` via registered/injectable
  `ChildPipelineRunner`) and directly exported `format_decomposition_summary` from `flow/stages/decomposition.py`
  (`unimported_module_count -> 0`), verified in `tests/flow/test_flow_stage_sccs_acyclic.py`. Worktree
  `flow-hac-break-flow-stage-sccs`, local/remote branches, and state file pruned. Bean stays `in-progress` for remaining
  cycles (`flow <-> entrypoint`, `ExecutionRun`, `planner.py:main`).
- **Slice 8 ([PR #545](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/545), merged into `main` as
  `4a7e18a792` at `2026-12-03T22:54:30Z`, `hac-decompose-planner-main`):** Completed all 5 stages (`antigravity-agent` /
  `gemini-4-neon`), decomposing `entrypoint/planner.py:main` (`CC=51`, `593L`) into `planner.py` (`<= 340L`) plus
  cohesive `planner_helpers.py` (`302L`) and `planner_run.py` (`333L`) so every function meets Ruff complexity limits
  without `# noqa` suppressions. Verified via `pr_readiness.py 545 --record` (`READY`, head `98b2495879`, consensus
  `APPROVED` on `8c44943c`, `18/18` CI `SUCCESS`, calibration at
  `plans/I-1796334720-hac-decompose-planner-main/P-1796334742-ANA-G4N_calibration.md`, Predicted EV `56.31`, Actual EV
  `65.73`, ΔEV `+9.42`). Worktree `flow-hac-decompose-planner-main`, local/remote branches, and state file pruned; bean
  stays `in-progress` for remaining `flow <-> entrypoint` cycle, pure `FlowContext`, and `ExecutionRun`.

- Progress (`2026-12-05T10:05:49Z`): [HAC PR #580](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/580)
  (`551195a5b9`) (`hac-break-remaining-sccs`, READY) merged 2026-12-05: launcher and entrypoint/executor package cycles
  broken (new `entrypoint/executor/seams.py`), `tests/test_import_cycle.py` ratchet 3 -> 1. Remaining: the
  flow/entrypoint/review SCC, pure `FlowContext`, `ExecutionRun` decomposition.

---
# holon-agentic-coder-ref-metadata-0152
title: "Audit long files and decompose oversized functions (flow.py and cli.py first)"
status: completed
type: task
priority: high
tags:
  - code-smell
  - refactor
  - concurrency
  - holon-agentic-coder
  - holon-coherence
created_at: 2026-10-25T07:35:41Z
updated_at: 2026-12-05T10:06:01Z
---

## Problem

Long files are a code smell. Here the length comes mostly from functions that were never decomposed, not from files
holding too many separate concerns. That is especially true of `flow.py` and `cli.py`. Almost every recent flow PR (#90,
#93, #94, #95, #96) changed both, so concurrent flows kept conflicting and each merge forced another review round.
Splitting the files without decomposing their functions would only move the problem.

### Audit (2026-10-25, AST pass over `origin/main`: holon-agentic-coder `b3e2727`, holon-coherence `acbe924`)

**holon-agentic-coder:** 33 source files (20,763 lines), 458 functions. 74 are over 50 lines, 36 over 100 and 9
over 200.

| File                                             | Lines | Functions | Longest function                 | Functions >80 lines | Lines inside them |
| ------------------------------------------------ | ----- | --------- | -------------------------------- | ------------------- | ----------------- |
| `sandbox_executor/flow.py`                       | 4434  | 81        | `run_review_loop` (475)          | 15                  | 2789 (63%)        |
| `sandbox_executor/cli.py`                        | 2757  | 47        | `main` (**1062**)                | 4                   | 1554 (56%)        |
| `sandbox_executor/entrypoint/executor.py`        | 1627  | 23        | `main` (729)                     | 4                   | 1079 (66%)        |
| `sandbox_executor/calibration.py`                | 1520  | 23        | `parse_actual_metrics` (226)     | 5                   | 853               |
| `sandbox_executor/token_reduction/mitm_addon.py` | 1359  | 36        | `extract_sse_token_counts` (193) | 6                   | 704               |
| `sandbox_executor/ledger.py`                     | 793   | 22        | 122                              | 2                   | 203               |

Longest functions:

- `cli.py`: `main` (1062), `run_docker_container` (221), `setup_token_reduction_proxy` (186).
- `entrypoint/executor.py`: `main` (729).
- `flow.py`:
  - `run_review_loop` (475)
  - `build_pr_review_consensus_report` (303)
  - `run_execute_stage` (265)
  - `run_review_stage` (235)
  - `check_pr_mergeability` (192)
  - `post_pr_review_consensus` (178)
  - `run_calibrate_stage` (159)
  - `generate_semantic_pr_metadata` (151)
  - `run_plan_stage` (150)
  - `check_and_resolve_stage_conflicts` (149)
- `entrypoint/planner.py`: `main` (252).
- `calibration.py`: `parse_actual_metrics` (226), `generate_calibration` (164), `run_calibrate` (159).
- `knowledge/`: `index.sync_ledger_incremental` (196), `promotion.evaluate_action_promotion` (178).

Tests mirror this: `test_flow.py` 3952 lines, `test_token_reduction.py` 3725, `test_executor.py` 3351,
`test_cli.py` 1836.

**holon-coherence:** 26 source files (9,452 lines), 225 functions. 38 are over 50 lines, 15 over 100 and 4 over 200.

- `mitm_addon.py` has 2348 lines, including `render_dashboard_html` (379), `request` (209) and `response` (187).
- `cli.main` is 349 lines.
- `commands/start.handle_start` is 203 lines.
- `commands/ab_test.py` has 900 lines.
- `tests/test_cli.py` has 3679 lines.

**Duplication across the repositories:** holon-agentic-coder still ships `token_reduction/mitm_addon.py` and
`payload_cleaner.py` while holon-coherence has its own copies, and both contain the same 193-line
`extract_sse_token_counts`. This looks like an unfinished extraction of token reduction into holon-coherence.

## Scope

1. **Decompose before splitting.** Break every function over 100 lines into named, single-purpose, separately tested
   helpers. Go in this order: `cli.main` (argument parsing, then one handler per command), `executor.main`,
   `run_review_loop`, `build_pr_review_consensus_report`, the `run_*_stage` functions, then the rest of the list.
   Behaviour stays unchanged, and the existing suite, the URL fuzz tests and the `gh` write guard stay green.
2. **Then split the modules along the new seams.**
   - `flow.py`: one module per stage (intent, plan, execute, review, calibrate), plus shared context, ledger and guard
     helpers.
   - `cli.py`: one module per command group (`intent`, `plan`, `execute`, `flow`, `review-loop`, `calibrate`, `doctor`),
     plus the shared parser, runner resolution and credential plumbing.
   - Keep thin re-exports so imports don't break. Split the big test files to match.
3. **Add a lint gate:** a function-length or complexity limit (for example ruff `PLR0915`/`C901`, or a max-statements
   rule), applied to new and changed code with a baseline for the remainder. This stops the smell coming back.
4. **Resolve the token-reduction duplication:** pick one owner (holon-coherence) and remove or import the other copy.
   This needs a decision; record it in the bean before doing the work.
5. **Run each step as its own Holon flow PR** on the affected repository, landing each one while no other flow PR is
   open on the same files. Bean 0151 (touch-set admission) enforces that once it exists.

## Acceptance

- [x] `apps/sandbox-executor/src/sandbox_executor/env_registry.py` is split into a thin `<= 50`-line aggregator plus
      four cohesive `<= 300`-line data modules preserving all 74 `EnvironmentVariable` entries in exact original order
      and updating `test_environment_reference._python_sources` to exclude all `env_registry_*.py` modules.
- [ ] Remaining `> 900`-line source modules (`entrypoint/review_loop.py`, `flow/review/loop.py`) are decomposed below
      `650` lines in follow-up slices.
- [ ] `uv run pytest`, `uv run task lint`, and `scripts/check_module_budgets.py` pass with self-explaining code.

## Notes

- Re-run the audit after each step and add the numbers here, so progress is measured.
- The audit script (an `ast` pass for file length, function count, longest function and lines inside functions over 80
  lines) should be committed with the lint gate in step 3, inside the target repository.
- Related: Bean 0151 (planner touch sets with a hard block on overlapping concurrent flows). Decomposition makes touch
  sets finer-grained, so more flows can run in parallel.
- **2026-10-29 (Bean 0177 research):** proposed re-scope to an umbrella tracking the flow-sized children 0185-0200 and
  0203-0208 (step 3 is 0185/0186, step 4 is 0200). The research recommends reversing step order: a move-only split
  (0187, 0188, 0204), verified by AST comparison, removes the shared files first; decomposition then runs per module in
  parallel. Re-measured on `993b686`: `flow.py` 5,157 lines, `cli.main` 1,097 lines (CC 114), `executor.main` 798 lines
  (CC 178).

## Audit (2026-11-20)

Done: the `flow.py` split (#147, #163), the `cli.py` split into commands (#117), and the ruff C901/PLR0915 gate with a
noqa baseline (#115). Remaining: the long functions (`executor.main`, `planner.main`, `setup_token_reduction_proxy`,
`run_docker_container`, `extract_sse_token_counts`), the committed audit script and re-audit numbers. The
token-reduction duplication is Bean 0200. The "4434/2757 lines" figures are stale: both files are now packages.

## Audit (2026-11-23)

All `holon-coherence` decomposition children (`0186`, `0203`–`0208`) and HAC children `0185`, `0188`, `0190` (#219),
`0193` (#228), `0194` (#236), `0195` (#144), `0196` (#234), `0199` (#227), and `0254` (#147) are completed. Remaining
HAC children: `0265` (`cli/__init__.py` 1,732 lines), `0189` (`launcher/`), `0191` (GitHub adapter), `0192`
(`ReviewLoop`, `flow/review/loop.py` 936 lines), `0197` (`calibration/` package, `calibration.py` 1,637 lines), `0198`
(`RunnerSpec` registry), `0200` (remove `token_reduction` copy), plus `entrypoint/planner.py` (649 lines) and the
committed audit script / re-audit numbers.

## Re-audit (2026-11-23, origin/main)

Measured by an AST pass over `origin/main` (holon-agentic-coder `baf5c65`, holon-coherence `origin/main`). Scope: `src/`
only.

- holon-agentic-coder: 205 files, 1,797 functions. 77 over 50 lines, 23 over 100, 5 over 200. Longest: `run_review_loop`
  (768, `flow/review/loop.py`), `planner.main` (318), `entrypoint/review_loop.main` (240), `run_docker_container` (235),
  `_run_review_stage_body` (226).
- holon-coherence: 52 files, 501 functions. 15 over 50 lines, 1 over 100, 1 over 200 (`render_dashboard_html`, 379).

Child beans still open: 0189, 0191, 0192, 0197, 0198, 0200, 0265, plus `entrypoint/planner.py` `main`. The committed
audit script is flow intent 0152 (`audit-function-length-script`).

> 2026-11-23: stale worktree deleted 2026-11-23; restart from current main. Backup:
> todo/stale-worktree-backups/flow-audit-function-length-script-2026-11-23.bundle

> 2026-12-04: loop.py slice (`hac-split-loop-py`) parked before launch: blocked by the in-flight
> `hac-batch-stage4-pushes` flow (Stage 2 at 2026-12-04T03:19:49Z), whose scope holds `flow/review/loop.py`,
> `tests/flow/review/test_loop.py`, `test_sync_points.py`, `test_conflict_gate.py`, `test_carried_finding_clean_tree.py`
> and `flow/test_calibrate_sync_refs.py`. Launch fresh from `origin/main` with `todo/intent-0152-hac-split-loop-py.json`
> and `--bean 0152` once that PR merges (re-run intent-check first; loop.py will have changed).

## Resolution

- **Slice (`env_registry`, [PR #567](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/567), merged into
  `main` as `693f8178909d68f8c57b3636e03b9350bcba3cfe` at `2026-12-04T02:26:43Z`, `hac-split-env-registry`):** Completed
  all 5 stages (`antigravity-agent` / `gemini-4-neon`), splitting
  `apps/sandbox-executor/src/sandbox_executor/env_registry.py` (`911L -> 32L`) across `env_registry_agent.py` (`213L`),
  `env_registry_runtime.py` (`200L`), `env_registry_budget_proxy.py` (`261L`), and `env_registry_workflow.py` (`266L`),
  and updating `test_environment_reference._python_sources` to exclude all `env_registry_*.py` modules. Verified via
  `pr_readiness.py 567 --record` (`READY`, head `c24d09a1d74aab9cb6db658dc00b22f363f8d276`, consensus `APPROVED` on
  `85873e01`, `18/18` CI `SUCCESS`, Stage 5 calibration `calibrate=success` at
  `plans/I-1796344135-hac-split-env-registry/P-1796344158-ANA-G4N_calibration.md`, Predicted EV `50.78` / Actual EV
  `60.19`, ΔEV `+9.41`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree `flow-hac-split-env-registry`,
  local/remote `I-1796344135-hac-split-env-registry/*` branches, and state file pruned. Remaining:
  `entrypoint/review_loop.py` in open `PR #568`, and `flow/review/loop.py`.

Final slices delivered via [HAC PR #568](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/568)
(`ed8797c7ac`) (`entrypoint/review_loop.py` 904 -> 615 lines) and
[HAC PR #581](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/581) (`1808a58ba8`) (`flow/review/loop.py`
split into cohesive review-loop modules; `loop.py` now 164 lines), both merged 2026-12-05; env_registry.py was PR #567.
No remaining > 900-line source module. all 5 stages completed, `pr_readiness.py --record` = `READY` (consensus,
calibration and CI gates ok).

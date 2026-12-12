---
# holon-agentic-coder-ref-metadata-0533
title: "Add mypy/pyright to CI, unify agent-ID and numstat helpers, and drive runtime env from env_registry"
status: completed
type: task
priority: high
tags:
  - holon-agentic-coder
  - typing
  - clean-code
  - dry
created_at: 2026-11-26T13:35:00Z
updated_at: 2026-12-10T23:20:34Z
---

## Problem

99.5% of functions carry return annotations, yet CI runs no static type checker (`mypy`/`pyright`). Core
normalization/parsing logic (agent IDs, runner metadata, `git diff --numstat`) is duplicated across 4–5 sites, runtime
code does not consume `env_registry.py` (causing real documentation/behavior drift like `HOLON_AGENT_EFFORT`), and
legacy `os.environ` mutations plus dead shims remain.

## Evidence

- No `mypy`/`pyright` check in `.github/workflows/`.
- 4 separate agent-ID normalizers: `agent_defaults.py:328` (`normalise_agent_id`), `local_llm.py:92`
  (`normalize_agent_id`), `agent_runner.py:682`, `entrypoint/role_dispatcher.sh:14-18`.
- Duplicate runner metadata between `agent_defaults.py` and `runners/*.py`.
- 5 separate `git diff --numstat` parsers (including literal tab parsing at `flow/stages/review.py:139`).
- `env_registry.py:4-5,55` and `config_env_keys.py:10` document `HOLON_AGENT_EFFORT` for Claude, whereas only
  `AntigravityAgentRunner` reads it (`agent_runner.py:517`).
- Process-global `os.environ` mutations in `cli/main.py:47` and `agent_runner.py:336,436`.
- Dead legacy artifacts: `_support_legacy_repo_dir` monkey-patch decorator (`flow/context.py:120-132`) and unreachable
  `sys.version_info >= (3, 12)` check (`agent_runner.py:81-84`).

## Proposed Change

1. Wire `mypy` or `pyright` into CI across `sandbox_executor` and fix surfaced type mismatches.
2. Unify agent-ID normalization into one shared helper (consumed by Python and shell/dispatcher wrappers) and
   consolidate `git diff --numstat` parsing into `git.py`.
3. Generate or validate runtime env lookups directly from `env_registry.py` (fixing `HOLON_AGENT_EFFORT` alignment) and
   pass scoped `env` mappings instead of mutating process-global `os.environ`.
4. Delete `_support_legacy_repo_dir` and the dead `sys.version_info >= (3, 12)` guard.

## Acceptance Criteria

- CI executes `mypy` or `pyright` cleanly on every PR.
- Single canonical helper exists for agent-ID normalization and `git diff --numstat` parsing.
- `HOLON_AGENT_EFFORT` docs and runner behavior agree, verified via `test_environment_reference.py`.

## Notes

- Target repository: `holon-agentic-coder` (evaluated at `HEAD f1e18bcd`).
- Coordinate env consolidation with Bean `0223`.
- Source: 2026-11 ecosystem architecture & source-code review (`docs/ecosystem-audit-report-2026-11.md`).
- **Progress (2026-11-27)**: [PR #422](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/422) (`2a83e4cc`,
  `hac-unify-agent-id-numstat`) merged into `main`: delegated `local_llm.normalize_agent_id` to `agent_defaults.py`,
  extracted canonical `git.parse_numstat` across `calibration_diff.py`, `flow/stages/review.py`,
  `flow/review/delta_review_git.py`, and `calibration/actual_evidence.py`, and added
  `apps/sandbox-executor/tests/test_dry_normalization_numstat.py` (Stage 4 approved and Stage 5 calibrated). Keeping
  `status: in-progress` for remaining slices (CI static type checker, `env_registry.py` runtime alignment, and legacy
  cleanup).
- **Audit update (`2026-12-03`, `holon-agentic-coder@f009800b7`)**: Verified at `origin/main` that `pyproject.toml`,
  `apps/sandbox-executor/pyproject.toml`, and `.github/workflows/*.yml` still contain **zero** `mypy` or `pyright`
  configuration or CI invocation (`ecosystem_audit.py` matched only `.mypy_cache` inside `pyproject.toml:28`
  `task clean`). Static type checking remains completely un-gated in CI despite `99.6%` (`3,862/3,877`) return typing.
- **Slice hac-typecheck-ci-job (2026-12-04T03:05:15Z)**: intent-check proposed `.github/workflows/README.md` and
  `apps/sandbox-executor/tests/test_ci_bookkeeping_wiring.py`; both left out of scope because the live
  hac-bookkeeping-missing-run flow owns them, and the new hygiene step uses the exact bookkeeping guard the wiring test
  already requires.
- **Progress ([PR #572](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/572), merged into `main` as
  `8d7073b41`)**: Slice `hac-typecheck-ci-job`: mypy is a pinned dev dependency, configured in the root `pyproject.toml`
  over `sandbox_executor` with a shrink-only `ignore_errors` baseline of 56 modules, run from `task lint` and as a named
  step of the hygiene CI job, pinned by `tests/test_typecheck_gate.py`. Bean stays `in-progress`: remaining are
  `env_registry.py` runtime alignment (`HOLON_AGENT_EFFORT`), process-global `os.environ` mutations
  (`agent_runner.py:342,425`, `flow/stages/plan_support.py`), and the legacy `_support_legacy_repo_dir` /
  `sys.version_info >= (3, 12)` cleanup (both still on `main`), plus shrinking the mypy baseline.
- 2026-12-07T01:25:03Z: Launched cleanup slice flow hac-env-effort-align (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off HAC main f8ac0a92; aligns HOLON_AGENT_EFFORT docs/registry with Antigravity runner (keeping
  flow/context.py and lazy_exports.json out of scope until PR #630 merges).
- 2026-12-07T02:19:37Z: Post-merge PR #632 (ef283ab1, head cc6a1667, APPROVED on 0a72cad4, Stage 5 calibrated
  P-1796606805-ANA-G4N_calibration.md, 18/18 CI green): aligned HOLON_AGENT_EFFORT metadata/docs in config_env_keys.py,
  env_registry_agent.py, docs/environment_variables.md, and tests/test_environment_reference.py with
  AntigravityAgentRunner. All 3 bullets in Acceptance Criteria are now covered across PR #422 (2a83e4cc), PR #572
  (8d7073b41), and PR #632 (ef283ab1); keeping in-progress for remaining Proposed Change / Notes items still on main:
  scoped env instead of process-global os.environ mutations (agent_runner.py:364,441,
  flow/stages/plan_support.py:98-102), legacy _support_legacy_repo_dir (flow/context.py:106-118) and sys.version_info >=
  (3, 12) (agent_runner.py:114) removal, and shrinking the 56-module mypy ignore_errors baseline in pyproject.toml.
- 2026-12-07T03:50:49Z: Launched Slice 4 cleanup flow hac-retire-legacy-shims-env (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off HAC main d3206da2 to remove _support_legacy_repo_dir, unreachable sys.version_info >=
  (3, 12) check, and os.environ['HOLON_AGENT_PROVIDER'] mutation in agent_runner.py.
- 2026-12-07T07:03:41Z: Post-merge PR #638 (merged 8cd3911d, head 69f7a0ae, APPROVED on 1056897c, Stage 5 calibrated
  plans/I-1796615526-hac-retire-legacy-shims-env/P-1796615552-ANA-G4N_calibration.md, 18/18 CI green): reframed to
  agent_runner.py slice, removing unreachable sys.version_info >= (3, 12) + '# noqa: UP036' in _rmtree and eliminating
  process-global os.environ['HOLON_AGENT_PROVIDER'] mutation via scoped env_overrides (_resolved_provider_overrides)
  with hermetic tests in test_agent_runner.py. Remaining on main (7984828a): _support_legacy_repo_dir in flow/context.py
  (and flow_export_map.py / flow/lazy_exports.json), HOLON_AGENT_KEY os.environ mutation in agent_runner.py:361,
  flow/stages/plan_support.py:81-102 os.environ mutations, and shrinking the 56-module mypy ignore_errors baseline in
  pyproject.toml.
- 2026-12-09T22:16:09Z: Intent drafted: todo/intent-0533-hac-mypy-baseline-minus-five.json (slug
  hac-mypy-baseline-minus-five; 3 files: pyproject.toml, tests/test_typecheck_gate.py, flow/conflict_classes_tokens.py).
  Slice: shrink the mypy ignore_errors baseline 55 -> 50 (agent_output, outcome, sub_intents, intent_assumption_rules
  already type-check; conflict_classes_tokens needs one annotation) and lower BASELINE_CAP to 50. mypy with no baseline
  on HAC main 024f1f52: 109 errors in 51 files. Prototype: full uv run task test (NPM_CONFIG_OFFLINE=true) 14813 passed,
  10 skipped, 0 failed; task lint green, mypy no issues; patch todo/prototype-hac-mypy-baseline-minus-five.patch.
  Callers (CF-0178): python_lines has one caller (flow/conflict_classes.py), annotation only. holon intent-check Missing
  none; coverage todo/intent-coverage-0533-hac-mypy-baseline-minus-five.json (None; items 2-3 excluded as delivered by
  PR #422/#632); launch_readiness exit 0 (no overlap, 3 files). Not launched.
- 2026-12-09T22:55:11Z: PR #737 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/737), head
  1f685881ff4df5f8cc65db6f55a11a8cc46c98e2 (approved on 7ea8c17c, head moved by calibration commit; CI green on final
  head), approved: yes (review loop consensus, 3 reviewers 0 critical/important/nit), calibrated: yes
  (apps/holon-agentic-coder/flow-hac-mypy-baseline-minus-five/plans/I-1796854684-hac-mypy-baseline-minus-five/P-1796854739-CLA-CO5.5_calibration.md;
  EV predicted 33.14 actual 27.03), model: claude-agent claude-opus-5-5, MERGEABLE/CLEAN
- 2026-12-10T01:02:01Z: Post-merge 2026-12-10: PR #737 merged (five more modules type-checked; mypy ignore_errors
  baseline 55 to 50). Baseline still silences 50 modules, so the CI-mypy acceptance is only partly met; stays
  in-progress.
- 2026-12-10T03:55:49Z: Intent drafted: todo/intent-0533-hac-mypy-baseline-to-24.json (slug hac-mypy-baseline-to-24; 29
  files: pyproject.toml, tests/test_typecheck_gate.py and 27 src modules). Slice: mypy ignore_errors baseline 50 -> 24
  (26 modules type-checked with typing-only fixes; the 24 kept are held by running flows or need non-typing changes;
  review_target's deferred flow imports). Prototype on HAC main c44abf49: full uv run task test 14814 passed, 10
  skipped, 0 failed; task lint green; patch todo/prototype-hac-mypy-baseline-to-24.patch. Shared types:
  _LoopRuntime.iteration_budget_seconds (loop.py, loop_iteration.py), consensus_withdrawal._Runs (module-local).
  Acceptance section replaced by this slice's items (PR #737 slice kept as Delivered). holon intent-check Missing none;
  coverage todo/intent-coverage-0533-hac-mypy-baseline-to-24.json; launch_readiness --bean 0533 exit 0, no overlap. Not
  launched.
- 2026-12-10T04:08:15Z: Intent re-cut: todo/intent-0533-hac-mypy-baseline-to-26.json (slug hac-mypy-baseline-to-26)
  supersedes hac-mypy-baseline-to-24 (removed, never launched): a hand check of the launch-readiness ledger/ blind spot
  found the running hac-shallow-w1-ledger-planner flow editing ledger/merged.py and ledger/route.py, so both stay in the
  baseline. Slice: mypy baseline 50 -> 26 (24 modules), 27 files. Prototype on HAC main c44abf49: full uv run task test
  14816 passed, 10 skipped, 0 failed; task lint green; patch todo/prototype-hac-mypy-baseline-to-26.patch; coverage
  todo/intent-coverage-0533-hac-mypy-baseline-to-26.json; holon intent-check Missing none; launch_readiness --bean 0533
  exit 0, no overlap; ledger paths checked by hand against open PRs and flow worktree diffs. Not launched.
- 2026-12-10T04:43:03Z: Intent re-cut (coordinator, flows launched after drafting held 6 files):
  todo/intent-0533-hac-mypy-baseline-to-32.json (slug hac-mypy-baseline-to-32) supersedes hac-mypy-baseline-to-26
  (removed, never launched). flow/child_progress, flow/review/loop, loop_state, sync_points, flow/stages/children (held
  by hac-shallow-w1-flow-exports) and flow/github/ci_final_head_rerun (held by hac-shallow-w1-blocked-a) stay in the
  baseline; loop_runtime.py dropped with loop.py. Slice: baseline 50 -> 32 (18 modules), 20 files. Prototype on HAC main
  d6a458669: full uv run task test 14845 passed, 10 skipped, 0 failed; task lint green; patch
  todo/prototype-hac-mypy-baseline-to-32.patch; launch_readiness --bean 0533 exit 0, no overlap; checked by hand against
  running flows' intent scopes and worktree diffs; holon intent-check Missing none. Not launched.
- 2026-12-10T06:04:39Z: PR #761 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/761), head
  e1ff9d8b0d33e8268e19102fdc62e7249de12ac3 (approved on 9053e6fd, head moved by calibration commit; CI 18/18 green on
  final head), approved: yes (review loop consensus, 3 reviewers 0 critical/important/nit), calibrated: yes
  (apps/holon-agentic-coder/flow-hac-mypy-baseline-to-32/plans/I-1796878611-hac-mypy-baseline-to-32/P-1796879223-CLA-CO5.5_calibration.md;
  EV predicted 51.05 actual 53.43), model: claude-agent claude-opus-5-5, MERGEABLE/CLEAN
- 2026-12-10T07:34:58Z: #761 merged (hac-mypy-baseline-to-32).
- 2026-12-10T07:43:06Z: Round-16 drafter: todo/intent-0533-hac-env-reads-via-resolver.json (slug
  hac-env-reads-via-resolver): direct os.getenv/os.environ.get reads of registered names in 12 modules (agent_runner,
  entrypoint/executor/agent_output, commands, pre_push, entrypoint/executor_test_run, resolver_test_failure,
  launcher/coherence, sidecar, sidecar_plan, module_budget_guard, runners/antigravity, codex) go through
  env_resolve.env_value/env_flag; their direct-read count 44 -> 6, package 62 -> 24; no registry row, no test edit; the
  direct-env-read allowlist is left for a later solo ratchet slice (can drop by about 38). predicted EV 42, 12 files, 86
  lines, 5 concerns (source dirs), P(clean) 0.85, 1.1 slot-h; F1 37.8, F2 32.2, F3 14.9, F4 17.3 (Q 0.01 h, lambda 94.7,
  mu 1, band entropy 11.26, M 0.95 h). Full suite on the four disjoint prototypes of this round (three 0746 splits plus
  this) together on HAC main 2b740fcfd: NPM_CONFIG_OFFLINE=true uv run task test 14916 passed, 10 skipped, 0 failed;
  task lint green (wrappers 141/310, mypy 480 files clean); each patch alone imports and passes its own tests with the
  ratchets. launch_readiness --bean exit 0, No overlap, no Refused; ledger/ paths checked by hand against open PRs
  (#764, #765) and live flow worktree diffs. Not launched. Left for later: cli/commands/review.py and
  launcher/proxy_attach.py reads (other slices of this round edit them) and the stale HOLON_AGENT_EFFORT README row
  (README held by the git_flow split).
- 2026-12-10T08:53:44Z: PR #773 https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/773, head
  ebd41059b8710969aa399281b0169f6598deb0a9, review approved, calibrated (predicted EV 44.94, actual 46.03), model
  claude-opus-5-5, CI green, MERGEABLE/CLEAN
- 2026-12-10T09:06:05Z: Drafter (intents for HAC 12/10/1/4/6 gaps): todo/intent-0533-hac-mypy-baseline-to-16.json (slug
  hac-mypy-baseline-to-16): mypy ignore_errors baseline 32 -> 16 (16 free modules, 47 errors, typing-only fixes;
  review_ensemble cleanup gets the hasattr guard its two sibling call sites use), BASELINE_CAP 32 -> 16; 19 files, ~70
  lines, 1 concern. Kept in baseline: 13 held by running flows, flow/pipeline.py (0 lines of budget headroom),
  flow/stages/children.py (needs a setter in held target_sync_hooks.py), review_target.py (its import fix belongs to the
  import-cycle cut: done alone it splits the one 15-module cycle into two). Prototype on HAC main c9cad497a (patch
  scratchpad prototype-hac-mypy-baseline-to-16.patch): NPM_CONFIG_OFFLINE=true uv run task test 14913 passed, 10
  skipped, 0 failed under the suite lock; task lint green (mypy clean 473 files, wrappers 128/310). launch_readiness
  --bean 0533 exit 0, No overlap, no Refused; coverage todo/intent-coverage-0533-hac-mypy-baseline-to-16.json. Sizing:
  EV 50, P(clean) 0.85, 1.2 slot-h, F3 20.3, F4 19.7. Not launched.
- 2026-12-10T09:14:24Z: Follow-up plan (coordinator, ambitious rule): the last 16 baseline entries go to 0 in ONE slice
  (hac-mypy-baseline-to-0) after hac-mypy-baseline-to-16 merges. Measured on top of its patch with the baseline emptied:
  43 errors in 16 files (redaction.py 4, flow/intent_questions.py 1, ledger/route.py 1, local_llm.py 6, agent_runner.py
  4, review_target.py 5, flow/calibrate_sync.py 1, flow/github/ci_final_head.py 1, entrypoint/planner.py 1,
  flow/stages/children.py 2, flow/review/ci_noise_rerun.py 1, entrypoint/executor/pre_push.py 1, flow/review/loop.py 2,
  flow/stages/review.py 4, flow/pipeline.py 8, e2e_harness.py 1). Blockers to clear first: held by running flows/open
  PRs - agent_runner, e2e_harness, redaction, local_llm (0746 redaction-e2e split / exports),
  entrypoint/executor/pre_push, entrypoint/planner, flow/calibrate_sync, flow/github/ci_final_head,
  flow/intent_questions, flow/review/ci_noise_rerun, flow/review/loop, flow/stages/review, ledger/route;
  flow/pipeline.py has 0 budget headroom (8 errors need typed gate helpers, so the slice must also move a helper out of
  pipeline.py); flow/stages/children.py needs a public setter in flow/target_sync_hooks.py (held by 0904);
  review_target.py's fix is the import-cycle cut (0531), so it lands with or after that. Draft it as soon as these files
  free up; expected 18-20 files, ~90 lines, P(clean) 0.8, then BASELINE_CAP 0 and the [[tool.mypy.overrides]] block
  deleted.
- 2026-12-10T09:46:59Z: Post-merge 2026-12-10: PR #773 (merge 8e00d8ae, head ebd41059) routes the registered env reads
  of 12 modules through env_resolve. Still open: the mypy ignore_errors baseline (32 modules, next slices
  hac-mypy-baseline-to-16 and -to-0), scoped env instead of the process-global os.environ writes (agent_runner
  HOLON_AGENT_KEY, flow/stages/plan_support), and the direct env reads the slice left in place (6 in its 12 modules, 24
  package-wide). Bean stays in-progress.
- 2026-12-10T10:24:44Z: Sweep drafted (maintainer sweep rule 2026-12-10): todo/intent-0533-hac-mypy-baseline-to-0.json
  (slug hac-mypy-baseline-to-0) - deletes the mypy ignore_errors block (16 -> 0 modules) and the baseline-cap tests (one
  test: no override sets ignore_errors); 43 errors fixed by one typing rule (declare the real type or narrow where mypy
  cannot see the guard), no behaviour change; review_target imports its helpers from flow.git_refs and flow/run_lock
  imports process_reaper as a submodule, which also shrinks the one package import cycle 15 -> 7 modules (import-cycle
  ratchet passes unedited). 22 files (17 src, 4 tests, pyproject), +51/-96, 1 concern. Prototype on HAC main 8e00d8aed +
  hac-mypy-baseline-to-16 head 93642b674 merged locally (todo/prototype-hac-mypy-baseline-to-0.patch, against that
  merge): NPM_CONFIG_OFFLINE=true uv run task test 14908 passed, 10 skipped, 0 failed under the suite lock; task lint
  exit 0 (mypy clean 476 files, wrappers 119/310, budgets: pipeline 431/431, review 349/350). Coverage
  todo/intent-coverage-0533-hac-mypy-baseline-to-0.json passes; launch_readiness refuses only on overlap. Drain before
  launch (edited files): PR #779 hac-mypy-baseline-to-16 (pyproject.toml, test_typecheck_gate.py); PR #774
  hac-split-redaction-e2e-harness (e2e_harness, redaction, local_llm); PR #767 hac-engine-ledger-rows-committed
  (flow/calibrate_sync); PR #775 hac-shallow-exports-b (flow/github/ci_final_head, flow/intent_questions,
  flow/review/loop); PR #777 hac-review-cap-convergence (flow/review/loop_runtime, flow/stages/review); PR #778
  hac-ci-off-slice-flake-rerun (flow/review/ci_noise_rerun). Read-only deps: PR #769 hac-adjudicated-nit-turn
  (flow/review/loop_iteration), PR #767 (flow/target_sync_hooks). After the drain re-run mypy with the block removed
  (the e2e/redaction split moves errors). Sizing: EV 60, P(clean) 0.8, 1.4 slot-h, F3 22.7, F4 20.3. Not launched.
- 2026-12-10T11:23:23Z: PR #779 https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/779, head
  39317c5e688ef4bd2b50442b7cd017abfe6a21db, approved (3 reviewers, 0 critical/important/nit), calibrated
  (plans/I-1796893719-hac-mypy-baseline-to-16/P-1796893779-CLA-CO5.5_calibration.md, predicted EV 49.69 actual 52.58),
  model claude-agent claude-opus-5-5, final head CI 18/18 green, MERGEABLE/CLEAN
- 2026-12-10T13:16:13Z: Post-merge 2026-12-10: PR #779 (hac-mypy-baseline-to-16, merge 3a834409) on origin/main: mypy
  ignore_errors baseline 16 modules (was 32). Not closed: the planned hac-mypy-baseline-to-0 sweep and the scoped-env
  and direct-env-read items remain. Stays in-progress.
- 2026-12-10T13:38:06Z: Re-cut hac-mypy-baseline-to-0 on HAC main 0ff61c9c3 (after PRs 767/774/775/777/778/779):
  baseline 16 modules, 42 errors in 15 files (e2e_harness already clean) -> 0, ignore_errors block removed; 22 files
  (+55/-97; e2e_harness dropped, flow/target_sync_hooks.py added to hold the notice hand-down instead of a setattr in
  children; run_lock submodule import kept, needed to keep test_import_cycle at one cycle). No held files touched
  (loop_iteration.py and tests/conftest.py read-only). Lint green, full suite 14972 passed/10 skipped; launch_readiness
  exit 0, no overlap, no Refused (caller waivers A7-A11).
- 2026-12-10T15:03:54Z: PR #787, head 8101cbb652f19077fc82ab27fcbe5deefcda531d, approved (3/3 reviewers, consensus),
  calibrated (plans/I-1796910020-hac-mypy-baseline-to-0/P-1796910069-CLA-CO5.5_calibration.md), model claude-opus-5-5,
  CLEAN/MERGEABLE, all checks green
- 2026-12-10T23:14:49Z: Post-merge (2026-12-10): PR #787 (719dcc23 on main) ran mypy over the whole sandbox_executor
  package with a zero baseline, satisfying the CI type-check item. Still open: HOLON_AGENT_EFFORT docs and runner
  behaviour agreement via test_environment_reference.py (remaining item).

## Delivered (slice: five more modules type-checked, PR #737)

- CI executes `mypy` cleanly on every PR with five fewer modules silenced: entrypoint.executor.agent_output,
  entrypoint.executor.outcome, entrypoint.executor.sub_intents, flow.conflict_classes_tokens and intent_assumption_rules
  are type-checked, and uv run mypy reports no issues.
- The mypy ignore_errors baseline in pyproject.toml lists 50 modules, still sorted and unique, and
  tests/test_typecheck_gate.py caps it at 50.
- flow/conflict_classes_tokens.py gains only a type annotation; python_lines behaves exactly as before.

## Acceptance (slice: mypy baseline 50 to 32, hac-mypy-baseline-to-32)

- mypy type-checks 18 more sandbox_executor modules: the [[tool.mypy.overrides]] ignore_errors baseline in
  pyproject.toml drops from 50 to 32 modules (sorted, unique), tests/test_typecheck_gate.py lowers BASELINE_CAP from 50
  to 32, and uv run mypy reports no issues.
- Every fix is typing-only with no behaviour change (annotations, typing.cast, Sequence or Mapping parameter types,
  Optional narrowing, an explicit local), and every existing test passes unchanged.

## Resolution

PR #422 (`2a83e4cc`), PR #572 (`8d7073b41`), PR #632 (`ef283ab1`), PR #737, PR #761, PR #779 and PR #787 (`21975758f`,
merged 2026-12-10T23:04:59Z) delivered every acceptance item. Evidence on HAC `origin/main` `ef7281bb0`:

- CI mypy: `.github/workflows/test-hygiene.yml` (on `pull_request`, `merge_group` and push) runs step "Type check with
  mypy" (`uv run mypy`); `pyproject.toml` `[tool.mypy]` has no `ignore_errors` override (baseline 0), pinned by
  `tests/test_typecheck_gate.py::test_no_mypy_override_silences_errors`; Test - Hygiene green on main `719dcc23`,
  `48138c58` and `ef7281bb`.
- One helper each: `agent_id.normalise_agent_id` (`local_llm.normalize_agent_id` delegates to it) and
  `git_paths.parse_numstat` (used by `calibration_diff.py`, `delta_review_git.py`, `flow/stages/review.py`, `git.py`).
- `HOLON_AGENT_EFFORT`: registry, `config_env_keys.py` and `docs/environment_variables.md` name the antigravity runner
  only, matching `agent_runner.py:526`; pinned by
  `tests/test_environment_reference.py::test_agent_effort_metadata_targets_antigravity_runner`.
- Slice 50 -> 32 (PR #761) delivered, then superseded by PR #787 (baseline 0, cap test replaced by the no-override
  test).

Not in the Acceptance section and still on main: process-global `os.environ` writes (`agent_runner.py:362`,
`flow/stages/plan_support.py`) and `_support_legacy_repo_dir`; moved to bean `0937`.

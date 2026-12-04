---
# holon-agentic-coder-ref-metadata-0546
title: "holon intent-check misses the files plans actually escape into and over-proposes test files"
status: completed
type: bug
priority: high
tags:
  - flow
  - intent
  - touch-set
  - holon-agentic-coder
created_at: 2026-11-26T21:08:00Z
updated_at: 2026-12-04T03:10:51Z
---

## Problem

First trials of `holon intent-check` (PR #348, bean 0508) on 2026-11-26:

- On the intent of flow `single-runner-per-checkpoint` it made 30 proposals (mostly every test file that imports
  `turns.py`, plus co-change neighbours) but **did not** propose
  `apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.py` or `launcher/run_tracking.py` — the two files that
  flow's executor actually changed outside its touch set, which forced a re-plan and then parked it on `lazy_exports.py`
  for hours.
- On the first `conftest.py` split intent it proposed no companions at all.

So it is noisy where it does not matter and silent where it does. Today's escapes were dominated by registries and hub
files: `flow/lazy_exports.py` (any new module under `flow/`), `docs/architecture.md` / `docs/git_flow.md`, and
`conftest.py`.

## Proposed fix

- Add a rule: a new or moved module under a package with a hand-maintained export map (`flow/lazy_exports.py`) proposes
  that map (until Bean 0543 generates it).
- Rank proposals by evidence and cap the list; demote "every test that imports a listed module" to a single summary
  line.
- Replay the check over today's flows that escaped scope (beans 0492, 0502, 0508 evidence) and report precision/recall.
- Related: Bean 0508 (completed), 0502, 0543.

## Note (2026-11-27)

Scope drift on PR #357 (bean 0153, flow `self-explaining-code-gate`, merged `5a2868af`): the executor added three helper
modules outside the intent's scope, `scripts/self_explaining_comments.py`, `scripts/self_explaining_diff.py` and
`scripts/self_explaining_hash.py`. The intent named only the gate script, the pre-commit and hygiene wiring, the tests
and the prompt templates. Add this escape to the replay set (see the Proposed fix above).

## Audit evidence (2026-11-27T10:55Z fifth-merge audit)

- **`CF-0055` (`HAC #413`, bean `0611`, `promote-ledger-debounce-alert`, `08:44:21Z`):** `holon intent-check` did not
  propose `.github/workflows/README.md` when `.github/workflows/promote-ledger.yml` was in `intent.scope`. All `3/3`
  reviewers requested updating `.github/workflows/README.md` to match the new trigger/behavior, and the Stage 4 resolver
  halted on `touch_set_violation` (`ac8f76db3dda`). Add `.github/workflows/*.yml -> .github/workflows/README.md`
  companion rule to `intent-check`.

## Audit evidence (2026-11-27T11:52Z fifth-merge audit)

- **`CF-0058` (`HAC #420`, bean `0601`, `self-doc-ast-behavior-gate`, `11:41:15Z`):** Adding
  `.github/workflows/test-self-doc-behavior.yml` triggered on `pull_request` required registering the workflow in
  `apps/sandbox-executor/tests/test_ci_bookkeeping_wiring.py`. `intent_scope_check.py` missed this companion because it
  only scans Python imports and `git log` co-changes, causing a `15.0 min` Stage 4 `touch_set_violation` halt
  (`1906a1b8`). Add a rule proposing `apps/sandbox-executor/tests/test_ci_bookkeeping_wiring.py` whenever a new
  `.github/workflows/*.yml` file is in scope.
- **`CF-0059` (`HAC #421`, bean `0617`, `stage5-fail-closed-calibrate`, `11:45:56Z`):** Stage 3 re-plans and Stage 4
  resolver both escaped into `flow/lazy_exports.py` (which `0546` already flags as missing from `intent-check` for
  `flow/` modules) and `flow/stages/calibrate.py`.
- **`CF-0060` (`HAC #423`, bean `0607`, `exhausted-ladder-blocked-on`, `12:00:07Z`):** Adding/moving public helpers in
  `apps/sandbox-executor/src/sandbox_executor/flow/review/*` caused Stage 4 resolver (`755a54cdec86`) to export
  `parked_record_from_ci_status` in `apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports_review.py`, halting
  with `touch_set_violation` after `15.0 min` Stage 4 + `13.9 min` Stages 1–3. Add a rule proposing
  `flow/lazy_exports_review.py` whenever `flow/review/*.py` is in scope (mirroring `flow/lazy_exports.py`).

## Audit evidence (2026-11-27T15:46Z fifth-merge audit)

- **`CF-0064` (`0424`, `review-posting-transient-retry`, `12:29:32Z`):** Stage 3 halted after 2 re-plans because
  `intent-0424` omitted `apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports_review.py` (`REVIEW_LAZY_EXPORTS`)
  and `apps/sandbox-executor/tests/test_review_loop.py` (permanent failure fixture using `"HTTP 502"`). Inspecting
  `intent_scope_check.py:88-96` (`_source_proposals`) at `1f3331637` confirms it only proposes `__init__.py`
  (`reexporting_init`), never `flow/lazy_exports.py` or `flow/lazy_exports_review.py`.
- **`CF-0065` (`HAC #427`, `0607`, `exhausted-ladder-blocked-on`, `15:39:27Z`):** After expanding `intent-0607` for
  `lazy_exports_review.py` (`CF-0060`), `PR #427` halted in Stage 4 iteration 1 with `touch_set_violation` on
  `apps/sandbox-executor/tests/flow/test_local_test_finding.py` (`9.0 min` execute + `3.4 min` review).
  `test_local_test_finding.py` directly imports `local_test_finding` (so `intent_scope_graph.py` can detect it), yet
  `run_holon_flow.py` pre-flight did not fail closed when `holon intent-check` exited `1` on unresolved companion tests.

## Audit evidence (2026-11-28T00:01Z fifth-merge audit, `CF-0067..CF-0082`)

- `intent-scope` repeated **12 more times**
  (`CF-0067, CF-0069, CF-0070, CF-0071, CF-0074, CF-0075, CF-0076, CF-0077, CF-0079, CF-0080, CF-0081, CF-0082` -> **28
  total** in ledger), halting **8 Stage 4 PRs** (`#429, #435, #436, #441, #445, #450, #457`, Coherence `#89`) and **3
  Stage 3 runs** (`0619, 0599, 0590`):
  - **New blind spot (`CF-0080`, `HAC #450`):** `intent-check` did not warn when scoped `tests/test_preflight.py` was
    `975` lines (near the `1,000`-line test file cap), so adding tests pushed it to `1,015L` and forced Stage 4 to
    create `tests/test_preflight_cooldown.py` outside scope (`~45 min` wasted). Add a `>= 900L` test-cap proximity
    warning / `(new)` test-file proposal in `intent-check`.
  - **Missed rules & ignored companions:** `flow/lazy_exports_review.py` (`CF-0067`), `apps/sandbox-executor/README.md`
    via `test_config_env.py` (`CF-0069`), `tests/test_*_integration.py` raw intent fixtures (`CF-0075`),
    `launcher/*_mounts.py` (`CF-0077`), `flow/stages/review.py` + `tests/flow/stages/test_review_keeps_branch.py`
    (`CF-0079`); and `run_holon_flow.py` still allowed launching even when `holon intent-check` explicitly proposed
    `test_review_local_tests.py` (`CF-0070`), `tests/proxy/test_steps.py` (`CF-0074`), and
    `scripts/ci_main_push_gate.py` (`CF-0076`).
  - Note: `PR #437` (`stage4-resolver-touch-set`) and `PR #430` (`stage2-plan-in-intent-scope`) merged at
    `23:38Z–23:41Z` (after those halts).

## Audit evidence (`2026-12-03`, `CF-0095` & `CF-0096`)

- **`CF-0095` (`PR #481`, bean `0647`, `hac-antigravity-model-discovery`, `2026-12-03T03:45:23Z`):** `intent-check` did
  not warn on module-level / import-time callers (`agent_defaults.py:44` `RUNNER_CAPABILITIES` calling
  `RunnerSpec.discovered_models()` and `cli/commands/models.py`), causing PR `#481` to exhaust all 25 Stage 4 review
  iterations (`223.7 min` wasted) on out-of-scope carried findings.
- **`CF-0096` (`PR #476`, bean `0656`, `hac-stage2-plan-prettier`, `2026-12-03T03:49:44Z`):** Omitted
  `calibration_format.py` and `tests/flow/conftest.py` when reusing private `_prettier_failure`, exhausting 25 Stage 4
  review iterations before closing and re-cutting.
- Add AST detection in `intent-check` for module-level/import-time callers of modified `RunnerSpec`/interface methods
  and private (`_`-prefixed) helpers defined in external modules.

## Audit evidence (`2026-12-03`, `CF-0101`)

- **`CF-0101` (`0677` Slice 2 & `0680`, `2026-12-03T12:45:15Z`):** Both flows aborted in Stage 2
  (`plan_touch_set_out_of_scope`, `~10 min` wasted) because `resolver.py` (`350/350L`), `review_report.py` (`803/803L`),
  and `turns.py` (`873/892L`) had `< 40` lines of remaining budget headroom against
  `holon-config/hygiene/module_budgets.json`, forcing Stage 2 to extract cohesive sibling helper modules outside
  `intent.scope`.
- Add a `module_budgets.json` `< 40L` headroom warning / `(new)` sibling helper proposal to `holon intent-check` (and
  `run_holon_flow.py` pre-flight under `0685`).

## Acceptance Criteria

- [x] `holon intent-check` proposes `flow/lazy_exports.py` / `flow/lazy_exports_review.py` for scoped `flow/` /
      `flow/review/` modules and `.github/workflows/README.md` + `tests/test_ci_bookkeeping_wiring.py` for scoped
      `.github/workflows/*.yml` files (when present in the worktree).
- [x] `holon intent-check` warns when any scoped Python source file has `< 40` lines of remaining headroom under
      `holon-config/hygiene/module_budgets.json` or any scoped test file is `>= 900` lines (near the 1000-line test
      cap).
- [x] Proposal ranking/capping and AST import-time caller detection are completed in a follow-up slice.
- [x] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Resolution

- **Slice 1 ([PR #521](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/521), merged into `main` as
  `bc730146b5` at `2026-12-03T21:09:51Z`, `hac-intent-check-lazy-budget`):** Completed all 5 stages (`antigravity-agent`
  / `gemini-4-neon`, resolved `origin/main` conflict and resumed Stage 4–5 cleanly). Added `flow/lazy_exports*.py` +
  `.github/workflows/` companion rules and `<40L` / `>=900L` headroom warnings in `intent_scope_check.py`,
  `intent_scope_graph.py`, `tests/test_intent_scope_check.py`, and `tests/cli/test_intent_check_cli.py`. Verified via
  `pr_readiness.py 521 --record` (head `46ce36a660fa64a25520026a65c28e4762ce56cf`, consensus `APPROVED` on `77e4e46b`,
  `18/18` CI `SUCCESS`, calibration at
  `plans/I-1796309933-hac-intent-check-lazy-budget/P-1796309956-ANA-G4N_calibration.md`, Predicted EV `51.51`, Actual EV
  `67.12`, ΔEV `+15.61`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-intent-check-lazy-budget`, local/remote branches, and state file pruned; ranking/capping and AST import-time
  caller detection stay queued for Slice 2.
- **Slice 2 ([PR #566](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/566), merged into `main` as
  `b058d067fa` at `2026-12-04T03:09:33Z`, `hac-intent-check-rank-ast`):** Completed all 5 stages (`antigravity-agent` /
  `gemini-4-neon`) with `todo/intent-0546-hac-intent-check-rank-ast.json` and `todo/intent-coverage-0546.json`, adding
  AST detection for import-time / module-level callers and external private (`_`-prefixed) symbol importers in
  `intent_scope_graph.py` (`337L`), plus evidence-tier proposal ranking and fan-out capping/demotion of
  `"test imports listed module"` proposals in `intent_scope_check.py` (`280L`) with pure-pytest tests in
  `tests/test_intent_scope_check.py` (`543L`). Verified via `pr_readiness.py 566 --record` (`READY`, head
  `05dfd47ebdaa63ab6e37508dffa5eeb2c100d882`, `MERGEABLE / CLEAN`, consensus `APPROVED` 3/3 on `17505b16`, `18/18` CI
  `SUCCESS` after rerunning cancelled `ledger-invariants` run `47240950072`, calibration at
  `plans/I-1796343345-hac-intent-check-rank-ast/P-1796343494-ANA-G4N_calibration.md`, Predicted EV `51.65` / Actual EV
  `67.64`, ΔEV `+15.99`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Merged by the maintainer; Holon flow
  traversal (Intent → Plan → Execute → Review Loop → Calibration) complete. `main` fast-forwarded, `install_holon.py`
  rebuilt images and CLIs, worktree `flow-hac-intent-check-rank-ast` and its local/remote
  `I-1796343345-hac-intent-check-rank-ast/` branches pruned. Bean complete (both slices merged).

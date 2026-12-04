---
# holon-agentic-coder-ref-metadata-0176
title: "Remove every unittest reference from holon-agentic-coder; the suite is pytest only"
status: completed
type: task
priority: high
tags:
  - tests
  - pytest
  - holon-agentic-coder
created_at: 2026-10-28T09:38:48Z
updated_at: 2026-12-04T05:21:41Z
---

## Problem

The maintainer's rule (2026-10-28): "we rely solely on `pytest` not `unittest`" and "there should be no mention of
`unittest`". `holon-agentic-coder` main (`fbd3b35`) still mentions `unittest` in 29 tracked files:

- 59 `unittest.TestCase` classes (largest: `test_calibration.py` 30 mentions, `test_agent_runner.py` 27,
  `test_local_llm.py` 13, `test_ledger_query.py` 11).
- About 60 `unittest.mock` imports (`MagicMock`, `patch`, `from unittest import mock`).
- `unittest.main`, `unittest.skipIf`, and `python -m unittest` / `python3 -m unittest` in docs and plans
  (`apps/sandbox-executor/docs/hermetic_testing.md` and `tests/hermetic_fixtures.py` among them).

## Goal

Run through the Holon flow (intent, plan, execute, review, calibrate) after PR #99 (Bean 0168) merges, because it
touches the same test files (sequential overlapping flows). PR #99 merged as `0e54457` (2026-10-28T09:59:25Z), so the
flow can start.

1. Convert every `unittest.TestCase` class to plain pytest classes or functions: `setUp`/`tearDown` to fixtures,
   `self.assert*` to bare `assert` / `pytest.raises` / `pytest.approx`, `subTest` to `pytest.mark.parametrize` or
   pytest's `subtests`, `skipIf` to `pytest.mark.skipif`, drop `unittest.main` blocks.
2. Replace `unittest.mock` usage with pytest-native mocking. Decide in the plan between `monkeypatch` plus small fakes
   and the `pytest-mock` `mocker` fixture (one pinned dev dependency); either way no source file imports or names
   `unittest`.
3. Reword docs, comments and fixture docstrings so they state the pytest-only rule without naming `unittest`.
4. Add a hygiene or lint check that fails on any `unittest` token in tracked files (excluding the append-only ledgers
   and historical `plans/` / `executions/` records, which cannot be rewritten), so it cannot return.
5. No test weakened, skipped or deleted; test count and subtest count unchanged or higher; full suite via
   `uv run task test` and CI green.

## Acceptance Criteria

- Batch 1 migrates `test_executor_error_context.py`, `test_cli_unlimited_budgets.py`, `test_resolver_test_failure.py`,
  `test_planner_quota.py`, `test_calibration_ev_fail_closed.py`, `test_review_resolver_turn_budgets.py`,
  `test_workspace_survival_stress.py`, `test_stress_selection.py`, `test_review_loop_budget_guard.py`, and
  `test_gh_write_guard.py` completely off `unittest` / `unittest.mock` to idiomatic `pytest` while passing under
  `uv run pytest`.
- Remaining `unittest` test files, docs, and hygiene guard are migrated in subsequent disjoint batches until zero
  `unittest` references remain outside append-only ledgers and historical records.

## Notes

- Historical flow records (`holon-knowledge/ledger/*.jsonl`, `plans/P-*.md`, `executions/E-*.md`) are audited and
  append-only; they keep their existing text. The check in step 4 must exclude them.
- PR #99 itself only rewords the one `hermetic_testing.md` sentence it already touches.

## Audit (2026-11-21)

Blocker Bean 0168 completed (PR #99 merged), so this is unblocked. Re-measured on `origin/main`: 119 tracked files
mention `unittest` (almost all under `apps/sandbox-executor/tests/`, plus `docs/hermetic_testing.md`,
`tests/hermetic_fixtures.py`). It touches nearly every test file, so run it alone with no other flow in flight.

## Audit (2026-11-23)

Re-measured on `main` (`b22258d`): **144** tracked files mention `unittest` (up from 119 on 2026-11-21). Must run alone
after PR #230 merges.

> 2026-11-23: stale worktree deleted 2026-11-23; restart from current main. Backup:
> todo/stale-worktree-backups/flow-remove-unittest-pytest-only-2026-11-23.bundle

## Audit (2026-12-03, fifth-merge audit)

- `ecosystem_audit.py` at `holon-agentic-coder@bb33b869c` flagged a baseline latch regression: `tests.unittest_imports`
  increased **`184 -> 187` (`+3`)** after `HAC #477` split `test_local_llm.py` (`1,289L`) into `test_local_llm.py`,
  `test_local_llm_config.py`, `test_local_llm_health.py`, and `test_local_llm_rewrites.py`, each preserving
  `import unittest` and `unittest.TestCase`.

## Audit (2026-12-03 later, fifth-merge audit `#483`–`#489`)

- `ecosystem_audit.py` at `holon-agentic-coder@0c4f9a68d` flagged a further regression: `tests.unittest_imports` rose
  **`187 -> 190` (`+3`, `+6` vs baseline `184`)** because `HAC #486` split `test_review_loop.py` (`2,577L`) into
  `test_review_loop_empty_diff.py`, `test_review_loop_ensemble.py`, and `test_review_loop_resolver.py`, copying
  `from unittest.mock import ...` into each new file.

## Audit (2026-12-03, fifth-merge audit `#490`–`#494`, `#497`)

- `ecosystem_audit.py` at `holon-agentic-coder@f009800b7` flagged another regression: `tests.unittest_imports` rose
  **`190 -> 191` (`+1`, `+7` vs baseline `184`)** because `HAC #492` added
  `apps/sandbox-executor/tests/test_git_error.py` importing `unittest`.
- **Batch 1 ([PR #501](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/501), merged into `main` as
  `3fdece020de128c8a8620395ccb4bc1b5bc758a5` at `2026-12-03T11:27:14Z`):** Migrated 10 sandbox-executor unit test
  modules (`test_executor_error_context.py`, `test_cli_unlimited_budgets.py`, `test_resolver_test_failure.py`,
  `test_planner_quota.py`, `test_calibration_ev_fail_closed.py`, `test_review_resolver_turn_budgets.py`,
  `test_workspace_survival_stress.py`, `test_stress_selection.py`, `test_review_loop_budget_guard.py`,
  `test_gh_write_guard.py`) completely off `unittest` / `unittest.mock` to idiomatic `pytest`.
  - **Readiness (`pr_readiness.py 501 --record`):** Head `29f194232388feb82e21316dd2bebdaa19292113`, Consensus
    `APPROVED` (`5d7282dd`), Stage 5 calibration at
    `plans/I-1796282773-hac-pytest-migrate-unittest/P-1796282806-ANA-G4N-2_calibration.md`, `18/18` CI `SUCCESS`,
    `gates: consensus=ok, calibration=ok, pipeline=ok`.
  - **Status:** Worktree and branches pruned. Bean stays `in-progress` for remaining `unittest` batches.
- **Batch 2 ([PR #511](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/511), merged into `main` as
  `ca57b27f076f679a61b9a0fc90c81e9df3377e80` at `2026-12-03T13:20:00Z`):** Completed all 5 stages (`antigravity-agent` /
  `gemini-4-neon`, `todo/intent-0176-hac-pytest-migrate-unittest-b2.json`) migrating 10 leaf test modules
  (`test_pipeline_approved.py`, `test_sleep_patch.py`, `test_integration.py`, `test_proxy_env.py`,
  `test_pipeline_unlimited.py`, `test_git_revisions.py`, `test_stage_support.py`, `test_pipeline_touch_set.py`,
  `test_git_error.py`, `test_doctor_token_scopes.py`) off `unittest` / `unittest.mock` to pure `pytest`.
  - **Readiness (`pr_readiness.py 511 --record`)**: Head `72889ba66706960ee9b8ce86df26ea3a8347365c`, Consensus
    `APPROVED` (`cf9405e5`, 3/3 reviewers), `18/18` CI `SUCCESS`, Stage 5 calibration at
    `plans/I-1796301388-hac-pytest-migrate-unittest-b2/P-1796301414-ANA-G4N_calibration.md`,
    `gates: consensus=ok, calibration=ok, pipeline=ok`.
  - **Status**: Worktree and branches pruned. Bean stays `in-progress` for Batch 3+ (`135` unittest test files left).
- **Batch 3 ([PR #517](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/517), merged into `main` as
  `128675ef65` at `2026-12-03T21:05:14Z`):** Completed all 5 stages (`antigravity-agent` / `gemini-4-neon`,
  `todo/intent-0176-hac-pytest-migrate-unittest-b3.json`) migrating 10 leaf test modules (`test_plan_api_error.py`,
  `test_pipeline_registry.py`, `test_antigravity_mounts.py`, `test_rejected_patch_durability.py`,
  `test_knowledge_sync_steps.py`, `test_executor_test_run.py`, `test_turn_live_children.py`,
  `test_plan_quota_step_down.py`, `test_replan_checkpoints.py`, `test_intent_creator_integration.py`) off `unittest` /
  `unittest.mock` to pure `pytest`.
  - **Readiness (`pr_readiness.py 517 --record`):** Head `27166cda2`, Consensus `APPROVED` (`2d0d66af`), `18/18` CI
    `SUCCESS`, Stage 5 calibration at
    `plans/I-1796304551-hac-pytest-migrate-unittest-b3/P-1796304576-ANA-G4N_calibration.md`,
    `gates: consensus=ok, calibration=ok, pipeline=ok`. Worktree `flow-hac-pytest-migrate-unittest-b3`, local/remote
    branches, and state file pruned.
- **Batch 4 ([PR #520](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/520), merged into `main` as
  `a32573205d` at `2026-12-03T22:49:19Z`, `hac-pytest-migrate-unittest-b4`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`, `todo/intent-0176-hac-pytest-migrate-unittest-b4.json`) migrating 10
  standalone leaf test modules off `unittest` / `unittest.mock` to pure `pytest`. Verified via
  `pr_readiness.py 520 --record` (`READY`, head `d2d64fcb02311a4b0dc82079c44b196f6769d384`, consensus `APPROVED` 3/3 on
  `2c068ec7`, `18/18` CI `SUCCESS`, calibration at
  `plans/I-1796309312-hac-pytest-migrate-unittest-b4/P-1796309334-ANA-G4N_calibration.md`, Predicted EV `42.04`, Actual
  EV `53.35`, ΔEV `+11.31`). Worktree `flow-hac-pytest-migrate-unittest-b4`, local/remote branches, and state file
  pruned.
- **Batch 5 ([PR #525](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/525), merged into `main` as
  `590e288d02` at `2026-12-03T21:10:47Z`, `hac-pytest-migrate-unittest-b5`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`, `todo/intent-0176-hac-pytest-migrate-unittest-b5.json`) migrating 10
  standalone leaf test modules off `unittest` / `unittest.mock` to pure `pytest`. Verified via
  `pr_readiness.py 525 --record` (head `8a32619dbe5bfb83b39fd0003380906a1f4e092f`, consensus `APPROVED` on `b3ec2d5f`,
  `18/18` CI `SUCCESS`, calibration at
  `plans/I-1796313219-hac-pytest-migrate-unittest-b5/P-1796313242-ANA-G4N_calibration.md`, Predicted EV `47.37`, Actual
  EV `56.95`, ΔEV `+9.58`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-pytest-migrate-unittest-b5`, local/remote branches, and state file pruned.
- **Batch 6 ([PR #528](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/528), merged into `main` as
  `c2675b0238` at `2026-12-03T21:11:43Z`, `hac-pytest-migrate-unittest-b6`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`), migrating 10 standalone leaf test modules (`test_executor_empty_diff.py`,
  `test_review_loop_execution_notes.py`, `test_review_loop_approved.py`, `test_ci_final_head_registration.py`,
  `test_container_images.py`, `test_flow_worktree_run_lock.py`, `test_review_stacked_pr.py`,
  `test_execute_resume_unrecorded_branch.py`, `test_preflight_outage.py`, `test_intent_refresh_on_resume.py`) off
  `unittest` / `unittest.mock` to pure `pytest`. Verified via `pr_readiness.py 528 --record` (head
  `d30cd3e5d56df73d7383b8f50055833dcf691dee`, consensus `APPROVED` 3/3 on `ce9180d88363c1fb1e0519982c166a6e3d9b47fa`,
  `18/18` CI `SUCCESS`, calibration at
  `plans/I-1796318083-hac-pytest-migrate-unittest-b6/P-1796318107-ANA-G4N_calibration.md`, Predicted EV `44.67`, Actual
  EV `59.29`, ΔEV `+14.62`). Worktree `flow-hac-pytest-migrate-unittest-b6`, local/remote branches, and state file
  pruned.
- **Batch 7 ([PR #532](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/532), merged into `main` as
  `13ba6aa2d3` at `2026-12-03T21:12:23Z`, `hac-pytest-migrate-unittest-b7`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`), migrating 10 standalone leaf test modules (`test_executor_pre_push.py`,
  `test_artefacts.py`, `test_execution_commit_excludes_scratch.py`, `test_review_keeps_branch.py`,
  `test_stage_conflicts.py`, `test_planner_plan_fence_format.py`, `test_plan_scope_guard.py`,
  `test_review_loop_plan_artifacts.py`, `test_calibrate_nested_refs.py`, `test_stage5_fail_closed.py`) off `unittest` /
  `unittest.mock` to pure `pytest`. Verified via `pr_readiness.py 532 --record` (head
  `b9c3774cd438ebff873ded7380f6ba7c05832308`, consensus `APPROVED` 3/3 on `82318222`, `18/18` CI `SUCCESS`, calibration
  at `plans/I-1796321961-hac-pytest-migrate-unittest-b7/P-1796321985-ANA-G4N_calibration.md`, Predicted EV `34.48`,
  Actual EV `41.94`, ΔEV `+7.46`). Worktree `flow-hac-pytest-migrate-unittest-b7`, local/remote branches, and state file
  pruned.
- **Batch 8 ([PR #531](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/531), merged into `main` as
  `23032afe0d` at `2026-12-03T21:12:03Z`, `hac-pytest-migrate-unittest-b8`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`), migrating 10 standalone leaf test modules (`test_preflight_retries.py`,
  `test_calibrate_rebuild.py`, `test_review_loop_fixed_run.py`, `test_promotion_idempotence.py`,
  `test_consensus_withdrawal.py`, `test_host_push_retry_record_branch.py`, `test_preflight_claude_keychain.py`,
  `test_flow_proxy_opt_in.py`, `test_ref_names.py`, `test_resume_tip.py`) off `unittest` / `unittest.mock` to pure
  `pytest`. Verified via `pr_readiness.py 531 --record` (head `3972364a43526111bec03170d6546e6c1cb53751`, consensus
  `APPROVED` 3/3 on `119d0a61688051eabb5f0053f76238fcf4937094`, `18/18` CI `SUCCESS`, calibration at
  `plans/I-1796322036-hac-pytest-migrate-unittest-b8/P-1796322060-ANA-G4N_calibration.md`, Predicted EV `33.11`, Actual
  EV `43.26`, ΔEV `+10.15`). Worktree `flow-hac-pytest-migrate-unittest-b8`, local/remote branches, and state file
  pruned.
- **Batch 9 ([PR #533](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/533), merged into `main` as
  `4e54708b10` at `2026-12-03T21:12:23Z`, `hac-pytest-migrate-unittest-b9`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`, zero fallbacks), migrating 10 standalone leaf test modules
  (`test_flow_target_worktree.py`, `flow/github/test_review_post.py`, `test_calibrate_no_fallback.py`,
  `test_flow_default_branch_worktree.py`, `flow/test_worktree_all_stages.py`, `test_calibrate_full_stage5.py`,
  `flow/test_resume_checkpoint.py`, `test_launcher_coherence.py`, `flow/stages/test_decomposition_details.py`,
  `flow/test_diff_stays_in_intent_scope.py`) off `unittest` / `unittest.mock` to pure `pytest`. Verified via
  `pr_readiness.py 533 --record` (head `91142df35e196d1cc5085d24707b37a192368ac2`, consensus `APPROVED` 3/3 on
  `b94024f5130bc0596b7ecc28ba7069c83536a6fd`, `18/18` CI `SUCCESS`, calibration at
  `plans/I-1796322518-hac-pytest-migrate-unittest-b9/P-1796322543-ANA-G4N_calibration.md`, Predicted EV `42.16`, Actual
  EV `54.25`, ΔEV `+12.09`). Worktree `flow-hac-pytest-migrate-unittest-b9`, local/remote branches, and state file
  pruned.
- **Batch 10 ([PR #534](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/534), merged into `main` as
  `68d98eaba2` at `2026-12-03T21:12:41Z`, `hac-pytest-migrate-unittest-b10`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`, zero fallbacks), migrating 10 standalone leaf test modules
  (`test_review_loop_empty_diff.py`, `flow/review/test_carried_finding_clean_tree.py`,
  `test_review_carried_findings.py`, `test_final_head_timing_rerun.py`, `flow/stages/test_plan_resume_adopts_branch.py`,
  `test_models_cli.py`, `flow/review/test_ci_noise_rerun.py`, `test_calibrate_final_head_ci.py`,
  `flow/stages/test_execute_steps.py`, `test_review_loop_ensemble.py`) off `unittest` / `unittest.mock` to pure
  `pytest`. Verified via `pr_readiness.py 534 --record` (head `c4ec223eded10876272b2740caf121a5e35d96f3`, consensus
  `APPROVED` 3/3 on `a87313258527effbc867353394445fb0381e84a3`, `18/18` CI `SUCCESS`, calibration at
  `plans/I-1796324799-hac-pytest-migrate-unittest-b10/P-1796324823-ANA-G4N_calibration.md`, Predicted EV `56.76`, Actual
  EV `66.90`, ΔEV `+10.14`). Worktree `flow-hac-pytest-migrate-unittest-b10`, local/remote branches, and state file
  pruned.
- **Batch 11 ([PR #535](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/535), merged into `main` as
  `d010387c60` at `2026-12-03T22:49:36Z`, `hac-pytest-migrate-unittest-b11`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`, resumed Stage 5 calibrate cleanly after rerun of macOS build job
  `47196192043`), migrating 10 standalone leaf test modules (`test_review_local_test_failure.py`,
  `flow/test_stage_templates.py`, `flow/stages/test_replan_request.py`, `flow/review/test_ensemble.py`,
  `test_claude_credential.py`, `test_naming.py`, `flow/test_checkpoint.py`, `flow/review/test_records.py`,
  `flow/stages/test_plan_decision.py`, `flow/test_git_refs.py`) off `unittest` / `unittest.mock` to pure `pytest`.
  `holon intent-check` = 0 missing, 0 warnings; `coverage_refusal = None`; 0 overlap across 25 active/ready intents.
  - **Readiness (`pr_readiness.py 535 --record`):** `READY`, head `88c70ddd6f78441dd71e0f4dede70f1b4c6f291e`, consensus
    `APPROVED` on `e6975c51` (carried over), `18/18` CI `SUCCESS`, calibration at
    `plans/I-1796325402-hac-pytest-migrate-unittest-b11/P-1796325426-ANA-G4N_calibration.md`, Predicted EV `28.66` /
    Actual EV `35.51`, ΔEV `+6.85`. Worktree `flow-hac-pytest-migrate-unittest-b11`, local/remote branches, and state
    file pruned.
- **Batch 12 ([PR #536](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/536), merged into `main` as
  `37380da37f` at `2026-12-03T21:13:26Z`, `hac-pytest-migrate-unittest-b12`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`, resumed Stage 5 once from checkpoint after an initial macOS runner capacity
  cancellation), migrating 10 standalone leaf test modules (`cli/test_env_files_and_redaction.py`,
  `flow/test_end_of_flow_sync.py`, `test_review_restart.py`, `flow/github/test_pr.py`, `test_git.py`,
  `flow/test_plan_refresh.py`, `flow/stages/test_calibrate.py`, `test_malformed_config_never_crashes.py`,
  `flow/stages/test_decomposition.py`, `flow/stages/test_review.py`) off `unittest` / `unittest.mock` to pure `pytest`.
  Verified via `pr_readiness.py 536 --record` (head `5bbe03e1429157b2a3fdd632db180722f22e4ec9`, consensus `APPROVED` 3/3
  on `fd0c09ecca10929aeed90ffaf975875b61b28288`, `18/18` CI `SUCCESS`, calibration at
  `plans/I-1796325571-hac-pytest-migrate-unittest-b12/P-1796325603-ANA-G4N_calibration.md`, Predicted EV `38.34`, Actual
  EV `61.77`, ΔEV `+23.43`). Worktree `flow-hac-pytest-migrate-unittest-b12`, local/remote branches, and state file
  pruned.
- **Batch 13 ([PR #537](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/537), merged into `main` as
  `9581c87155` at `2026-12-03T22:51:11Z`, `hac-pytest-migrate-unittest-b13`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`, resumed Stage 5 once after queued macOS shard timeout), migrating 10
  standalone leaf `TestCase` test modules (`test_calibration_ev.py`, `test_sandbox_hermetic_guard.py`, `test_init.py`,
  `cli/test_doctor.py`, `test_executor_run_salvage.py`, `test_formatting.py`, `test_budgets.py`,
  `test_unique_stage_ids.py`, `test_intent_creator.py`, `test_executor_commands.py`, eliminating 19 `unittest` imports)
  off `unittest` / `unittest.mock` to pure `pytest`. `holon intent-check` = 0 missing, 0 warnings;
  `coverage_refusal = None`; 0 overlap across 27 active/ready intents.
  - **Readiness (`pr_readiness.py 537 --record`):** `READY`, head `be877b36883593033beb7940303a36b39104aa53`, consensus
    `APPROVED` 3/3 on `42557042334b42f247216b04fc6184183d3e71d6` (carried over by PR-own fingerprint), `18/18` CI
    `SUCCESS`, calibration at `plans/I-1796326037-hac-pytest-migrate-unittest-b13/P-1796326060-ANA-G4N_calibration.md`,
    Predicted EV `22.70` / Actual EV `30.94`, ΔEV `+8.24`. Worktree `flow-hac-pytest-migrate-unittest-b13`, local/remote
    branches, and state file pruned.
- **Batch 14 ([PR #538](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/538), merged into `main` as
  `bdf62850ed` at `2026-12-03T22:51:11Z`, `hac-pytest-migrate-unittest-b14`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`, zero fallbacks), migrating 6 medium-large standalone leaf test modules
  (`flow/stages/test_children.py`, `flow/review/test_consensus_integrity.py`, `flow/test_review_local_tests.py`,
  `test_review_resolver_failure.py`, `flow/review/test_conflict_gate.py`, `test_calibration_commit.py`) off `unittest` /
  `unittest.mock` to pure `pytest`. `holon intent-check` = 0 missing, 0 warnings; `coverage_refusal = None`; 0 overlap
  across 28 active/ready intents.
  - **Readiness (`pr_readiness.py 538 --record`):** `READY`, head `7e150c6c063f00da49b7e16f1427470e30e93a30`, consensus
    `APPROVED` 3/3 on `0931e2c824fed2117748a6d87a8cbf3e7854b3bc`, `18/18` CI `SUCCESS`, Predicted EV `52.21` / Actual EV
    `66.64`, ΔEV `+14.43`. Worktree `flow-hac-pytest-migrate-unittest-b14`, local/remote branches, and state file
    pruned.
- **Batch 15 ([PR #539](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/539), merged into `main` as
  `ae23751381` at `2026-12-03T22:51:29Z`, `hac-pytest-migrate-unittest-b15`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`, zero fallbacks), migrating 7 medium standalone leaf `TestCase` modules
  (`test_calibration.py`, `test_executor_outcome.py`, `test_executor_run.py`, `cli/test_flow_cli.py`,
  `test_executor_repair.py`, `test_executor_agent_output.py`, `test_calibration_dual_ev.py`, eliminating `14` `unittest`
  imports) off `unittest` / `unittest.mock` to pure `pytest`. `holon intent-check` = 0 missing, 0 warnings;
  `coverage_refusal = None`; 0 overlap across 29 active/ready intents.
  - **Readiness (`pr_readiness.py 539 --record`):** `READY`, head `2346fbd9ebbf84e3220fc056e70ddf2cfce634ae`, consensus
    `APPROVED` 3/3 on `ecb22249746f3605d0be69768b19863b16d4e8fb` (carried over by PR-own fingerprint), `18/18` CI
    `SUCCESS`, calibration at `plans/I-1796327648-hac-pytest-migrate-unittest-b15/P-1796327674-ANA-G4N_calibration.md`,
    Predicted EV `33.81` / Actual EV `45.52`, ΔEV `+11.71`. Worktree `flow-hac-pytest-migrate-unittest-b15`,
    local/remote branches, and state file pruned.
- **Batch 16 ([PR #540](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/540), merged into `main` as
  `7bc2c68b35` at `2026-12-03T22:51:49Z`, `hac-pytest-migrate-unittest-b16`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`, zero fallbacks), migrating 4 standalone `imp=0` leaf modules
  (`flow/test_dispatch.py`, `flow/review/test_sync_points.py`, `test_executor_agent_output_redaction.py`,
  `cli/test_main.py`, eliminating `6` `unittest` imports while staying `<= 900` lines each) off `unittest` /
  `unittest.mock` to pure `pytest`. `holon intent-check` = 0 missing, 0 warnings; `coverage_refusal = None`; 0 overlap
  across 30 active/ready intents.
  - **Readiness (`pr_readiness.py 540 --record`):** `READY`, head `428fc117023d0e989b263fef3bc7bfe90a53377c`, consensus
    `APPROVED` 3/3 on `cf364b41c7c50b0ac107ab0417dc651d3aa8b92e`, `18/18` CI `SUCCESS`, Predicted EV `34.87` / Actual EV
    `42.98`, ΔEV `+8.11`, all 4 files `<= 900L`. Worktree `flow-hac-pytest-migrate-unittest-b16`, local/remote branches,
    and state file pruned.
- **Batch 17 ([PR #541](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/541), merged into `main` as
  `5f46c984db` at `2026-12-03T22:51:49Z`, `hac-pytest-migrate-unittest-b17`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`, zero fallbacks), migrating the final 3 clean `imp=0` `TestCase` leaf modules
  (`test_ledger_query.py` `808L`, `test_calibration_metrics.py` `782L`, `test_agent_runner.py` `798L`, eliminating `22`
  `unittest` imports with zero remaining `unittest` refs) off `unittest` / `unittest.mock` to pure `pytest`.
  `holon intent-check` = 0 missing, 0 warnings; `coverage_refusal = None`; 0 overlap across 31 active/ready intents.
  - **Readiness (`pr_readiness.py 541 --record`):** `READY`, head `5bb0c179d3ed81f7d509851c5bc75b94b186baca`, consensus
    `APPROVED` 3/3 on `595dc0708f813141e5c1b68b3f37f78e5f1d3bc7` (carried over by PR-own fingerprint), `18/18` CI
    `SUCCESS`, calibration at `plans/I-1796329243-hac-pytest-migrate-unittest-b17/P-1796329270-ANA-G4N_calibration.md`,
    Predicted EV `44.14` / Actual EV `56.42`, ΔEV `+12.28`. Worktree `flow-hac-pytest-migrate-unittest-b17`,
    local/remote branches, and state file pruned.
- **Batch 18 ([PR #542](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/542), merged into `main` as
  `274ce197030328b355f48bf6e0a962b7930387cf` at `2026-12-04T02:21:13Z`, `hac-pytest-migrate-unittest-b18`):** Completed
  all 5 stages (`antigravity-agent` / `gemini-4-neon`, zero fallbacks) with
  `todo/intent-0176-hac-pytest-migrate-unittest-b18.json` and `todo/intent-coverage-0176-b18.json`, migrating 7
  helper-exporting test modules (`test_calibration_evaluating_agent.py` `148L`, `test_executor_characterisation.py`
  `413L`, `test_calibration_report.py` `330L`, `test_local_llm_health.py` `322L`, `test_local_llm_config.py` `458L`,
  `test_local_llm.py` `511L`, `test_url_credential_redaction.py` `869L`, eliminating `11` `unittest` imports while
  preserving every externally imported helper symbol and staying `<= 900` lines each) off `unittest` / `unittest.mock`
  to pure `pytest`. `holon intent-check` = 0 missing, 0 warnings; `coverage_refusal = None`; 0 overlap across 32
  active/ready intents.
  - **Readiness (`pr_readiness.py 542 --record`):** `READY`, head `debdeb1efd08edcd53f8d0b5d678c86fe5b155aa`, consensus
    `APPROVED` 3/3 on `728b6682`, `18/18` CI `SUCCESS`, Stage 5 calibration `calibrate=success` at
    `plans/I-1796329923-hac-pytest-migrate-unittest-b18/P-1796329970-ANA-G4N_calibration.md`, Predicted EV `39.85` /
    Actual EV `51.69`, ΔEV `+11.84`, `gates: consensus=ok, calibration=ok, pipeline=ok`. Worktree
    `flow-hac-pytest-migrate-unittest-b18`, local/remote `I-1796329923-hac-pytest-migrate-unittest-b18/*` branches, and
    state file pruned.
- **Batch 19 ([PR #543](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/543), merged into `main` as
  `16484ff6c1` at `2026-12-03T22:52:31Z`, `hac-pytest-migrate-unittest-b19`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`, zero fallbacks), migrating 5 helper-exporting `tc=False` test modules
  (`test_execution_notes_format.py`, `test_calibrate_sync.py`, `test_partial_salvage.py`,
  `flow/test_sync_boundaries.py`, `flow/review/test_resolver_touch_set.py`, eliminating `7` `unittest` imports while
  preserving every externally imported helper symbol and signature) off `unittest` / `unittest.mock` to pure `pytest`.
  `holon intent-check` = 0 missing, 0 warnings; `coverage_refusal = None`; 0 overlap across 33 active/ready intents.
  - **Readiness (`pr_readiness.py 543 --record`):** `READY`, head `7e3e71e2562a637577746d8c6ef4e225f7fbb698`, consensus
    `APPROVED` 3/3 on `8f47244db402599598b99e959aeea9f9b9337c70`, `18/18` CI `SUCCESS`, `11,629` tests passed,
    calibration at `plans/I-1796331116-hac-pytest-migrate-unittest-b19/P-1796331236-ANA-G4N_calibration.md`, Predicted
    EV `41.74` / Actual EV `55.41`, ΔEV `+13.67`. Worktree `flow-hac-pytest-migrate-unittest-b19`, local/remote
    branches, and state file pruned. Note: PR `#544` (`a91ffcbca9`) also cleared `test_turn_supervisor.py` off
    `unittest`.
- **Batch 20 ([PR #549](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/549), merged into `main` as
  `05d050fad2659489fb1dd131baa44db4d0341463`, `hac-pytest-migrate-unittest-b20`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`, zero fallbacks) with `todo/intent-0176-hac-pytest-migrate-unittest-b20.json`
  and `todo/intent-coverage-0176-b20.json`, migrating the remaining 4 standalone `imp=0` leaf modules
  (`flow/test_flow_stage_sccs_acyclic.py` `223L`, `test_config_env_inheritance.py` `270L`,
  `test_executor_token_telemetry.py` `481L`, `test_review_loop_resolver.py` `886L`, keeping every file `<= 900L`) off
  `unittest` / `unittest.mock` to pure `pytest`. `holon intent-check` = 0 missing, 0 warnings;
  `coverage_refusal = None`; 0 overlap across 14 active intents.
  - **Readiness (`pr_readiness.py 549 --record`):** `READY`, head `2cdab0ef1835c4280c2860b5ff0638aceae9c8f7`, consensus
    `APPROVED` on `32f0e541`, `18/18` CI `SUCCESS`, Stage 5 calibration `calibrate=success` at
    `plans/I-1796336458-hac-pytest-migrate-unittest-b20/P-1796336480-ANA-G4N_calibration.md`, Predicted EV `40.74` /
    Actual EV `49.74`, ΔEV `+9.00`, `gates: consensus=ok, calibration=ok, pipeline=ok`. Worktree
    `flow-hac-pytest-migrate-unittest-b20`, local/remote `I-1796336458-hac-pytest-migrate-unittest-b20/*` branches, and
    state file pruned.
- **Batch 21 ([PR #557](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/557), merged into `main` as
  `34d044d478096a488000ca4149e94ed9ea4283d3`, `hac-pytest-migrate-unittest-b21`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`), migrating 7 disjoint helper/fixture/doc files (`tests/doctor_replay.py`,
  `tests/env_file_capture.py`, `tests/sidecar_fixtures.py`, `tests/flow/stages/conftest.py`,
  `tests/calibrate_scenarios.py`, `tests/hermetic_fixtures.py`, `docs/hermetic_testing.md`) completely off `unittest` /
  `unittest.mock` (`rg -n -i unittest` returned `0` matches). Verified via `pr_readiness.py 557 --record` (`READY`, head
  `2025bdbb97052d7a5addbeaa1dd7e532ae2c2f69`, consensus `APPROVED` on `ff4de4c0`, `18/18` CI `SUCCESS`, Stage 5
  calibration `calibrate=success` at
  `plans/I-1796340919-hac-pytest-migrate-unittest-b21/P-1796340942-ANA-G4N_calibration.md`, Predicted EV `49.80` /
  Actual EV `60.68`, ΔEV `+10.88`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-pytest-migrate-unittest-b21`, local/remote `I-1796340919-hac-pytest-migrate-unittest-b21/*` branches, and
  state file pruned.
- **Batch 22 ([PR #560](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/560), merged into `main` as
  `54d18c1e3dbf2590ce219f143da1c7c788c59972`, `hac-pytest-migrate-unittest-b22`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`), migrating 4 disjoint helper/conftest/test files (`tests/conftest.py`,
  `tests/flow/github/test_ci.py`, `tests/flow/sleep_patch.py`, `tests/cli/_helpers.py`) off `unittest` / `unittest.mock`
  to pure `pytest` (`0` `unittest` references). Verified via `pr_readiness.py 560 --record` (`READY`, head
  `b2cb46d40e15bcb5677694c70edb684292613a1c`, consensus `APPROVED` on `663b54f1`, `18/18` CI `SUCCESS`, Stage 5
  calibration `calibrate=success` at
  `plans/I-1796341495-hac-pytest-migrate-unittest-b22/P-1796341545-ANA-G4N_calibration.md`, Predicted EV `41.13` /
  Actual EV `50.52`, ΔEV `+9.39`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-pytest-migrate-unittest-b22`, local/remote `I-1796341495-hac-pytest-migrate-unittest-b22/*` branches, and
  state file pruned.
- **Batch 23 ([PR #561](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/561), merged into `main` as
  `7cd3350e9b5c2ca6ab08ba039d23e638c5cd5d44`, `hac-pytest-migrate-unittest-b23`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`), migrating 3 disjoint flow test/helper modules (`tests/flow/lookup_patch.py`
  `104L`, `tests/flow/timed_dispatch.py` `61L`, `tests/flow/stages/test_execute.py` `621L`) off `unittest` /
  `unittest.mock` to pure `pytest` (`0` `unittest` references). Verified via `pr_readiness.py 561 --record` (`READY`,
  head `f339bf208316f6643abe5c890895a710edd4104b`, consensus `APPROVED` on `1de611f7`, `18/18` CI `SUCCESS`, Stage 5
  calibration `calibrate=success` at
  `plans/I-1796341680-hac-pytest-migrate-unittest-b23/P-1796341705-ANA-G4N_calibration.md`, Predicted EV `39.06` /
  Actual EV `48.93`, ΔEV `+9.87`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-pytest-migrate-unittest-b23`, local/remote `I-1796341680-hac-pytest-migrate-unittest-b23/*` branches, and
  state file pruned.
- **Batch 24 ([PR #562](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/562), merged into `main` as
  `2992aea1ab53d5ee6791a204f2a8e09cf8e53145`, `hac-pytest-migrate-unittest-b24`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`), migrating 3 disjoint helper & test modules (`tests/flow/helpers.py`,
  `tests/review_loop_stubs.py`, `tests/test_review_dispatch.py`) off `unittest` / `unittest.mock` to pure `pytest` (`0`
  `unittest` references). Verified via `pr_readiness.py 562 --record` (`READY`, head
  `1a48ff7f344db9e62c5d26ab44f790d6c3981752`, consensus `APPROVED` on `9f55403f`, `18/18` CI `SUCCESS`, Stage 5
  calibration `calibrate=success` at
  `plans/I-1796341737-hac-pytest-migrate-unittest-b24/P-1796341760-ANA-G4N_calibration.md`, Predicted EV `50.12` /
  Actual EV `60.17`, ΔEV `+10.05`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-pytest-migrate-unittest-b24`, local/remote `I-1796341737-hac-pytest-migrate-unittest-b24/*` branches, and
  state file pruned.
- **Batch 25 ([PR #563](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/563), merged into `main` as
  `6acefd66071036928232606a719d0d30e2654508`, `hac-pytest-migrate-unittest-b25`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`, resumed cleanly after Stage 3 90s stall timeout with
  `HOLON_TURN_STALL_SECONDS=600`), migrating `tests/test_review_loop.py` (`846L` `<= 850L`) off `unittest` /
  `unittest.mock` to pure `pytest` (`0` `unittest` references). Verified via `pr_readiness.py 563 --record` (`READY`,
  head `7802fa5ab914b6dfd55f62d033ff56184a898bc6`, consensus `APPROVED` on `3cb2a3d0`, `18/18` CI `SUCCESS`, Stage 5
  calibration `calibrate=success` at
  `plans/I-1796341978-hac-pytest-migrate-unittest-b25/P-1796342007-ANA-G4N_calibration.md`, Predicted EV `48.52` /
  Actual EV `63.50`, ΔEV `+14.98`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-pytest-migrate-unittest-b25`, local/remote `I-1796341978-hac-pytest-migrate-unittest-b25/*` branches, and
  state file pruned.
- **Batch 26 ([PR #564](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/564), merged into `main` as
  `602040651e400fdd220a8ed60d1e7e71fd1f5006` at `2026-12-04T02:26:25Z`, `hac-pytest-migrate-unittest-b26`):** Completed
  all 5 stages (`antigravity-agent` / `gemini-4-neon`), migrating `tests/executor_fixtures.py` and
  `tests/flow/decomposition_fakes.py` off `unittest` / `unittest.mock` to pure `pytest` (`0` `unittest` references).
  Verified via `pr_readiness.py 564 --record` (`READY`, head `70a5287ef560d777625a30408273df292f9fe23d`, consensus
  `APPROVED` on `ac6a4c18`, `18/18` CI `SUCCESS`, Stage 5 calibration `calibrate=success` at
  `plans/I-1796342375-hac-pytest-migrate-unittest-b26/P-1796342405-ANA-G4N_calibration.md`, Predicted EV `40.21` /
  Actual EV `48.00`, ΔEV `+7.79`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-pytest-migrate-unittest-b26`, local/remote `I-1796342375-hac-pytest-migrate-unittest-b26/*` branches, and
  state file pruned.
- **Remaining (`main` at `693f81789`):** Only `apps/sandbox-executor/tests/loopback_http.py` (whose
  `serve_on_loopback(case: unittest.TestCase, ...)` at line 22 now has **zero callers** after `#542` migrated
  `test_local_llm_health.py` to `LoopbackHTTPServer`) + the tracked-file `unittest` hygiene guard remain
  (`tests.unittest_imports`: `33 -> 1`, `-183` vs baseline `184`).

## Resolution

Delivered via [PR #575](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/575) and merged into `main`
(`2f8ed67c0`):

- **Key Deliverables**: Deleted the dead `serve_on_loopback` helper and the last `unittest` import from
  `tests/loopback_http.py`, and added a case-insensitive forbidden-token rule to `tests/test_repository_hygiene.py`
  (historical ledgers/plans/executions excluded). `git grep unittest` outside historical records on `main` now returns
  nothing, so the bean is complete.
- **Verification**: `pr_readiness.py 575 --record`: READY: PR #575 (Holon-Agentic-Coder/holon-agentic-coder) — head
  `d9a01765` (gates: consensus=ok, calibration=ok, pipeline=ok)
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed.

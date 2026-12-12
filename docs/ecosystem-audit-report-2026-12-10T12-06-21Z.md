# Ecosystem Audit Report (2026-12-10T12:06:21Z)

- **Target**: `9.5+ / 10` per aspect (**advisory only**; latch first, no hard fail yet)
- **Repositories audited**: 2

## Snapshot Metrics

| Metric                                                    |                  holon-agentic-coder |                     holon-coherence |
| --------------------------------------------------------- | -----------------------------------: | ----------------------------------: |
| Commit                                                    |          `a80064b5c` (`origin/main`) |         `e16dd73b7` (`origin/main`) |
| Source files / LOC                                        |                         521 / 75,268 |                        120 / 14,494 |
| Return-typed %                                            |                               100.0% |                              100.0% |
| Files >200L / >350L / >400L                               |                        125 / 12 / 11 |                          13 / 0 / 0 |
| Max CC / Max nesting                                      |                               15 / 4 |                              14 / 4 |
| Import cycles                                             |                                    1 |                                   0 |
| Shallow wrappers (audit AST)                              |                           101 (2.2%) |                           43 (4.9%) |
| Shallow wrappers (target ratchet script: count/functions) |                     106/4629 (2.29%) |                        NOT_MEASURED |
| Bare / broad / silent except                              |                          0 / 143 / 0 |                           0 / 5 / 0 |
| Docstrings / `# why:` / prose                             |                         9 / 1034 / 3 |                          0 / 44 / 0 |
| Tests (`test_*` / LOC / unittest)                         |                  7,337 / 161,171 / 0 |                  1,523 / 29,468 / 0 |
| Budgets (over / orphaned / stale)                         |                           0 / 1 / 11 |                           0 / 0 / 6 |
| Pending fragments (files / rows)                          |                         1293 / 13272 |                          321 / 2825 |
| Held-out pass@1                                           |             0.836735 (41/49), open 8 |            0.907407 (49/54), open 5 |
| Tool-call failure rate (measured/total executions)        | 0.0 (0/525 calls, 10/653 executions) | 0.0 (0/152 calls, 6/137 executions) |
| Reverts in window                                         |                                 0/50 |                                0/50 |

## Baseline Latch Comparison

- **Improved**: 11 | **Unchanged**: 4 | **Regressed**: 1 | **Skipped (`NOT_MEASURED`)**: 2
- Regression `holon-agentic-coder` `agent_loop.knowledge.pending_fragment_files`: 423 -> 1293 (delta 870.0)

## Held-out pass@1 per Audit

| Audit (UTC)          | Repo                |       pass@1 | Passed / Total | Plot (0 to 1)          |
| -------------------- | ------------------- | -----------: | -------------: | ---------------------- |
| 2026-12-03T11:33:16Z | holon-agentic-coder | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-03T13:29:15Z | holon-agentic-coder | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-03T21:21:08Z | holon-agentic-coder | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-03T21:57:34Z | holon-agentic-coder | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-03T23:02:23Z | holon-agentic-coder | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-04T02:43:59Z | holon-agentic-coder | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-04T05:21:05Z | holon-coherence     | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-04T05:21:14Z | holon-agentic-coder |        1.000 |            8/8 | `####################` |
| 2026-12-05T09:55:16Z | holon-coherence     | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-05T09:55:19Z | holon-agentic-coder |        1.000 |            8/8 | `####################` |
| 2026-12-05T09:56:38Z | holon-agentic-coder |        1.000 |            8/8 | `####################` |
| 2026-12-05T09:58:06Z | holon-agentic-coder |        1.000 |            8/8 | `####################` |
| 2026-12-05T10:00:01Z | holon-agentic-coder |        1.000 |            8/8 | `####################` |
| 2026-12-05T10:01:26Z | holon-agentic-coder |        0.952 |          40/42 | `###################.` |
| 2026-12-05T11:47:51Z | holon-coherence     | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-05T11:47:54Z | holon-agentic-coder |        0.952 |          40/42 | `###################.` |
| 2026-12-05T12:35:31Z | holon-coherence     | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-05T12:35:35Z | holon-agentic-coder |        0.952 |          40/42 | `###################.` |
| 2026-12-05T14:54:30Z | holon-coherence     |        0.857 |          30/35 | `#################...` |
| 2026-12-05T14:54:37Z | holon-agentic-coder |        0.816 |          40/49 | `################....` |
| 2026-12-06T13:42:54Z | holon-agentic-coder |        0.816 |          40/49 | `################....` |
| 2026-12-06T13:42:54Z | holon-coherence     |        0.857 |          30/35 | `#################...` |
| 2026-12-06T13:42:54Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-06T21:09:56Z | holon-agentic-coder |        0.816 |          40/49 | `################....` |
| 2026-12-06T21:09:56Z | holon-coherence     |        0.857 |          30/35 | `#################...` |
| 2026-12-06T21:09:56Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-06T21:38:10Z | holon-agentic-coder |        0.816 |          40/49 | `################....` |
| 2026-12-06T21:38:10Z | holon-coherence     |        0.857 |          30/35 | `#################...` |
| 2026-12-06T21:38:10Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-06T23:29:16Z | holon-agentic-coder |        0.816 |          40/49 | `################....` |
| 2026-12-06T23:29:16Z | holon-coherence     |        0.857 |          30/35 | `#################...` |
| 2026-12-06T23:29:16Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T00:14:33Z | holon-agentic-coder |        0.816 |          40/49 | `################....` |
| 2026-12-07T00:14:33Z | holon-coherence     |        1.000 |          35/35 | `####################` |
| 2026-12-07T00:14:33Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T01:48:29Z | holon-agentic-coder |        0.816 |          40/49 | `################....` |
| 2026-12-07T01:48:29Z | holon-coherence     |        1.000 |          35/35 | `####################` |
| 2026-12-07T01:48:29Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T02:34:54Z | holon-agentic-coder |        0.816 |          40/49 | `################....` |
| 2026-12-07T02:34:54Z | holon-coherence     |        1.000 |          35/35 | `####################` |
| 2026-12-07T02:34:54Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T03:02:05Z | holon-agentic-coder |        0.816 |          40/49 | `################....` |
| 2026-12-07T03:02:05Z | holon-coherence     |        1.000 |          35/35 | `####################` |
| 2026-12-07T03:02:05Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T07:21:49Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-07T07:21:49Z | holon-coherence     |        1.000 |          35/35 | `####################` |
| 2026-12-07T07:21:49Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T10:54:44Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-07T10:54:44Z | holon-coherence     |        1.000 |          35/35 | `####################` |
| 2026-12-07T10:54:44Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T11:55:38Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-07T11:55:38Z | holon-coherence     |        1.000 |          35/35 | `####################` |
| 2026-12-07T11:55:38Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T15:57:19Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-07T15:57:19Z | holon-coherence     |        1.000 |          35/35 | `####################` |
| 2026-12-07T15:57:19Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T20:51:56Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-07T20:51:56Z | holon-coherence     |        1.000 |          35/35 | `####################` |
| 2026-12-07T20:51:56Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-08T10:09:48Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-08T10:09:48Z | holon-coherence     |        1.000 |          35/35 | `####################` |
| 2026-12-08T10:09:48Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-08T11:41:43Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-08T11:41:43Z | holon-coherence     |        0.976 |          40/41 | `####################` |
| 2026-12-08T11:41:43Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-08T12:40:49Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-08T12:40:49Z | holon-coherence     |        1.000 |          41/41 | `####################` |
| 2026-12-08T12:40:49Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-08T22:10:34Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-08T22:10:34Z | holon-coherence     |        0.837 |          41/49 | `#################...` |
| 2026-12-08T22:10:34Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-09T03:41:32Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-09T03:41:32Z | holon-coherence     |        0.898 |          44/49 | `##################..` |
| 2026-12-09T03:41:32Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-09T11:01:04Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-09T11:01:04Z | holon-coherence     |        0.898 |          44/49 | `##################..` |
| 2026-12-09T11:01:04Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-09T11:58:40Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-09T11:58:40Z | holon-coherence     |        0.898 |          44/49 | `##################..` |
| 2026-12-09T11:58:40Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-09T12:42:32Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-09T12:42:32Z | holon-coherence     |        0.898 |          44/49 | `##################..` |
| 2026-12-09T12:42:32Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-09T14:37:43Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-09T14:37:43Z | holon-coherence     |        0.898 |          44/49 | `##################..` |
| 2026-12-09T14:37:43Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-09T21:53:21Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-09T21:53:21Z | holon-coherence     |        0.907 |          49/54 | `##################..` |
| 2026-12-09T21:53:21Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-10T00:27:27Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-10T00:27:27Z | holon-coherence     |        0.907 |          49/54 | `##################..` |
| 2026-12-10T02:23:24Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-10T02:23:24Z | holon-coherence     |        0.907 |          49/54 | `##################..` |
| 2026-12-10T02:23:24Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-10T04:08:38Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-10T04:08:38Z | holon-coherence     |        0.907 |          49/54 | `##################..` |
| 2026-12-10T07:06:42Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-10T07:06:42Z | holon-coherence     |        0.907 |          49/54 | `##################..` |
| 2026-12-10T12:06:21Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-10T12:06:21Z | holon-coherence     |        0.907 |          49/54 | `##################..` |

## 12-Aspect Signals: `holon-agentic-coder`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                       | Target                        |
| ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=1, hubs=10, unimported=1                                                                                                                                                                                                                                                                                                                                        | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=521 (75268L), >200=125, >350=12, over=0, orphaned=1, stale=11, wrappers=101, ratchet_wrappers=106/4629 (2.29%)                                                                                                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=15, max_nesting=4, noqa=22                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[mypy], env_reads=37, sys_exit=61                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=9, why=1034, other_prose=3                                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=605 (161171L, 7337 tests), unittest=0, >900L=0; flakiness=NOT_MEASURED                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=143, silent_pass=0                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=1, skip_review_mentions=0, touch_precision=0.954                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, pending=1293f/13272r, kb=617, wisdom=7                                                                                                                                                                                                                                                                                                   | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=0, cals=688, ev_err_med=10.96, bug_drag=23, size_cal_err(s/m/l)=3.259/2.26/4.155, entropy_risk_corr=0.025, pass@1=0.836735 (41/49)                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=1029.7s, tokens_med=449535.0 (158/688, 23.0%), diff_med=416.0; tool_fail_rate=0.0 (0/525 calls, 10/653 executions); ev_per_slot_h=36.039 (s/m/l=43.366/32.12/33.817; normalised 0.63) over 304 attempts, halt=0.374 (s/m/l=0.322/0.167/0.0), resume=0.359, recut=0.037, review_iters=1.0, queue_min=0.3, ready_to_queue_min=37.4; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `patch_to_verdict_latency_seconds`: NOT_MEASURED: CI check timestamps require GitHub API logs outside local git
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `test_flakiness_rate`: NOT_MEASURED: read-only audit does not execute multi-seed test suites

## 12-Aspect Signals: `holon-coherence`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                | Target                        |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=10, unimported=0                                                                                                                                                                                                                                                                                                                                                 | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=120 (14494L), >200=13, >350=0, over=0, orphaned=0, stale=6, wrappers=43, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                                                                                                                | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=14, max_nesting=4, noqa=4                                                                                                                                                                                                                                                                                                                                                | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[mypy], env_reads=5, sys_exit=11                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=44, other_prose=0                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=112 (29468L, 1523 tests), unittest=0, >900L=0; flakiness=NOT_MEASURED                                                                                                                                                                                                                                                                                                | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=5, silent_pass=0                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=4, skip_review_mentions=0, touch_precision=0.992                                                                                                                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=16, pending=321f/2825r, kb=95, wisdom=4                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=9, cals=132, ev_err_med=0.55, bug_drag=0, size_cal_err(s/m/l)=0.504/1.017/NOT_MEASURED, entropy_risk_corr=0.286, pass@1=0.907407 (49/54)                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=241.9s, tokens_med=143283.0 (32/132, 24.2%), diff_med=312.0; tool_fail_rate=0.0 (0/152 calls, 6/137 executions); ev_per_slot_h=3.41 (s/m/l=4.548/-0.278/NOT_MEASURED; normalised 1.764) over 69 attempts, halt=0.286 (s/m/l=0.255/0.667/NOT_MEASURED), resume=0.304, recut=0.04, review_iters=1.0, queue_min=0.3, ready_to_queue_min=33.7; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `patch_to_verdict_latency_seconds`: NOT_MEASURED: CI check timestamps require GitHub API logs outside local git
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `target_shallow_wrapper_ratchet`: NOT_MEASURED: scripts/check_shallow_wrappers.py not present in repository
- `test_flakiness_rate`: NOT_MEASURED: read-only audit does not execute multi-seed test suites

## Three-Target Scorecard (HAC, Coherence, harness)

Audit trigger: fifth merge (15 since the `07:06:42Z` audit: HAC `#763`-`#768`, `#770`, `#771`, `#773`-`#776`, `#780`;
Coherence `#171`, `#172`). Compared with `docs/ecosystem-audit-report-2026-12-10T07-06-42Z.md`. HAC was measured at
`origin/main` `a80064b5c` (`#776`, the last merge), Coherence at `e16dd73b7` (`#171`/`#172`), with
`--baseline todo/ecosystem-baseline-hac.json`. The harness was measured at `HEAD` `8d8c516b7` in a second run
(`--repo <harness root> --ref HEAD`) and merged in here by hand. Slice economics now use the corrected per-attempt
measure (bean 0911), so EV per slot-hour and halt rates are not comparable with the 07:06Z figures (54.6 and 0.012 there
were the latest-run-only measure).

| #   | Aspect                        | HAC (vs 07:06) | COH (vs 07:06)   | Harness (vs 07:06) | Beans                                      |
| --- | ----------------------------- | -------------- | ---------------- | ------------------ | ------------------------------------------ |
| 1   | Architecture & boundaries     | 8.9 (=)        | **9.6** (=)      | 9.3 (=)            | HAC 0531, 0537                             |
| 2   | Modularity & sizing           | 9.3 (+0.2)     | **9.5** (=)      | 8.0 (=)            | HAC 0713, 0537 (11 stale); 0887            |
| 3   | Complexity & control flow     | **9.5** (=)    | **9.6** (=)      | 7.0 (=)            | harness 0912 (86 `noqa`)                   |
| 4   | Clean code & idiomatic Python | 9.2 (+0.2)     | 9.4 (=)          | 8.8 (=)            | HAC 0533                                   |
| 5   | Self-documenting code         | **9.8** (=)    | **9.6** (=)      | **9.5** (=)        | -                                          |
| 6   | Extensibility & seams         | 9.0 (=)        | **9.5** (+0.1)   | 7.5 (=)            | HAC 0794                                   |
| 7   | Verification & determinism    | **9.5** (+0.1) | **9.5** (=)      | 8.8 (=)            | 0759                                       |
| 8   | Resilience & failure modes    | **9.6** (=)    | **9.6** (=)      | 8.3 (=)            | 0898 (exit -9)                             |
| 9   | Security & guardrails         | **9.6** (=)    | **9.7** (=)      | 8.5 (=)            | -                                          |
| 10  | Observability & knowledge     | 8.6 (-0.1)     | 8.0 (=)          | 7.0 (=)            | 0636 (1,293), 0620                         |
| 11  | Self-improvement efficacy     | 9.2 (-0.2)     | 9.4 (-0.1)       | 6.8 (-0.2)         | **0884** (scope repeats), 0418             |
| 12  | Loop efficiency & economics   | 7.3 (-0.2)     | 8.2 (-0.2)       | 5.2 (-0.1)         | **0883**, **0924**, 0906, 0910             |
|     | **Mean (12 aspects)**         | **9.13** (=)   | **9.30** (-0.02) | **7.89** (-0.03)   | At 9.5+: HAC 3, 5, 7, 8, 9; COH 1-9 exc. 4 |

Score changes:

- **HAC 2 +0.2:** the target's wrapper ratchet fell from `141 / 4,621` (3.05%) to `106 / 4,629` (2.29%), the audit AST
  count from 135 to 101 (`#765`, `#770`, `#775`). Files over 350 lines 15 to 12, over 400 14 to 11. Held back: stale
  budget overrides rose from 8 to 11 (bean 0537).
- **HAC 4 +0.2:** direct environment reads halved, 75 to 37 (`#773`, reads through the resolver).
- **HAC 7 +0.1:** `#776` (unit tests use no real Docker) and `#764` (full-suite test slots) remove two host-load sources
  of nondeterminism; tests 7,286 to 7,337.
- **HAC 10 -0.1:** pending fragments rose again, 1,254 to 1,293 files (13,272 rows), although `#767` (engine commits its
  own pending rows) merged; the promotion PR flow (0636) is running.
- **HAC/COH 11 -0.2/-0.1, harness 11 -0.2:** the intent-scope failure class repeated four times today (CF-0192, CF-0196,
  CF-0202 and bean 0910), with three re-cuts and closed PRs (`#747`, `#769`, COH `#176`); the ledger rule of CF-0178 has
  no check yet (bean 0884, raised to high).
- **HAC/COH 12 -0.2, harness 12 -0.1:** Stage 4 CI waits took 7.98 slot-hours in the window, 7.97 h of it macOS runner
  queue; the merge-queue median rose from 19.2 to 34.2 min (bean 0883). Review iterations improved (window median 1, was
  2). COH also lost a Stage 3 attempt to exit -9 under 8 flows (bean 0898). Harness: CF-0201, the watcher missed a merge
  for 28 min (bean 0906).
- **COH 6 +0.1:** `#172` agent-profile registry replaces a hard-coded profile table.

## Harness signals (`holon-agentic-coder-ref-metadata@8d8c516b7`, `HEAD`)

- Size: 110 source files / 19,712 LOC (was 106 / 18,823). Tests: 59 files / 13,189 LOC / 785 tests, 0 over 900 lines.
- Return typing 100.0%, mypy configured; max CC 66 (`run_flow`, exempt for its port, 0887); nesting 5; 86 `noqa` (+1).
- 0 cycles; 89 shallow wrappers (was 85). Bare / broad / silent except 0 / 8 / 0; docstrings / `# why:` / prose 0 / 56
  / 0. 0 unpinned actions and `FROM`; 0 reverts in 50 commits.
- Coordinator ledger: 203 rows, +9 since the last audit (CF-0194 to CF-0202).

## Slice Economics (corrected per-attempt measure, bean 0911)

| Signal                                                  | HAC                   | COH                    |
| ------------------------------------------------------- | --------------------- | ---------------------- |
| Flows / merged / attempts                               | 198 / 166 / 304       | 56 / 50 / 69           |
| `risk_adjusted_ev_per_slot_hour` (normalised)           | 36.0 (0.63)           | 3.41 (1.76)            |
| EV per slot-hour: small / medium / large                | 43.4 / 32.1 / 33.8    | 4.55 / -0.28 / -       |
| Halt rate (total)                                       | 0.374                 | 0.286                  |
| Halt parts: wrapper / ledger                            | 0.313 / 0.152         | 0.179 / 0.125          |
| Halt rate by band: small / medium / large               | 0.322 / 0.167 / 0.0   | 0.255 / 0.667 / -      |
| Resume / re-cut rate                                    | 0.359 / 0.037         | 0.304 / 0.040          |
| Calibration error median (Aspect 11): s / m / l         | 3.26 / 2.26 / 4.16    | 0.50 / 1.02 / -        |
| Entropy: cal. error median / variance; slot-h variance  | 3.13 / 19.34; 0.68    | 0.53 / 0.20; 0.10      |
| Entropy-risk correlation                                | 0.03                  | 0.29                   |
| Merge-queue wait, window median / longest (gh, by hand) | 34.2 / 110.2 min (13) | 28.1 min (2)           |
| Maintainer ready-to-queue, window median (by hand)      | 11.7 min              | 2.5 min                |
| Review iterations, window median (flow logs, by hand)   | 1 (1 x13, 2 x9, 3, 4) | (in the same 24 flows) |

Reading:

- The script's `slice_merge_queue_wait_median` (0.3 min) and `slice_review_iterations_median` (1) are wrong for the
  window: the first is a 150-PR median dominated by pre-ruleset merges, the second counts posted consensus reviews, and
  the engine posts one per PR. Window figures above are by hand (bean 0924).
- The small band halts at 0.322 (HAC) and 0.255 (COH), above the 0.25 action line of the sizing policy; the window's
  only Stage 4 failures were the four out-of-touch-set halts below, and the only other halt was one exit -9.
- Large slices (2 HAC flows) halted none and scored EV per slot-hour close to medium; no evidence against bigger slices.

## Findings of this audit (ranked by value)

1. **macOS runner queue (bean 0883, extended).** 26 Stage 4 CI waits in the window cost 7.98 slot-hours; macOS was the
   slowest check in 15 and accounts for 7.97 h of queue (median 1,662 s, worst 3,374 s for a 63 s job). The merge queue
   median went from 19.2 to 34.2 min (longest 110 min). At 12:09Z 17 macOS jobs were live and 4 running: main-push and
   PR-head legs that the queue re-tests compete with the required queue checks for one org-wide pool. Proposal: macOS
   legs only on `merge_group` and the daily schedule. Expected: about 6 slot-hours per 5-h window back, queue median to
   about 12 min.
2. **Stage 4 out-of-touch-set halts (bean 0884, extended, raised to high; engine side 0418).** 0901 (`delta_review.py`),
   0910 (`loop_state.py`, `loop_iteration.py`), 0919 (`scripts/check_no_harness_references.py`) and CF-0192
   (`delta_review_request.py`): about 4-5 slot-hours and three re-cuts. The drafter gates as built catch none of them:
   `intent_coverage` maps acceptance items and full-suite evidence only, and `launch_readiness` checks overlap. Three
   checks on the prototype patch would have caught three of four: cross-module private names (0901:
   `delta_review._pull_request_base`), checker dodges (0919: `vars(checker)["scan_text"]`) and scope designed around a
   running flow (0910 kept `loop_iteration.py` out for `hac-adjudicated-nit-turn`); the callers check already in 0884
   covers CF-0192.
3. **Audit metric errors (bean 0924, new).** Queue wait and review iterations from `gh` misread the window; Stage 4 CI
   wait is not a rubric signal.
4. **Host memory (bean 0898, extended).** `coh-no-reexport-facades` Stage 3 exit -9 at 12:08Z with 8 flows live.
5. **Watcher missed a merge (bean 0906, extended).** CF-0201: a fixed 2-PR poll dropped `#767` for 28 min.

Examined and found in order: review iterations fell to a median of 1 (`#757`, `#763` effects); 0 reverts in 50 commits
in every target; no new import cycle; max CC 15 and nesting 4 held in HAC; maintainer ready-to-queue wait stayed near 10
min; CF-0197 (hook bypass) and CF-0198 (pattern kill) are now in the standing preamble.

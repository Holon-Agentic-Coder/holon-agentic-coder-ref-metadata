# Ecosystem Audit Report (2026-12-10T23:13:09Z)

- **Target**: `9.5+ / 10` per aspect (**advisory only**; latch first, no hard fail yet)
- **Repositories audited**: 2

## Snapshot Metrics

| Metric                                                    |                  holon-agentic-coder |                     holon-coherence |
| --------------------------------------------------------- | -----------------------------------: | ----------------------------------: |
| Commit                                                    |          `48138c586` (`origin/main`) |         `4e0ee51f8` (`origin/main`) |
| Source files / LOC                                        |                         534 / 76,922 |                        121 / 14,028 |
| Return-typed %                                            |                               100.0% |                              100.0% |
| Files >200L / >350L / >400L                               |                        128 / 10 / 10 |                          13 / 0 / 0 |
| Max CC / Max nesting                                      |                               15 / 4 |                              14 / 4 |
| Import cycles                                             |                                    1 |                                   0 |
| Shallow wrappers (audit AST)                              |                           104 (2.2%) |                           43 (4.9%) |
| Shallow wrappers (target ratchet script: count/functions) |                     109/4769 (2.29%) |                        NOT_MEASURED |
| Bare / broad / silent except                              |                          0 / 142 / 0 |                           0 / 5 / 0 |
| Docstrings / `# why:` / prose                             |                         9 / 1048 / 3 |                          0 / 47 / 0 |
| Tests (`test_*` / LOC / unittest)                         |                  7,446 / 163,440 / 0 |                  1,553 / 30,322 / 0 |
| Budgets (over / orphaned / stale)                         |                           0 / 1 / 13 |                           0 / 0 / 6 |
| Pending fragments (files / rows)                          |                         1329 / 13580 |                          345 / 2995 |
| Held-out pass@1                                           |             0.836735 (41/49), open 8 |            0.907407 (49/54), open 5 |
| Tool-call failure rate (measured/total executions)        | 0.0 (0/525 calls, 10/665 executions) | 0.0 (0/152 calls, 6/145 executions) |
| Reverts in window                                         |                                 0/50 |                                0/50 |

## Baseline Latch Comparison

- **Improved**: 11 | **Unchanged**: 4 | **Regressed**: 1 | **Skipped (`NOT_MEASURED`)**: 2
- Regression `holon-agentic-coder` `agent_loop.knowledge.pending_fragment_files`: 423 -> 1329 (delta 906.0)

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
| 2026-12-10T15:28:42Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-10T15:28:42Z | holon-coherence     |        0.907 |          49/54 | `##################..` |
| 2026-12-10T23:13:09Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-10T23:13:09Z | holon-coherence     |        0.907 |          49/54 | `##################..` |

## 12-Aspect Signals: `holon-agentic-coder`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | Target                        |
| ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=1, hubs=10, unimported=1                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=534 (76922L), >200=128, >350=10, over=0, orphaned=1, stale=13, wrappers=104, ratchet_wrappers=109/4769 (2.29%)                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=15, max_nesting=4, noqa=22                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[mypy], env_reads=37, sys_exit=61                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=9, why=1048, other_prose=3                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=612 (163440L, 7446 tests), unittest=0, >900L=0; flakiness=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=142, silent_pass=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=3, skip_review_mentions=0, touch_precision=0.955                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, pending=1329f/13580r, kb=618, wisdom=7                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=3, cals=701, ev_err_med=10.915, bug_drag=23, size_cal_err(s/m/l)=3.407/2.635/4.155, entropy_risk_corr=0.078, pass@1=0.836735 (41/49)                                                                                                                                                                                                                                                                                                                                                                                                                | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=1058.55s, tokens_med=535386.0 (171/701, 24.4%), diff_med=414.5; tool_fail_rate=0.0 (0/525 calls, 10/665 executions); ev_per_slot_h=35.482 (s/m/l=41.321/31.839/33.817; normalised 0.618) over 319 attempts, halt=0.38 (s/m/l=0.333/0.143/0.0), resume=0.365, recut=0.044, review_iters(logs)=1.0 (window 2.5; consensus_posted 1.0), queue_min(window)=69.6 (n=6, longest 72.1; all 0.3), ready_to_queue_min(window)=375.5 (all 42.1), s4_ci_wait_h(window)=3.06 (macOS 2.67, other 0.19, unattributed 0.2; macOS share 0.933 over 22 waits); compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `patch_to_verdict_latency_seconds`: NOT_MEASURED: CI check timestamps require GitHub API logs outside local git
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `test_flakiness_rate`: NOT_MEASURED: read-only audit does not execute multi-seed test suites

## 12-Aspect Signals: `holon-coherence`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | Target                        |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=10, unimported=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=121 (14028L), >200=13, >350=0, over=0, orphaned=0, stale=6, wrappers=43, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=14, max_nesting=4, noqa=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[mypy], env_reads=5, sys_exit=11                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=47, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=117 (30322L, 1553 tests), unittest=0, >900L=0; flakiness=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=5, silent_pass=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=7, skip_review_mentions=0, touch_precision=0.991                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=16, pending=345f/2995r, kb=96, wisdom=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=140, ev_err_med=0.545, bug_drag=0, size_cal_err(s/m/l)=0.504/0.879/0.35, entropy_risk_corr=0.25, pass@1=0.907407 (49/54)                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=240.8s, tokens_med=396077.0 (40/140, 28.6%), diff_med=310.0; tool_fail_rate=0.0 (0/152 calls, 6/145 executions); ev_per_slot_h=2.974 (s/m/l=3.891/-0.319/-0.301; normalised 1.746) over 74 attempts, halt=0.283 (s/m/l=0.235/0.5/0.667), resume=0.3, recut=0.052, review_iters(logs)=1.0 (window 1.0; consensus_posted 1.0), queue_min(window)=447.8 (n=3, longest 452.4; all 0.3), ready_to_queue_min(window)=57.3 (all 15.5), s4_ci_wait_h(window)=0.0 (macOS 0.0, other 0.0, unattributed 0.0; macOS share 0.0 over 1 waits); compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `patch_to_verdict_latency_seconds`: NOT_MEASURED: CI check timestamps require GitHub API logs outside local git
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `target_shallow_wrapper_ratchet`: NOT_MEASURED: scripts/check_shallow_wrappers.py not present in repository
- `test_flakiness_rate`: NOT_MEASURED: read-only audit does not execute multi-seed test suites

## Three-Target Scorecard (HAC, Coherence, harness)

Audit trigger: fifth merge (9 since the `15:28:42Z` audit: HAC `#783`, `#785`, `#786`, `#787`, `#788`, `#789`; Coherence
`#178`, `#180`, `#181`). Compared with `docs/ecosystem-audit-report-2026-12-10T15-28-42Z.md`. HAC was measured at
`origin/main` `48138c586` (`#789`), Coherence at `4e0ee51f8` (`#181`), with
`--baseline todo/ecosystem-baseline-hac.json`. The harness was measured at `HEAD` `2192cb188` in a second run
(`--repo <harness root> --ref HEAD`) and merged in here by hand. Window: 15:28:42Z to 23:13:09Z (7.7 h).

| #   | Aspect                        | HAC (vs 15:28) | COH (vs 15:28) | Harness (vs 15:28) | Beans                                        |
| --- | ----------------------------- | -------------- | -------------- | ------------------ | -------------------------------------------- |
| 1   | Architecture & boundaries     | 8.9 (=)        | **9.6** (=)    | 9.3 (=)            | HAC 0531, 0537                               |
| 2   | Modularity & sizing           | 9.3 (=)        | **9.5** (=)    | 7.8 (-0.1)         | HAC 0713, 0537 (13 stale); COH 6 stale; 0912 |
| 3   | Complexity & control flow     | **9.5** (=)    | **9.6** (=)    | 6.9 (-0.1)         | harness 0887 (`run_flow` CC 69), 0912        |
| 4   | Clean code & idiomatic Python | 9.4 (+0.1)     | **9.6** (+0.1) | 8.9 (+0.1)         | 0933 (ty)                                    |
| 5   | Self-documenting code         | **9.8** (=)    | **9.6** (=)    | **9.5** (=)        | -                                            |
| 6   | Extensibility & seams         | 9.0 (=)        | **9.6** (=)    | 7.7 (=)            | HAC 0794                                     |
| 7   | Verification & determinism    | **9.5** (=)    | **9.5** (=)    | 9.0 (+0.1)         | 0759                                         |
| 8   | Resilience & failure modes    | **9.6** (=)    | **9.6** (=)    | 8.4 (+0.1)         | **0936**, 0930                               |
| 9   | Security & guardrails         | **9.6** (=)    | **9.7** (=)    | 8.6 (+0.1)         | 0931                                         |
| 10  | Observability & knowledge     | 8.6 (=)        | 8.0 (=)        | 7.0 (=)            | 0636 (1,329 / 345)                           |
| 11  | Self-improvement efficacy     | 9.3 (=)        | 9.4 (=)        | 7.1 (=)            | 0931, 0934                                   |
| 12  | Loop efficiency & economics   | 7.1 (-0.1)     | 8.1 (-0.1)     | 4.9 (-0.2)         | **0935**, 0883, **0886**                     |
|     | **Mean (12 aspects)**         | **9.13** (=)   | **9.32** (=)   | **7.93** (=)       | At 9.5+: HAC 3, 5, 7, 8, 9; COH 1-9          |

Score changes:

- **HAC 4 +0.1:** mypy baseline at 0 (`#787`). **COH 4 +0.1:** strict mypy sweep finished (`#180`, `#181`) and `#178`
  removed the re-export facades (source LOC 14,561 to 14,028).
- **HAC 12 -0.1:** idle slots 88% in the window (bean 0886) and two GitHub 5xx halts outweigh the gains (0 base-CI
  halts, Stage 4 CI wait down from 0.64 to 0.39 slot-hours per hour, queue median 81.4 to 69.6 min). **COH 12 -0.1:**
  two capacity-ejected PRs sat out of the queue 6.5 h; window EV per slot-hour -0.47 (bean 0909 scale).
- **Harness 4 +0.1:** ty 1.4.0 gates beside mypy (`3295da7`) with a pin check (`8a5f952`); the audit still reports
  `typecheckers=[mypy]` because it does not detect ty (bean 0933). **Harness 8 +0.1:** gh retry in post-flow verify
  (`4f0ef32`). **Harness 9 +0.1:** reserved-path refusal (`20575c1`, bean 0929 delivered) and moved-name references
  (`f5b1f87`). **Harness 7 +0.1:** tests 826 to 869. **Harness 2 -0.1, 3 -0.1:** 120 files / 21,334 LOC (+5 / +568),
  shallow wrappers 95 to 100, `run_flow` CC 66 to 69, `noqa` 88 to 91. **Harness 12 -0.2:** idle 88%.

## Harness signals (`holon-agentic-coder-ref-metadata@2192cb188`, `HEAD`)

- Size: 120 source files / 21,334 LOC; 1 file over 350 lines. Tests: 65 files / 14,608 LOC / 869 tests, 0 over 900
  lines.
- Return typing 100.0%, mypy and ty gate (audit detects mypy only); max CC 69, nesting 5, 91 `noqa`. 0 cycles; 100
  shallow wrappers. Bare / broad / silent except 0 / 8 / 0; docstrings / `# why:` / prose 0 / 56 / 0. 0 unpinned actions
  and `FROM`; 0 reverts in 50 commits; 5 hot files. 43 harness commits in the window.
- Coordinator ledger: 209 rows, +2 since the last audit (CF-0207, CF-0208); none for the idle gaps below.

## Slice Economics (per attempt; window from 15:28:42Z)

| Signal                                                | HAC                                    | COH                                  |
| ----------------------------------------------------- | -------------------------------------- | ------------------------------------ |
| Flows / merged / attempts (all time)                  | 207 / 178 / 319                        | 60 / 58 / 74                         |
| `risk_adjusted_ev_per_slot_hour` (normalised)         | 35.5 (0.62); was 35.1                  | 2.97 (1.75); was 3.02                |
| EV per slot-hour: small / medium / large              | 41.3 / 31.8 / 33.8                     | 3.89 / -0.32 / -0.30                 |
| Window merges: actual EV / their slot-hours (by hand) | 355.9 / 12.45 h = 28.6 (was 26.0)      | -0.81 / 1.74 h = -0.47 (was -0.18)   |
| Halt rate, all time (wrapper / ledger parts)          | 0.380 (0.322 / 0.154)                  | 0.283 (0.183 / 0.117)                |
| Halts, window (finished attempts)                     | 4 / 10 (2 GitHub 5xx, 2 scope waiver)  | 0 / 1                                |
| Resume / re-cut rate (all time)                       | 0.365 / 0.044                          | 0.30 / 0.052                         |
| Merge-queue wait, window median from first add        | 69.6 min (n=6, longest 72.1)           | 447.8 min (n=3; 8 min from last add) |
| Maintainer ready-to-queue, window median              | 375.5 min (one batch at 21:55Z)        | 57.3 min                             |
| Review iterations, window median (flow logs)          | 2.5                                    | 1.0                                  |
| Stage 4 CI wait, window: total (macOS / other), waits | 3.06 h (2.67 / 0.19; 0.20 unattr.), 22 | 0 h, 1                               |
| Calibration error median (Aspect 11): s / m / l       | 3.41 / 2.64 / 4.16                     | 0.50 / 0.88 / 0.35                   |
| Entropy-risk correlation                              | 0.08                                   | 0.25                                 |

Reading:

- HAC PR-head macOS wait ends with `#785` (merged 23:04Z); the 2.67 h are its last window. Coherence has had no PR-head
  macOS wait since `#179`.
- `slice_merge_queue_wait_median_all` (0.3 min) is dominated by PRs from before macOS moved into the queue; the median
  over the last 100 HAC merged PRs is 9.1 min (p75 24.2).
- Step timing in the window (count / median / longest): pre-flight 11 / 23 s / 54 s (base CI 11 / 11 s / 13 s, was 68 s;
  reserved paths 9 / 0 s; overlap 9 / 8 s); Stage 1 9 / 17 s; Stage 2 7 / 209 s / 312 s; Stage 3 6 / 836 s / 1,003 s;
  Stage 4 approved 8 / 1,885 s / 7,808 s, failed 3 / 2,050 s / 6,480 s; Stage 5 8 / 203 s / 924 s; verify 8 / 4 s.
- Idle slots: 7.18 of 61.9 slot-hours busy (88% idle), at most 3 live flows, none live 16:34-16:50Z, 20:02-22:09Z and
  22:19-23:07Z (bean 0886).

## Merge-queue baseline for bean 0935 (HAC after `#785`)

Ruleset: ALLGREEN, `max_entries_to_build` 5, `max_entries_to_merge` 10, `check_response_timeout_minutes` 60.

| Time (Z) | Event                                                                                                                |
| -------- | -------------------------------------------------------------------------------------------------------------------- |
| 21:55:26 | 11 PRs added (`#782`-`#792`); groups for `#782`, `#783`, `#785`, `#786`, `#787` build                                |
| 22:21:32 | Head `#782` ejected: `build (macos-latest)` cancelled with no runner after 26 min; its unit macOS shards never start |
| 22:21    | The 4 groups behind it are discarded and rebuilt (about 26 min of build lost)                                        |
| 22:40    | `#782` re-added by hand                                                                                              |
| 23:04    | `#783`, `#785`-`#788` merge; `#789` at 23:07; `#790`-`#792` still building at 23:16                                  |

- merge_group unit macOS shard queue time: median 15.9 min, longest 41.4 min (26 shards started); ubuntu under 2 min.
  Run time: macOS unit 7-9 min, ubuntu unit 4-7 min.
- About 45 macOS jobs (15 group builds x 3 macOS legs) for 6 merges. The queue head starved while later groups got macOS
  runners: runner assignment is not FIFO, so head-only macOS (0935) also removes the head's starvation.
- Expected with 0935 and HEADGREEN: 3 macOS jobs per build window; critical path about 15-20 min against 69.6.
- Coherence: `#178` and `#180` (capacity-ejected at 15:05Z and 15:24Z) waited about 6.5 h until re-added at 21:54Z, then
  merged in 8 and 3 min; `#181` took 26 min.

## Halts since 15:28Z and the new gates

| Flow (bean)                        | Halt and cause                                                                                                                          | Cost                                    | Prevented by the new gates?                                                                                                                                                                                |
| ---------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| hac-split-preflight (0746 v1)      | Stage 4 budget (4) exhausted at 17:48Z on an out-of-scope test reference to a moved name; A6 waiver false (CF-0207); no PR ever created | 0.98 slot-h + v2 re-cut 2.05 slot-h     | Partly. Replayed through the current `launch_readiness` (`f5b1f87`) it prints a "waived references" warning, not a refusal (bean 0931 extended). The missing PR is a separate engine bug (bean 0936, new). |
| hac-model-registry-current (0926)  | Stage 4 consensus post HTTP 504 at 15:50Z after 108 min of review                                                                       | 0.58 slot-h resume                      | Only once HAC `#791` (gh 5xx retry, bean 0930) merges; it is in the queue. No harness gate covers it.                                                                                                      |
| hac-intent-rerun-single-row (0916) | Approved flow marked incomplete at 15:48Z: wrapper verify could not read the PR #782 diff (503)                                         | a hand verify; then queue-head ejection | Yes: harness `4f0ef32` (17:13Z) retries transient gh failures in verify.                                                                                                                                   |
| hac-ty-beside-mypy (0933)          | Refused at the driver's pre-flight: stale prototype (CF-0208)                                                                           | about 30 s, a re-cut                    | Yes: the prototype gate refused it before any stage ran; the coordinator now passes the prototype too.                                                                                                     |

Base-CI merge-queue-green (`248b116`, HAC `#789`): 0 base-CI halts in 11 pre-flights (median 11 s, was 68 s). Reserved
paths (`20575c1`): 9 checks, 0 refusals, 0 reserved-path incidents.

## Compatibility check (`launch_readiness_compatibility.py`) on drafted intents

Run over all 385 `todo/intent-*.json`: 9 trigger, 7 refused, all drafted before the principle (`80e9410`, 22:32Z).

- False positives: 0820 ("Add a measured tool call count": "tool" as a modifier); 0748 (the goal itself states "default
  None, so positional construction keeps working", but statements are read only from assumptions and constraints). 0714
  (x2) and 0831 add optional fields and are refused only for a missing retirement sentence.
- False negatives since the principle: `intent-0933-hac-ty-beside-mypy` (pins ty, adds a task and a workflow step,
  states no compatibility or retirement condition, passes) and `intent-0935-hac-macos-group-head-only` ("New
  scripts/merge_queue_head.py" is excluded by the lookahead; CI gate scripts do not match `check_*.py`).
- The two intents that did trigger (0933 Coherence, 0922 Coherence t2) pass with statements.
- Bean 0934 (extended): detect introductions from the scope and prototype diff, read statements from the goal too, and
  replay these 6 intents in a test before the check moves into the wrapper pre-flight.

## ty adoption

Harness: done (ty 1.4.0 beside mypy in pre-commit and CI, pin check across repos). Coherence: intent drafted 22:32Z, not
launched. HAC: first launch refused at the driver's pre-flight (stale prototype, CF-0208); re-cut drafted 23:13Z (27
files, 492 diagnostics) and launched at 23:15:05Z, after this snapshot, with no compatibility or retirement statement
(bean 0934). The audit does not detect ty as a type checker (bean 0933 extended).

## Findings of this audit (ranked by value)

1. **Merge-queue macOS baseline (bean 0935, extended).** 69.6 min HAC queue median; one capacity ejection of the queue
   head discarded 4 group builds; about 7.5 macOS jobs per merge. HAC home: each repo's CI workflows and main ruleset.
2. **Idle slots 88% (bean 0886, extended).** Up from 35%; 2 h 7 min with no live flow and no coordinator-ledger row. HAC
   home: `holon status`.
3. **Stage 4 reviews with no PR (bean 0936, new, high).** `create_or_update_pr` failures are swallowed; 0746 v1 ran 4
   review iterations on a branch with no PR. HAC home: `flow/review/loop_iteration.py`.
4. **Moved-name waiver still waives (bean 0931, extended).** The 0746 v1 replay is a warning, not a refusal. HAC home:
   `holon intent-check --prototype`.
5. **Compatibility check precision (bean 0934, extended).** 2 false negatives in 4 intents since the principle,
   including the ty intent it was written for. HAC home: `holon intent-check`.
6. **Capacity ejections and re-queue wait (bean 0883, extended).** Coherence PRs out of the queue 6.5 h after an
   ejection. HAC home: CI workflows.
7. **ty not detected by the audit (bean 0933, extended).**

Examined and found in order: 0 reverts in 50 commits in every target; no new import cycle; HAC max CC 15 and nesting 4
held; Coherence source shrank 533 lines with no new budget overrides; every window flow except 0746 v1 logged its PR
create; review iterations 1 on 5 of 6 HAC window merges; 0 base-CI and 0 reserved-path halts.

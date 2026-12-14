# Ecosystem Audit Report (2026-12-13T13:37:52Z)

- **Target**: `9.5+ / 10` per aspect (**advisory only**; latch first, no hard fail yet)
- **Repositories audited**: 3

## Snapshot Metrics

| Metric                                                    |                  holon-agentic-coder |                     holon-coherence | holon-agentic-coder-ref-metadata |
| --------------------------------------------------------- | -----------------------------------: | ----------------------------------: | -------------------------------: |
| Commit                                                    |          `ea2e94202` (`origin/main`) |         `d568ad7d9` (`origin/main`) |      `7f3578e99` (`origin/main`) |
| Source files / LOC                                        |                         539 / 77,358 |                        120 / 13,887 |                     120 / 21,357 |
| Return-typed %                                            |                               100.0% |                              100.0% |                           100.0% |
| Files >200L / >350L / >400L                               |                          128 / 9 / 9 |                          13 / 0 / 0 |                       43 / 1 / 1 |
| Max CC / Max nesting                                      |                               15 / 4 |                              14 / 4 |                           69 / 5 |
| Import cycles                                             |                                    1 |                                   0 |                                0 |
| Shallow wrappers (audit AST)                              |                           106 (2.2%) |                           43 (4.8%) |                       100 (7.2%) |
| Shallow wrappers (target ratchet script: count/functions) |                     111/4795 (2.31%) |                        NOT_MEASURED |                     NOT_MEASURED |
| Bare / broad / silent except                              |                          0 / 144 / 0 |                           0 / 5 / 0 |                        0 / 9 / 0 |
| Docstrings / `# why:` / prose                             |                         9 / 1060 / 3 |                          0 / 46 / 0 |                       0 / 61 / 0 |
| Tests (`test_*` / LOC / unittest)                         |                  7,548 / 165,060 / 0 |                  1,574 / 30,650 / 0 |                 874 / 14,681 / 0 |
| Budgets (over / orphaned / stale)                         |                           0 / 1 / 14 |                           0 / 0 / 6 |                     NOT_MEASURED |
| Pending fragments (files / rows)                          |                         1359 / 13796 |                          351 / 3036 |                     NOT_MEASURED |
| Held-out pass@1                                           |             0.836735 (41/49), open 8 |            0.907407 (49/54), open 5 |                     NOT_MEASURED |
| Tool-call failure rate (measured/total executions)        | 0.0 (0/525 calls, 10/675 executions) | 0.0 (0/152 calls, 6/147 executions) |                     NOT_MEASURED |
| Reverts in window                                         |                                 0/50 |                                0/50 |                             0/50 |

## Baseline Latch Comparison

- **Improved**: 11 | **Unchanged**: 4 | **Regressed**: 1 | **Skipped (`NOT_MEASURED`)**: 2
- Regression `holon-agentic-coder` `agent_loop.knowledge.pending_fragment_files`: 423 -> 1359 (delta 936.0)

## Held-out pass@1 per Audit

| Audit (UTC)          | Repo                             |       pass@1 | Passed / Total | Plot (0 to 1)          |
| -------------------- | -------------------------------- | -----------: | -------------: | ---------------------- |
| 2026-12-03T11:33:16Z | holon-agentic-coder              | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-03T13:29:15Z | holon-agentic-coder              | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-03T21:21:08Z | holon-agentic-coder              | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-03T21:57:34Z | holon-agentic-coder              | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-03T23:02:23Z | holon-agentic-coder              | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-04T02:43:59Z | holon-agentic-coder              | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-04T05:21:05Z | holon-coherence                  | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-04T05:21:14Z | holon-agentic-coder              |        1.000 |            8/8 | `####################` |
| 2026-12-05T09:55:16Z | holon-coherence                  | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-05T09:55:19Z | holon-agentic-coder              |        1.000 |            8/8 | `####################` |
| 2026-12-05T09:56:38Z | holon-agentic-coder              |        1.000 |            8/8 | `####################` |
| 2026-12-05T09:58:06Z | holon-agentic-coder              |        1.000 |            8/8 | `####################` |
| 2026-12-05T10:00:01Z | holon-agentic-coder              |        1.000 |            8/8 | `####################` |
| 2026-12-05T10:01:26Z | holon-agentic-coder              |        0.952 |          40/42 | `###################.` |
| 2026-12-05T11:47:51Z | holon-coherence                  | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-05T11:47:54Z | holon-agentic-coder              |        0.952 |          40/42 | `###################.` |
| 2026-12-05T12:35:31Z | holon-coherence                  | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-05T12:35:35Z | holon-agentic-coder              |        0.952 |          40/42 | `###################.` |
| 2026-12-05T14:54:30Z | holon-coherence                  |        0.857 |          30/35 | `#################...` |
| 2026-12-05T14:54:37Z | holon-agentic-coder              |        0.816 |          40/49 | `################....` |
| 2026-12-06T13:42:54Z | holon-agentic-coder              |        0.816 |          40/49 | `################....` |
| 2026-12-06T13:42:54Z | holon-coherence                  |        0.857 |          30/35 | `#################...` |
| 2026-12-06T13:42:54Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-06T21:09:56Z | holon-agentic-coder              |        0.816 |          40/49 | `################....` |
| 2026-12-06T21:09:56Z | holon-coherence                  |        0.857 |          30/35 | `#################...` |
| 2026-12-06T21:09:56Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-06T21:38:10Z | holon-agentic-coder              |        0.816 |          40/49 | `################....` |
| 2026-12-06T21:38:10Z | holon-coherence                  |        0.857 |          30/35 | `#################...` |
| 2026-12-06T21:38:10Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-06T23:29:16Z | holon-agentic-coder              |        0.816 |          40/49 | `################....` |
| 2026-12-06T23:29:16Z | holon-coherence                  |        0.857 |          30/35 | `#################...` |
| 2026-12-06T23:29:16Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T00:14:33Z | holon-agentic-coder              |        0.816 |          40/49 | `################....` |
| 2026-12-07T00:14:33Z | holon-coherence                  |        1.000 |          35/35 | `####################` |
| 2026-12-07T00:14:33Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T01:48:29Z | holon-agentic-coder              |        0.816 |          40/49 | `################....` |
| 2026-12-07T01:48:29Z | holon-coherence                  |        1.000 |          35/35 | `####################` |
| 2026-12-07T01:48:29Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T02:34:54Z | holon-agentic-coder              |        0.816 |          40/49 | `################....` |
| 2026-12-07T02:34:54Z | holon-coherence                  |        1.000 |          35/35 | `####################` |
| 2026-12-07T02:34:54Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T03:02:05Z | holon-agentic-coder              |        0.816 |          40/49 | `################....` |
| 2026-12-07T03:02:05Z | holon-coherence                  |        1.000 |          35/35 | `####################` |
| 2026-12-07T03:02:05Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T07:21:49Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-07T07:21:49Z | holon-coherence                  |        1.000 |          35/35 | `####################` |
| 2026-12-07T07:21:49Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T10:54:44Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-07T10:54:44Z | holon-coherence                  |        1.000 |          35/35 | `####################` |
| 2026-12-07T10:54:44Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T11:55:38Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-07T11:55:38Z | holon-coherence                  |        1.000 |          35/35 | `####################` |
| 2026-12-07T11:55:38Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T15:57:19Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-07T15:57:19Z | holon-coherence                  |        1.000 |          35/35 | `####################` |
| 2026-12-07T15:57:19Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-07T20:51:56Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-07T20:51:56Z | holon-coherence                  |        1.000 |          35/35 | `####################` |
| 2026-12-07T20:51:56Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-08T10:09:48Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-08T10:09:48Z | holon-coherence                  |        1.000 |          35/35 | `####################` |
| 2026-12-08T10:09:48Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-08T11:41:43Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-08T11:41:43Z | holon-coherence                  |        0.976 |          40/41 | `####################` |
| 2026-12-08T11:41:43Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-08T12:40:49Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-08T12:40:49Z | holon-coherence                  |        1.000 |          41/41 | `####################` |
| 2026-12-08T12:40:49Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-08T22:10:34Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-08T22:10:34Z | holon-coherence                  |        0.837 |          41/49 | `#################...` |
| 2026-12-08T22:10:34Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-09T03:41:32Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-09T03:41:32Z | holon-coherence                  |        0.898 |          44/49 | `##################..` |
| 2026-12-09T03:41:32Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-09T11:01:04Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-09T11:01:04Z | holon-coherence                  |        0.898 |          44/49 | `##################..` |
| 2026-12-09T11:01:04Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-09T11:58:40Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-09T11:58:40Z | holon-coherence                  |        0.898 |          44/49 | `##################..` |
| 2026-12-09T11:58:40Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-09T12:42:32Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-09T12:42:32Z | holon-coherence                  |        0.898 |          44/49 | `##################..` |
| 2026-12-09T12:42:32Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-09T14:37:43Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-09T14:37:43Z | holon-coherence                  |        0.898 |          44/49 | `##################..` |
| 2026-12-09T14:37:43Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-09T21:53:21Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-09T21:53:21Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-09T21:53:21Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-10T00:27:27Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-10T00:27:27Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-10T02:23:24Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-10T02:23:24Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-10T02:23:24Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-10T04:08:38Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-10T04:08:38Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-10T07:06:42Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-10T07:06:42Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-10T12:06:21Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-10T12:06:21Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-10T15:28:42Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-10T15:28:42Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-10T23:13:09Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-10T23:13:09Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-12T14:03:06Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-12T14:03:06Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-12T14:03:06Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-13T13:37:52Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-13T13:37:52Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-13T13:37:52Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |

## 12-Aspect Signals: `holon-agentic-coder`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | Target                        |
| ---------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=1, hubs=10, unimported=1                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=539 (77358L), >200=128, >350=9, over=0, orphaned=1, stale=14, wrappers=106, ratchet_wrappers=111/4795 (2.31%)                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=15, max_nesting=4, noqa=22                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[mypy], env_reads=37, sys_exit=62                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=9, why=1060, other_prose=3                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=620 (165060L, 7548 tests), unittest=0, >900L=0; flakiness=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=144, silent_pass=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=5, skip_review_mentions=0, touch_precision=0.955                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, pending=1359f/13796r, kb=623, wisdom=7                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=5, cals=711, ev_err_med=10.78, bug_drag=23, size_cal_err(s/m/l)=3.41/2.375/4.155, entropy_risk_corr=0.083, pass@1=0.836735 (41/49)                                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=1038.45s, tokens_med=583323.5 (178/711, 25.0%), diff_med=408.5; tool_fail_rate=0.0 (0/525 calls, 10/675 executions); ev_per_slot_h=35.884 (s/m/l=41.248/33.383/33.817; normalised 0.63) over 335 attempts, halt=0.397 (s/m/l=0.337/0.2/0.0), resume=0.379, recut=0.045, review_iters(logs)=1.0 (window 3.0; consensus_posted 1.0), queue_min(window)=9.5 (n=2, longest 9.8; all 0.3), ready_to_queue_min(window)=583.6 (all 49.7), s4_ci_wait_h(window)=0.16 (macOS 0.0, other 0.16, unattributed 0.0; macOS share 0.0 over 5 waits); compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `patch_to_verdict_latency_seconds`: NOT_MEASURED: CI check timestamps require GitHub API logs outside local git
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `test_flakiness_rate`: NOT_MEASURED: read-only audit does not execute multi-seed test suites

## 12-Aspect Signals: `holon-coherence`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | Target                        |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=10, unimported=2                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=120 (13887L), >200=13, >350=0, over=0, orphaned=0, stale=6, wrappers=43, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=14, max_nesting=4, noqa=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[mypy], env_reads=6, sys_exit=11                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=46, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=118 (30650L, 1574 tests), unittest=0, >900L=0; flakiness=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=5, silent_pass=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=7, skip_review_mentions=0, touch_precision=0.991                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=16, pending=351f/3036r, kb=96, wisdom=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=142, ev_err_med=0.54, bug_drag=0, size_cal_err(s/m/l)=0.503/0.879/0.266, entropy_risk_corr=0.262, pass@1=0.907407 (49/54)                                                                                                                                                                                                                                                                                                                                                                                                                                   | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=241.9s, tokens_med=435575.5 (42/142, 29.6%), diff_med=312.0; tool_fail_rate=0.0 (0/152 calls, 6/147 executions); ev_per_slot_h=2.746 (s/m/l=3.844/-0.319/-0.399; normalised 1.659) over 83 attempts, halt=0.308 (s/m/l=0.231/0.5/0.5), resume=0.323, recut=0.05, review_iters(logs)=1.0 (window NOT_MEASURED; consensus_posted 1.0), queue_min(window)=NOT_MEASURED (n=0, longest NOT_MEASURED; all 0.3), ready_to_queue_min(window)=NOT_MEASURED (all 15.5), s4_ci_wait_h(window)=0.0 (macOS 0.0, other 0.0, unattributed 0.0; macOS share 0.0 over 1 waits); compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `patch_to_verdict_latency_seconds`: NOT_MEASURED: CI check timestamps require GitHub API logs outside local git
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `slice_merge_queue_wait_median`: NOT_MEASURED: no merged flow PR of this repository in the audit window carries the
  event
- `slice_ready_to_queue_median`: NOT_MEASURED: no merged flow PR of this repository in the audit window carries the
  event
- `slice_review_iterations_window_median`: NOT_MEASURED: no merged flow PR of this repository in the audit window
  carries the event
- `target_shallow_wrapper_ratchet`: NOT_MEASURED: scripts/check_shallow_wrappers.py not present in repository
- `test_flakiness_rate`: NOT_MEASURED: read-only audit does not execute multi-seed test suites

## 12-Aspect Signals: `holon-agentic-coder-ref-metadata`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | Target                        |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=0, unimported=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=120 (21357L), >200=43, >350=1, budgets=NOT_MEASURED, wrappers=100, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=69, max_nesting=5, noqa=92                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[mypy], env_reads=10, sys_exit=63                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=61, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=65 (14681L, 874 tests), unittest=0, >900L=0; flakiness=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=9, silent_pass=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=6, skip_review_mentions=0, touch_precision=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | knowledge=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=NOT_MEASURED, size_cal_err(s/m/l)=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED, entropy_risk_corr=NOT_MEASURED, pass@1=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | tokens=NOT_MEASURED, dur=NOT_MEASURED; tool_fail_rate=NOT_MEASURED; ev_per_slot_h=NOT_MEASURED (s/m/l=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED; normalised NOT_MEASURED) over 0 attempts, halt=NOT_MEASURED (s/m/l=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED), resume=NOT_MEASURED, recut=NOT_MEASURED, review_iters(logs)=NOT_MEASURED (window NOT_MEASURED; consensus_posted NOT_MEASURED), queue_min(window)=NOT_MEASURED (n=NOT_MEASURED, longest NOT_MEASURED; all NOT_MEASURED), ready_to_queue_min(window)=NOT_MEASURED (all NOT_MEASURED), s4_ci_wait_h(window)=NOT_MEASURED; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `consensus_reviews_posted_median`: NOT_MEASURED: the gh PR timeline could not be read (gh missing, offline or refused)
- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `entropy_risk_correlation`: NOT_MEASURED: fewer than 3 calibrated flows or constant entropy or risk
- `held_out_pass_at_1`: NOT_MEASURED: no benchmark entrypoint (src/<pkg>/benchmark/**main**.py in a pyproject project)
- `patch_to_verdict_latency_seconds`: NOT_MEASURED: CI check timestamps require GitHub API logs outside local git
- `risk_adjusted_ev_per_slot_hour`: NOT_MEASURED: no flow attempt for this repository carries times
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `slice_merge_queue_wait_median`: NOT_MEASURED: the gh PR timeline could not be read (gh missing, offline or refused)
- `slice_merge_queue_wait_median_all`: NOT_MEASURED: the gh PR timeline could not be read (gh missing, offline or
  refused)
- `slice_ready_to_queue_median`: NOT_MEASURED: the gh PR timeline could not be read (gh missing, offline or refused)
- `slice_ready_to_queue_median_all`: NOT_MEASURED: the gh PR timeline could not be read (gh missing, offline or refused)
- `slice_recut_rate`: NOT_MEASURED: the gh PR timeline could not be read (gh missing, offline or refused)
- `slice_review_iterations_median`: NOT_MEASURED: no merged flow's log records a '[Review Loop] Starting review
  iteration'
- `slice_review_iterations_window_median`: NOT_MEASURED: the gh PR timeline could not be read (gh missing, offline or
  refused)
- `stage4_ci_wait_macos_share`: NOT_MEASURED: no CI wait line in the window names its slowest check
- `stage4_ci_wait_slot_hours`: NOT_MEASURED: no '[Review Loop] CI wait settled after' line in this repository's flow
  logs in the window
- `target_shallow_wrapper_ratchet`: NOT_MEASURED: scripts/check_shallow_wrappers.py not present in repository
- `test_flakiness_rate`: NOT_MEASURED: read-only audit does not execute multi-seed test suites
- `tokens_per_verified_merge`: NOT_MEASURED: calibration/execution rows contain tokens=null or no holon-knowledge
  ledgers
- `tool_call_failure_rate`: NOT_MEASURED: per-turn tool telemetry not present in checked-in repo ledgers (0/0 execution
  summary rows carry tool_call_count)

## Three-Target Scorecard (HAC, Coherence, harness)

Audit trigger: session start (`2026-12-13` UTC). Covers `11` PRs merged since the `2026-12-10T23:21:52Z` audit entry
(HAC `#790`–`#795`, `#798`–`#800`; Coherence `#182`, `#183`), plus
`todo/ecosystem-audit-report-2026-12-12T14-03-06Z.json` (earlier untracked snapshot at `HAC 16b391166`, `COH d568ad7d9`,
`harness 2becac56b`). Measured at `HAC ea2e94202` (`#800`), `COH d568ad7d9` (`#183`), and `harness 7f3578e99`
(`origin/main` == `HEAD`), compared against `docs/ecosystem-audit-report-2026-12-10T23-13-09Z.md`
(`--baseline todo/ecosystem-baseline-hac.json`).

| #   | Aspect                        | HAC (vs 12-10 23:13) | COH (vs 12-10 23:13) | Harness (vs 12-10 23:13) | Open Beans                                                 |
| --- | ----------------------------- | -------------------- | -------------------- | ------------------------ | ---------------------------------------------------------- |
| 1   | Architecture & boundaries     | 8.9 (=)              | **9.5** (-0.1)       | 9.3 (=)                  | HAC `0531`, `0537`                                         |
| 2   | Modularity & sizing           | 9.4 (+0.1)           | **9.5** (=)          | 7.8 (=)                  | HAC `0713`, `0537` (14 stale), `0746`; COH 6 stale; `0894` |
| 3   | Complexity & control flow     | **9.5** (=)          | **9.6** (=)          | 6.9 (=)                  | harness `0894` (`run_flow` CC 69), `0912`                  |
| 4   | Clean code & idiomatic Python | **9.5** (+0.1)       | **9.6** (=)          | 8.9 (=)                  | `0933` (audit `ty` detection; COH PR `#185` open)          |
| 5   | Self-documenting code         | **9.8** (=)          | **9.6** (=)          | **9.5** (=)              | -                                                          |
| 6   | Extensibility & seams         | 9.0 (=)              | **9.6** (=)          | 7.7 (=)                  | HAC `0794`                                                 |
| 7   | Verification & determinism    | **9.5** (=)          | **9.5** (=)          | 9.0 (=)                  | `0759`                                                     |
| 8   | Resilience & failure modes    | **9.5** (-0.1)       | **9.6** (=)          | 8.3 (-0.1)               | **`0945`**, **`0944`**, `0941`, `0939`                     |
| 9   | Security & guardrails         | **9.5** (-0.1)       | **9.7** (=)          | 8.6 (=)                  | **`0944`** (`CF-0216`), `0931`                             |
| 10  | Observability & knowledge     | 8.6 (=)              | 8.0 (=)              | 7.0 (=)                  | `0636` (1,359 / 351), `0923` (`chrono_bad=16`)             |
| 11  | Self-improvement efficacy     | 9.3 (=)              | 9.4 (=)              | 7.1 (=)                  | `0931`, `0934`, `0887`                                     |
| 12  | Loop efficiency & economics   | 7.3 (+0.2)           | 8.2 (+0.1)           | 4.6 (-0.3)               | **`0943`**, `0886`, `0883`                                 |
|     | **Mean (12 aspects)**         | **9.15** (+0.02)     | **9.32** (=)         | **7.89** (-0.04)         | At 9.5+: HAC 3,4,5,7,8,9; COH 1–9                          |

Score changes vs `2026-12-10T23:13:09Z`:

- **HAC 2 +0.1, 4 +0.1:** `#792` split `preflight.py` (`>350L` `10 -> 9`, though stale overrides rose `13 -> 14`);
  `#793` landed `ty==1.4.0` blocking beside clean `mypy`.
- **HAC 8 -0.1, 9 -0.1:** `CF-0215` caused 3 Stage 4 halts on `0938` (`pi-agent / Qwen4-35B-A3B-oQ4e-mtp` timeout /
  model-not-found / malformed tool call); `CF-0216` exposed `attribution_check.py` missing `Co-authored-by: Holon ...`
  and defaulting non-blocking (`PR #184` poisoned); `CF-0213` (`0941`) hit Stage 1 exit 125 twice.
- **HAC 12 +0.2, COH 12 +0.1:** `0935` (`#794` / `#182` `macos-group-head-only`) cut HAC merge-queue wait from
  `69.6 min` (`#790` `81.6m`, `#791` `124.2m` with 1 ejection, `#792` `92.1m`) to **`9.8 min`** median across
  `#793`–`#795`, `#798`–`#800` (`0` ejections), and COH `#182`–`#183` to **`7.4 min`**.
- **COH 1 -0.1:** `unimported` went `0 -> 2` (`mitm_addon.py` CLI script + leftover `providers/translation.py` facade
  pinned under `BUDGET_OVERRIDE_PINNED` in `0922`).
- **Harness 8 -0.1, 12 -0.3:** `slot-keeper` died twice (`CF-0217` `gh` timeout, `CF-0218` queue schema mismatch -> ~18h
  x 2 slots idle), then blocked `0933` across 30 passes (`2026-12-13T11:38:47Z`–`13:35:41Z`, `live=0 cap=2`) on
  cross-repo COH PR `#185` while also launching already-merged `0928` (`545.6 s`) and `0933` (`693.7 s`).

## Timing Summary (since `2026-12-10T23:07:00Z`)

- **Flow steps (count / median / longest):** pre-flight `27 / 16.0s / 45.8s` (`base-ci` `9.3s`, `overlap` `2.8s`,
  `runner-image` `0.1s` / max `29.5s`); Stage 1 ok `20 / 15.8s / 50.8s`, failed `2 / 1.8s / 1.9s` (`exit 125`); Stage 2
  ok `19 / 218.0s / 792.2s`, failed `2 / 151.1s / 289.8s`; Stage 3 ok `11 / 915.4s / 2094.4s`, failed
  `7 / 128.8s / 438.7s`; Stage 4 approved `9 / 862.9s / 1759.7s`, failed `4 / 689.2s / 915.9s`; Stage 5 calibrate
  `9 / 170.0s / 224.2s`; CI wait `12 / 98.1s / 162.0s`; verify `9 / 3.8s / 4.3s`.
- **Runners:** `claude-opus-5-5` ok `5 / 1792.9s / 3066.8s`, failed `6 / 318.2s / 377.9s`;
  `pi-agent / Qwen4-35B-A3B-oQ4e-mtp` ok `4 / 2959.4s / 4288.6s`, failed `9 / 545.6s / 2026.6s`.
- **Merge queue & ready-to-queue (`gh api graphql`):** HAC pre-`#794` (`#790`–`#792`): queue `81.6 / 124.2 / 92.1 min`,
  ready-to-queue `113.8–259.6 min`; HAC post-`#794` (`#793`–`#795`, `#798`–`#800`): queue median **`9.8 min`**
  (`9.3–13.0 min`, `0` ejections), ready-to-queue median `46.4 min` (`#798` `1630.8m`, `#799` `1075.1m` weekend wait,
  `#793`–`#795` `0.6–2.5m`); COH (`#182`–`#183`): queue median **`7.4 min`** (`10.5m / 4.2m`), ready-to-queue
  `10.8 min`.
- **Not measured:** per-reviewer turn wall time breakdown on resumes, tool-call failure rate outside the `10/675` HAC
  (`6/147` COH) ledger coverage, and `context_compaction_loss`.

## Coordinator Failures Reviewed (`CF-0209`–`CF-0218`)

- Repeats / active systemic classes: `overlap-scheduling` (`CF-0209`, `CF-0214`, `CF-0217`, `CF-0218` + live cross-repo
  PR overlap bug), `readiness-check` (`CF-0213`), `intent-scope` (`CF-0210` — fixed by `#799`/`0938`), `verification`
  (`CF-0215`), `git-safety` (`CF-0216`), `brief` (`CF-0211`), `post-merge` (`CF-0212`).

## Findings Ranked by Value (Audit `2026-12-13T13:37:52Z`)

1. **`slot_keeper` cross-repo PR overlap & fulfilled/own-PR queue launches (bean `0943`, new, high; `0886` extended).**
   `fetch_open_pr_files()` merges both repos by PR number only and checks COH PRs against HAC intents (blocking `0933`
   on COH `#185` for 30 passes / ~4 slot-hours idle at `cap=2`), while unpruned queue entries re-launched already-merged
   `0928` (`545.6 s`), `0933` (`693.7 s`), and self-overlapping `0931` (`326.6 s`). HAC home: `launcher/admission` +
   `holon status` (`0887`).
2. **Stage 3 `attribution_check.py` misses `Co-authored-by: Holon ...` and defaults non-blocking (bean `0944`, new,
   high).** `CF-0216`: `0bcfca8` passed `pre_push.py` and poisoned COH PR `#184` (~70 min wasted across v2 + v3). Align
   `attribution_check.py` with `scripts/check_commit_trailers.py` and fail closed before push.
3. **Stage 4 `review_ensemble.py` halts the whole flow on single-reviewer transient errors (bean `0945`, new, high).**
   `CF-0215`: 3 Stage 4 halts on `0938` (~27 min wasted) + `2,026.6 s` on `coh-ty-beside-mypy-v2` from single-reviewer
   timeout / model-not-found / malformed tool call. Retry the single failed reviewer in place before failing the
   ensemble.
4. **Stage 1 `intent-creator` Docker exit 125 on macOS session mounts (bean `0941`, extended).** `CF-0213`: burned two
   launches (`0931`, `0936`) on `2026-12-12T12:15:24Z`.
5. **Audit `ty` detector & `0933` completion state (bean `0933`, extended).** `ecosystem_audit.py` still reports
   `typecheckers=[mypy]` for HAC and harness; COH PR `#185` ready to merge.
6. **Pending ledger fragments regression (bean `0636`, extended).** HAC `1,359` files / `13,796` rows (vs baseline
   `423`); COH `351` files / `3,036` rows.
7. **HAC stale budget overrides (bean `0537`, extended).** Rose `13 -> 14` after `#792` shrank `preflight.py`.
8. **Harness `run_holon_flow.py` modularity/complexity (bean `0894`, `0887`).** `1,431` LOC, `CC=69`, `nesting=5`,
   `noqa=92`.

Examined and found in order: `0/50` reverts across all three targets; `100.0%` return typing across all three; `0` bare
excepts and `0` silent `pass`; `0` unpinned GitHub Actions or Docker `FROM`; `0` unittest imports and `0` test files
over 900L; `tool_call_failure_rate` `0.0`; `0935` (`#794` / `#182`) cut HAC merge-queue wait from `69.6 min` to
`9.8 min` (`0` ejections) and COH to `7.4 min`.

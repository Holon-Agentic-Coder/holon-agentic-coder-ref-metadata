# Ecosystem Audit Report (2026-12-10T15:28:42Z)

- **Target**: `9.5+ / 10` per aspect (**advisory only**; latch first, no hard fail yet)
- **Repositories audited**: 2

## Snapshot Metrics

| Metric                                                    |                  holon-agentic-coder |                     holon-coherence |
| --------------------------------------------------------- | -----------------------------------: | ----------------------------------: |
| Commit                                                    |          `884764995` (`origin/main`) |         `e25149d7c` (`origin/main`) |
| Source files / LOC                                        |                         527 / 75,851 |                        121 / 14,561 |
| Return-typed %                                            |                               100.0% |                              100.0% |
| Files >200L / >350L / >400L                               |                        126 / 10 / 10 |                          14 / 0 / 0 |
| Max CC / Max nesting                                      |                               15 / 4 |                              14 / 4 |
| Import cycles                                             |                                    1 |                                   0 |
| Shallow wrappers (audit AST)                              |                           103 (2.2%) |                           43 (4.9%) |
| Shallow wrappers (target ratchet script: count/functions) |                     108/4679 (2.31%) |                        NOT_MEASURED |
| Bare / broad / silent except                              |                          0 / 143 / 0 |                           0 / 5 / 0 |
| Docstrings / `# why:` / prose                             |                         9 / 1040 / 3 |                          0 / 46 / 0 |
| Tests (`test_*` / LOC / unittest)                         |                  7,382 / 162,143 / 0 |                  1,547 / 30,105 / 0 |
| Budgets (over / orphaned / stale)                         |                           0 / 1 / 13 |                           0 / 0 / 5 |
| Pending fragments (files / rows)                          |                         1311 / 13408 |                          336 / 2943 |
| Held-out pass@1                                           |             0.836735 (41/49), open 8 |            0.907407 (49/54), open 5 |
| Tool-call failure rate (measured/total executions)        | 0.0 (0/525 calls, 10/659 executions) | 0.0 (0/152 calls, 6/142 executions) |
| Reverts in window                                         |                                 0/50 |                                0/50 |

## Baseline Latch Comparison

- **Improved**: 11 | **Unchanged**: 4 | **Regressed**: 1 | **Skipped (`NOT_MEASURED`)**: 2
- Regression `holon-agentic-coder` `agent_loop.knowledge.pending_fragment_files`: 423 -> 1311 (delta 888.0)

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

## 12-Aspect Signals: `holon-agentic-coder`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | Target                        |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=1, hubs=10, unimported=1                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=527 (75851L), >200=126, >350=10, over=0, orphaned=1, stale=13, wrappers=103, ratchet_wrappers=108/4679 (2.31%)                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=15, max_nesting=4, noqa=22                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[mypy], env_reads=37, sys_exit=61                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=9, why=1040, other_prose=3                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=608 (162143L, 7382 tests), unittest=0, >900L=0; flakiness=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=143, silent_pass=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=2, skip_review_mentions=0, touch_precision=0.954                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, pending=1311f/13408r, kb=617, wisdom=7                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=0, cals=695, ev_err_med=10.935, bug_drag=23, size_cal_err(s/m/l)=3.383/2.375/4.155, entropy_risk_corr=0.084, pass@1=0.836735 (41/49)                                                                                                                                                                                                                                                                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=1048.75s, tokens_med=489085.0 (165/695, 23.7%), diff_med=414.5; tool_fail_rate=0.0 (0/525 calls, 10/659 executions); ev_per_slot_h=35.107 (s/m/l=42.085/30.978/33.817; normalised 0.612) over 311 attempts, halt=0.381 (s/m/l=0.331/0.154/0.0), resume=0.366, recut=0.045, review_iters(logs)=1.0 (window 1.5; consensus_posted 1.0), queue_min(window)=81.4 (n=6, longest 156.7; all 0.3), ready_to_queue_min(window)=0.7 (all 24.6), s4_ci_wait_h(window)=2.16 (macOS 2.0, other 0.17, unattributed 0.0; macOS share 0.922 over 11 waits); compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `patch_to_verdict_latency_seconds`: NOT_MEASURED: CI check timestamps require GitHub API logs outside local git
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `test_flakiness_rate`: NOT_MEASURED: read-only audit does not execute multi-seed test suites

## 12-Aspect Signals: `holon-coherence`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | Target                        |
| ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=10, unimported=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=121 (14561L), >200=14, >350=0, over=0, orphaned=0, stale=5, wrappers=43, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=14, max_nesting=4, noqa=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[mypy], env_reads=5, sys_exit=11                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=46, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=116 (30105L, 1547 tests), unittest=0, >900L=0; flakiness=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=5, silent_pass=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=7, skip_review_mentions=0, touch_precision=0.991                                                                                                                                                                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=16, pending=336f/2943r, kb=95, wisdom=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=137, ev_err_med=0.54, bug_drag=0, size_cal_err(s/m/l)=0.503/1.017/0.193, entropy_risk_corr=0.248, pass@1=0.907407 (49/54)                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=246.1s, tokens_med=371760.0 (37/137, 27.0%), diff_med=311.0; tool_fail_rate=0.0 (0/152 calls, 6/142 executions); ev_per_slot_h=3.022 (s/m/l=3.927/-0.278/-0.253; normalised 1.696) over 72 attempts, halt=0.293 (s/m/l=0.24/0.667/0.5), resume=0.31, recut=0.055, review_iters(logs)=1.0 (window 2.0; consensus_posted 1.0), queue_min(window)=17.4 (n=5, longest 20.4; all 0.3), ready_to_queue_min(window)=2.3 (all 3.3), s4_ci_wait_h(window)=2.33 (macOS 2.28, other 0.05, unattributed 0.0; macOS share 0.981 over 9 waits); compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `patch_to_verdict_latency_seconds`: NOT_MEASURED: CI check timestamps require GitHub API logs outside local git
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `target_shallow_wrapper_ratchet`: NOT_MEASURED: scripts/check_shallow_wrappers.py not present in repository
- `test_flakiness_rate`: NOT_MEASURED: read-only audit does not execute multi-seed test suites

## Three-Target Scorecard (HAC, Coherence, harness)

Audit trigger: fifth merge (10 since the `12:06:21Z` audit: HAC `#772`, `#777`, `#778`, `#779`, `#781`, `#784`;
Coherence `#173`, `#175`, `#177`, `#179`; Coherence `#174`, merged at 12:08:16Z, also falls in the window). Compared
with `docs/ecosystem-audit-report-2026-12-10T12-06-21Z.md`. HAC was measured at `origin/main` `884764995` (`#784`, the
last merge), Coherence at `e25149d7c` (`#179`/`#175`), with `--baseline todo/ecosystem-baseline-hac.json`. The harness
was measured at `HEAD` `1d7c88e` in a second run (`--repo <harness root> --ref HEAD`) and merged in here by hand. Window
figures (queue wait, review iterations, Stage 4 CI wait) are now computed by the script over the snapshot window from
12:06:21Z (bean 0924).

| #   | Aspect                        | HAC (vs 12:06) | COH (vs 12:06)   | Harness (vs 12:06) | Beans                                 |
| --- | ----------------------------- | -------------- | ---------------- | ------------------ | ------------------------------------- |
| 1   | Architecture & boundaries     | 8.9 (=)        | **9.6** (=)      | 9.3 (=)            | HAC 0531, 0537                        |
| 2   | Modularity & sizing           | 9.3 (=)        | **9.5** (=)      | 7.9 (-0.1)         | HAC 0713, 0537 (13 stale); 0887, 0912 |
| 3   | Complexity & control flow     | **9.5** (=)    | **9.6** (=)      | 7.0 (=)            | harness 0912 (88 `noqa`)              |
| 4   | Clean code & idiomatic Python | 9.3 (+0.1)     | **9.5** (+0.1)   | 8.8 (=)            | HAC 0533 (#787 to 0)                  |
| 5   | Self-documenting code         | **9.8** (=)    | **9.6** (=)      | **9.5** (=)        | -                                     |
| 6   | Extensibility & seams         | 9.0 (=)        | **9.6** (+0.1)   | 7.7 (+0.2)         | HAC 0794                              |
| 7   | Verification & determinism    | **9.5** (=)    | **9.5** (=)      | 8.9 (+0.1)         | 0759                                  |
| 8   | Resilience & failure modes    | **9.6** (=)    | **9.6** (=)      | 8.3 (=)            | 0898                                  |
| 9   | Security & guardrails         | **9.6** (=)    | **9.7** (=)      | 8.5 (=)            | **0929** (reserved paths)             |
| 10  | Observability & knowledge     | 8.6 (=)        | 8.0 (=)          | 7.0 (=)            | 0636 (1,311 / 336)                    |
| 11  | Self-improvement efficacy     | 9.3 (+0.1)     | 9.4 (=)          | 7.1 (+0.3)         | 0884 (gate held), 0888                |
| 12  | Loop efficiency & economics   | 7.2 (-0.1)     | 8.2 (=)          | 5.1 (-0.1)         | **0928**, **0883**, 0886, 0872        |
|     | **Mean (12 aspects)**         | **9.13** (=)   | **9.32** (+0.02) | **7.93** (+0.04)   | At 9.5+: HAC 3, 5, 7, 8, 9; COH 1-9   |

Score changes:

- **HAC 4 +0.1, COH 4 +0.1:** HAC mypy baseline to 16 (`#779`; `#787` to 0 is ready); Coherence strict mypy sweep
  (`#177`; `#180` final turn ejected from the queue, see below). Coherence reaches 9.5 on every aspect 1-9.
- **COH 6 +0.1:** `#175` proxy step seam.
- **HAC 11 +0.1, harness 11 +0.3:** the prototype-patch gate (harness `c2b47a0`, 12:24Z) refuses replays of all four
  earlier scope halts (0871, 0901 v1, 0910, 0919), and none of the five launches since 13:00Z halted on scope (four
  Stage 4 out-of-touch-set halts in the previous window). Held back: two new rule-only failures (CF-0205, CF-0206), one
  of them with no automatic check (bean 0929); the re-cut rate rose from 0.037 to 0.045.
- **HAC 12 -0.1:** queue wait median for the window's merges rose from 34.2 to 81.4 min from first add (59.4 from last
  add; `#772` and `#779` were each ejected once), and three flows halted in the engine base-CI gate (bean 0928). Stage 4
  CI wait fell from 1.6 to 0.64 slot-hours per hour of window (2.16 h in 3.4 h).
- **COH 12 =:** Stage 4 macOS wait on PR heads is gone after `#179`, and the queue median fell from 28.1 to 17.4 min,
  but `#178` and `#180` were ejected from the queue by macOS legs that never got a runner (bean 0883).
- **Harness 2 -0.1:** 115 files / 20,766 LOC (was 110 / 19,712); shallow wrappers 89 to 95. **Harness 6 +0.2:** model
  ladders resolved by tier at time of use (`c70962a`, `c833fd7`). **Harness 7 +0.1:** tests 785 to 826. **Harness 12
  -0.1:** idle slot share 35% (bean 0886); CF-0203 (driver launch script threw).

## Harness signals (`holon-agentic-coder-ref-metadata@1d7c88e`, `HEAD`)

- Size: 115 source files / 20,766 LOC. Tests: 62 files / 13,909 LOC / 826 tests, 0 over 900 lines.
- Return typing 100.0%, mypy configured; max CC 66 (`run_flow`, 1,420-line `run_holon_flow.py`, exempt for its port,
  0887); nesting 5; 88 `noqa` (+2). 0 cycles; 95 shallow wrappers (+6). Bare / broad / silent except 0 / 8 / 0;
  docstrings / `# why:` / prose 0 / 56 / 0. 0 unpinned actions and `FROM`; 0 reverts in 50 commits; 6 hot files.
- Coordinator ledger: 207 rows, +4 since the last audit (CF-0203 to CF-0206).

## Slice Economics (per attempt; window from 12:06:21Z)

| Signal                                                  | HAC                          | COH                     |
| ------------------------------------------------------- | ---------------------------- | ----------------------- |
| Flows / merged / attempts (all time)                    | 202 / 172 / 311              | 58 / 55 / 72            |
| `risk_adjusted_ev_per_slot_hour` (normalised)           | 35.1 (0.61); was 36.0        | 3.02 (1.70); was 3.41   |
| EV per slot-hour: small / medium / large                | 42.1 / 31.0 / 33.8           | 3.93 / -0.28 / -0.25    |
| Window merges: credited EV / their slot-hours           | 370.2 / 14.25 h = 26.0       | -0.86 / 4.86 h = -0.18  |
| Halt rate, all time (wrapper / ledger parts)            | 0.381 (0.322 / 0.153)        | 0.293 (0.19 / 0.121)    |
| Halt rate, window (finished attempts)                   | 3 / 8 = 0.375, all base CI   | 1 / 5 = 0.20, exit -9   |
| Halts since 13:00Z (5 launches, 3 resumes)              | 0 (2 flows still in Stage 4) | 0                       |
| Resume / re-cut rate (all time)                         | 0.366 / 0.045                | 0.31 / 0.055            |
| Merge-queue wait, window median (first add) / longest   | 81.4 / 156.7 min (6)         | 17.4 / 20.4 min (5)     |
| Merge-queue wait, window median from last add (by hand) | 59.4 min                     | 17.4 min                |
| Ready-to-queue, window median                           | 0.7 min                      | 2.3 min                 |
| Review iterations, window median (flow logs)            | 1.5                          | 2.0                     |
| Stage 4 CI wait, window: total (macOS / other), waits   | 2.16 h (2.00 / 0.17), 11     | 2.33 h (2.28 / 0.05), 9 |
| Stage 4 CI wait after `#179` (13:03Z)                   | -                            | 49 s, 0 macOS (1 flow)  |
| Calibration error median (Aspect 11): s / m / l         | 3.38 / 2.38 / 4.16           | 0.50 / 1.02 / 0.19      |
| Entropy-risk correlation                                | 0.08                         | 0.25                    |

Reading:

- Coherence actual EV is on its own scale (bean 0909); three of five window merges scored negative actual EV (both mypy
  sweeps and `#175`), so its window EV per slot-hour is negative although nothing halted after 12:08Z.
- Step timing in the window (count / median / longest): pre-flight base CI 10 / 68 s / 403 s; Stage 2 success 9 / 433 s
  / 1,421 s, failed 3 / 1,207 s; Stage 3 11 / 1,415 s / 2,956 s; Stage 4 approved 9 / 2,349 s / 4,765 s, of which
  reviewer passes 19 / 546 s / 1,188 s (2.67 h) and resolver passes 9 / 1,090 s / 1,354 s (2.31 h; mostly the agent
  turn, the full suite took about 5.7 min of a 22.5 min pass); Stage 5 11 / 221 s / 1,574 s.
- Idle slots: 9.5 of 27.2 slot-hours (35%) idle between 12:06Z and 15:30Z; never more than 7 live flows (bean 0886).

## Findings of this audit (ranked by value)

1. **Engine base-CI gate halts on queue-tested SHAs (bean 0928, new, high).** 0897, 0901 and 0916 halted in Stage 2 at
   12:24Z on `base main a80064b is pending after 1200 s`. `a80064b` (`#776`) had a green `merge_group` suite. Its `push`
   re-run waited up to 46 min for macOS runners. The wrapper's pre-flight had passed the same SHA under
   `settle_on_queued_only`, and the engine gate has no such rule. Cost about 2.5 slot-hours and three resumes, which
   were every HAC halt of the window. HAC home: `base_ci_gate.py`.
2. **macOS capacity moved into the merge queue (bean 0883, extended).** After Coherence `#179`, PR-head macOS wait is 0.
   But `#178` and `#180` were ejected after 35 and 18 min by `unit (macos-latest)` jobs that never got a runner.
   Acceptance item 4 (a capacity-only cancel does not eject) is now the binding item. HAC queue median 81.4 min; `#785`
   is ready.
3. **Reserved paths have no automatic check (bean 0929, new, high).** CF-0206 was caught by hand. The rule lives only in
   briefs, against the invariant rule. HAC home: `holon intent-check` with a per-repository reserved list.
4. **Idle slots 35% (bean 0886, extended).** Up from 22% at 07:06Z; never 8 live.
5. **Pending fragments still grow after `#781` (bean 0636, extended).** HAC 1,311 files, Coherence 336.

Gate check (brief item): the launch gates added today held. Since 13:00Z, 5 launches (0884, 0883 HAC, 0919 final,
0926, 0533) and 3 resumes gave 0 halts and 0 out-of-touch-set halts; 2 of the 5 are still in Stage 4 (0884 at iteration
3 of 4, 0926 at 2). The prototype-patch gate passed all 5 and refuses replays of the 4 earlier scope halts. The
wrapper's readiness re-check refused the stale 0883 prototype at 13:12Z (CF-0205), turning a halt into a 25 s refusal.
The reserved-path guard is brief-only (bean 0929). The sample is small; the next audit should confirm over 15 or more
launches.

Examined and found in order: 0 reverts in 50 commits in every target; no new import cycle; HAC max CC 15 and nesting 4
held; HAC files over 350 lines fell from 12 to 10; resumes now keep the 4-iteration review cap (`6f3cb89`, 13:21Z; the
12:48-12:49Z resumes of 0897 and 0916 still ran with a cap of 25 but finished in 2 iterations); every window merge's
ready-to-queue wait was under 3 min except the two re-queued after ejection.

# Ecosystem Audit Report (2026-12-17T07:05:00Z)

- **Target**: `9.5+ / 10` per aspect (**advisory only**; latch first, no hard fail yet)
- **Repositories audited**: 3

## Deterministic 12-Aspect Scorecard

| #   | Aspect                                                  | HAC (vs ecosystem-audit-report-2026-12-17T00-48-28Z.md) | COH (vs ecosystem-audit-report-2026-12-17T00-48-28Z.md) | HAN (vs ecosystem-audit-report-2026-12-17T00-48-28Z.md) |
| --- | ------------------------------------------------------- | ------------------------------------------------------- | ------------------------------------------------------- | ------------------------------------------------------- |
| 1   | Clean Architecture & Layer Boundaries                   | 9.4 (=)                                                 | 9.8 (=)                                                 | 10.0 (new)                                              |
| 2   | Modularity, Cohesion & File Sizing                      | 7.5 (=)                                                 | 8.5 (=)                                                 | 8.3 (new)                                               |
| 3   | Complexity & Control Flow                               | 10.0 (=)                                                | 10.0 (=)                                                | 1.9 (new)                                               |
| 4   | Clean Code & Idiomatic Python                           | 10.0 (=)                                                | 10.0 (=)                                                | 10.0 (new)                                              |
| 5   | Intention-Revealing & Self-Doc Code                     | 10.0 (=)                                                | 10.0 (=)                                                | 10.0 (new)                                              |
| 6   | Extensibility & Plug-in Seams                           | 7.8 (=)                                                 | 8.1 (=)                                                 | 8.0 (new)                                               |
| 7   | Testability, Verification & Determinism                 | 10.0 (=)                                                | 10.0 (=)                                                | 10.0 (new)                                              |
| 8   | Error Handling, Resilience & Failure Modes              | 9.5 (=)                                                 | 9.9 (=)                                                 | 9.9 (new)                                               |
| 9   | Security, Isolation, Blast Radius & Guardrail Integrity | 9.8 (=)                                                 | 10.0 (=)                                                | 9.7 (new)                                               |
| 10  | Observability, Provenance & Knowledge Retention         | 10.0 (=)                                                | 10.0 (=)                                                | 7.0 (new)                                               |
| 11  | Self-Improvement Efficacy & Non-Regression              | 9.2 (+0.1)                                              | 9.5 (=)                                                 | 9.5 (new)                                               |
| 12  | Agent Loop Efficiency & Inference Economics             | 5.9 (-1.1)                                              | 6.7 (-1.1)                                              | 7.2 (new)                                               |
|     | **Mean (12 aspects)**                                   | **9.09 (-0.08)**                                        | **9.38 (-0.09)**                                        | **8.46 (new)**                                          |

## Snapshot Metrics

| Metric                                                    |                  holon-agentic-coder |                     holon-coherence |           harness-audit-now |
| --------------------------------------------------------- | -----------------------------------: | ----------------------------------: | --------------------------: |
| Commit                                                    |          `41bf6d816` (`origin/main`) |         `3ad9b8bd6` (`origin/main`) | `b896e83ea` (`origin/main`) |
| Source files / LOC                                        |                         592 / 85,442 |                        123 / 14,371 |                186 / 38,198 |
| Return-typed %                                            |                               100.0% |                              100.0% |                      100.0% |
| Files >200L / >350L / >400L                               |                          148 / 6 / 4 |                          13 / 0 / 0 |                  86 / 1 / 1 |
| Max CC / Max nesting                                      |                               15 / 4 |                              14 / 4 |                     161 / 7 |
| Import cycles                                             |                                    1 |                                   0 |                           0 |
| Shallow wrappers (audit AST)                              |                           149 (2.8%) |                           43 (4.7%) |                  141 (6.1%) |
| Shallow wrappers (target ratchet script: count/functions) |                     163/5420 (3.01%) |                        NOT_MEASURED |                NOT_MEASURED |
| Bare / broad / silent except                              |                          0 / 145 / 0 |                           0 / 5 / 0 |                  0 / 12 / 0 |
| Docstrings / `# why:` / prose                             |                         0 / 1253 / 0 |                          0 / 46 / 0 |                  0 / 63 / 0 |
| Tests (`test_*` / LOC / unittest)                         |                  8,313 / 175,540 / 0 |                  1,591 / 30,560 / 0 |          1,172 / 25,968 / 0 |
| Budgets (over / orphaned / stale)                         |                           0 / 1 / 17 |                           0 / 0 / 6 |                NOT_MEASURED |
| Pending fragments (files / rows)                          |                             10 / 168 |                               0 / 0 |                NOT_MEASURED |
| Held-out pass@1                                           |             0.836735 (41/49), open 8 |            0.907407 (49/54), open 5 |                NOT_MEASURED |
| CI flake rate                                             |                          0.0 (0/874) |                         0.0 (0/585) |                 0.0 (0/111) |
| Patch-to-verdict latency (median)                         |                                80.5s |                               66.5s |                       82.0s |
| Slow improvements (>2 attempts, small increments)         |                                    3 |                                   2 |                           0 |
| Idle slot-hours (window)                                  |                   7.27/12.53 (58.0%) |                   7.3/12.57 (58.1%) |           7.3/12.57 (58.1%) |
| Orchestrator tokens / merged PR                           |      in:0.0 cache:0.0 out:0.0 (0.0t) |                        NOT_MEASURED |                NOT_MEASURED |
| Tool-call failure rate (measured/total executions)        | 0.0 (0/525 calls, 10/738 executions) | 0.0 (0/152 calls, 6/152 executions) |                NOT_MEASURED |
| Reverts in window                                         |                                 0/50 |                                0/50 |                        0/50 |

## Held-out pass@1 per Audit

| Audit (UTC)          | Repo                             |       pass@1 | Passed / Total | Plot (0 to 1)          |
| -------------------- | -------------------------------- | -----------: | -------------: | ---------------------- |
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
| 2026-12-13T13:37:52Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-13T13:37:52Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-13T13:37:52Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-13T21:41:32Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-13T21:41:32Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-13T21:41:32Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-14T04:44:03Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-14T04:44:03Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-14T04:44:03Z | local-llm-eval                   | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-16T13:18:05Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-16T13:18:05Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-16T13:18:05Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-17T00:48:28Z | audit-2026-12-17                 | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-17T00:48:28Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-17T00:48:28Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-17T07:05:00Z | harness-audit-now                | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-17T07:05:00Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-17T07:05:00Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |

## Verification per Audit

| Audit (UTC)          | Repo                             |   flake_rate | patch_to_verdict_seconds_median |
| -------------------- | -------------------------------- | -----------: | ------------------------------: |
| 2026-12-13T21:41:32Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-13T21:41:32Z | holon-agentic-coder-ref-metadata |  0.0 (0/102) |                           28.0s |
| 2026-12-13T21:41:32Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-14T04:44:03Z | holon-agentic-coder              |  0.0 (0/980) |                           84.0s |
| 2026-12-14T04:44:03Z | holon-coherence                  |  0.0 (0/588) |                           75.0s |
| 2026-12-14T04:44:03Z | local-llm-eval                   |  0.0 (0/129) |                           21.0s |
| 2026-12-16T13:18:05Z | holon-agentic-coder              |  0.0 (0/894) |                           88.0s |
| 2026-12-16T13:18:05Z | holon-agentic-coder-ref-metadata |  0.0 (0/112) |                           39.0s |
| 2026-12-16T13:18:05Z | holon-coherence                  |  0.0 (0/587) |                           68.0s |
| 2026-12-17T00:48:28Z | audit-2026-12-17                 |  0.0 (0/112) |                           80.0s |
| 2026-12-17T00:48:28Z | holon-agentic-coder              |  0.0 (0/875) |                           80.0s |
| 2026-12-17T00:48:28Z | holon-coherence                  |  0.0 (0/585) |                           66.5s |
| 2026-12-17T07:05:00Z | harness-audit-now                |  0.0 (0/111) |                           82.0s |
| 2026-12-17T07:05:00Z | holon-agentic-coder              |  0.0 (0/874) |                           80.5s |
| 2026-12-17T07:05:00Z | holon-coherence                  |  0.0 (0/585) |                           66.5s |

## Slow Improvement Flags (>2 Attempts Without Large Increments)

- `holon-agentic-coder` `issue:holon-agentic-coder#1430`: issue holon-agentic-coder#1430 has 9 attempts across 1 cut(s)
  with 0 merged and 0 large increments (1.76h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#853`: issue holon-agentic-coder#853 has 5 attempts across 3 cut(s)
  with 1 merged and 0 large increments (3.87h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#895`: issue holon-agentic-coder#895 has 5 attempts across 1 cut(s)
  with 1 merged and 0 large increments (1.05h slot time)
- `holon-coherence` `issue:holon-coherence#106`: issue holon-coherence#106 has 3 attempts across 1 cut(s) with 0 merged
  and 0 large increments (0.0h slot time)
- `holon-coherence` `issue:holon-coherence#933`: issue holon-coherence#933 has 5 attempts across 1 cut(s) with 0 merged
  and 0 large increments (0.29h slot time)

## 12-Aspect Signals: `holon-agentic-coder`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | Target                        |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=1, hubs=10, unimported=1                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=592 (85442L), >200=148, >350=6, over=0, orphaned=1, stale=17, wrappers=149, ratchet_wrappers=163/5420 (3.01%)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=15, max_nesting=4, noqa=22                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=40, sys_exit=66                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=1253, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=661 (175540L, 8313 tests), unittest=0, >900L=0; flake_rate=0.0 (0/874), patch_to_verdict_seconds_median=80.5s                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=145, silent_pass=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=6, skip_review_mentions=0, touch_precision=0.957                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, chrono_hist=0, pending=10f/168r, kb=630, wisdom=8                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=2, cals=774, ev_err_med=10.22, bug_drag=23, size_cal_err(s/m/l)=3.835/4.695/NOT_MEASURED, entropy_risk_corr=0.092, pass@1=0.836735 (41/49), slow_improvements=3 (issue:holon-agentic-coder#1430, issue:holon-agentic-coder#853, issue:holon-agentic-coder#895)                                                                                                                                                                                                                                                                                                                                                                                                                                                                | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=1130.6s, tokens_med=665177.0 (193/774, 24.9%), diff_med=405.0; tool_fail_rate=0.0 (0/525 calls, 10/738 executions); ev_per_slot_h=25.215 (s/m/l=26.922/46.659/NOT_MEASURED; normalised 0.538) over 117 attempts, halt=0.362 (s/m/l=0.359/0.0/NOT_MEASURED), resume=0.426, recut=0.071, review_iters(logs)=2.0 (window 3.0; consensus_posted 1.0), queue_min(window)=NOT_MEASURED (n=0, longest NOT_MEASURED; all 69.5), ready_to_queue_min(window)=NOT_MEASURED (all 245.0), s4_ci_wait_h(window)=0.6 (macOS 0.0, other 0.6, unattributed 0.0; macOS share 0.0 over 11 waits); idle_slot_h=7.27/12.53 (58.0%, empty_min=201, over_cap_min=87, cap=2); orchestrator_tokens_per_pr=in:0.0, cache:0.0, out:0.0, turns:0.0; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `slice_merge_queue_wait_median`: NOT_MEASURED: no merged flow PR of this repository in the audit window carries the
  event
- `slice_ready_to_queue_median`: NOT_MEASURED: no merged flow PR of this repository in the audit window carries the
  event

## 12-Aspect Signals: `holon-coherence`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | Target                        |
| ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=10, unimported=2                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=123 (14371L), >200=13, >350=0, over=0, orphaned=0, stale=6, wrappers=43, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=14, max_nesting=4, noqa=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=6, sys_exit=12                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=46, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=118 (30560L, 1591 tests), unittest=0, >900L=0; flake_rate=0.0 (0/585), patch_to_verdict_seconds_median=66.5s                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=5, silent_pass=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=12, skip_review_mentions=0, touch_precision=0.991                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, chrono_hist=16, pending=0f/0r, kb=96, wisdom=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=147, ev_err_med=0.55, bug_drag=0, size_cal_err(s/m/l)=0.592/0.129/0.35, entropy_risk_corr=0.068, pass@1=0.907407 (49/54), slow_improvements=2 (issue:holon-coherence#106, issue:holon-coherence#933)                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=252.55s, tokens_med=435575.5 (42/147, 28.6%), diff_med=313.0; tool_fail_rate=0.0 (0/152 calls, 6/152 executions); ev_per_slot_h=-0.237 (s/m/l=0.293/-0.66/-0.419; normalised -0.875) over 17 attempts, halt=0.2 (s/m/l=0.0/0.0/0.333), resume=0.3, recut=0.125, review_iters(logs)=1.0 (window NOT_MEASURED; consensus_posted 1.0), queue_min(window)=NOT_MEASURED (n=0, longest NOT_MEASURED; all 17.4), ready_to_queue_min(window)=NOT_MEASURED (all 21.0), s4_ci_wait_h(window)=NOT_MEASURED; idle_slot_h=7.3/12.57 (58.1%, empty_min=202, over_cap_min=87, cap=2); orchestrator_tokens_per_pr=NOT_MEASURED; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `orchestrator_tokens_per_merged_pr`: NOT_MEASURED: 0 merged PRs in audit window
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `slice_merge_queue_wait_median`: NOT_MEASURED: no merged flow PR of this repository in the audit window carries the
  event
- `slice_ready_to_queue_median`: NOT_MEASURED: no merged flow PR of this repository in the audit window carries the
  event
- `slice_review_iterations_window_median`: NOT_MEASURED: no merged flow PR of this repository in the audit window
  carries the event
- `stage4_ci_wait_macos_share`: NOT_MEASURED: no CI wait line in the window names its slowest check
- `stage4_ci_wait_slot_hours`: NOT_MEASURED: no '[Review Loop] CI wait settled after' line in this repository's flow
  logs in the window
- `target_shallow_wrapper_ratchet`: NOT_MEASURED: scripts/check_shallow_wrappers.py not present in repository

## 12-Aspect Signals: `harness-audit-now`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | Target                        |
| ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=0, unimported=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=186 (38198L), >200=86, >350=1, budgets=NOT_MEASURED, wrappers=141, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=161, max_nesting=7, noqa=12                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=19, sys_exit=84                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=63, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=110 (25968L, 1172 tests), unittest=0, >900L=0; flake_rate=0.0 (0/111), patch_to_verdict_seconds_median=82.0s                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=12, silent_pass=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=8, skip_review_mentions=0, touch_precision=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | knowledge=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=NOT_MEASURED, size_cal_err(s/m/l)=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED, entropy_risk_corr=NOT_MEASURED, pass@1=NOT_MEASURED, slow_improvements=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | tokens=NOT_MEASURED, dur=NOT_MEASURED; tool_fail_rate=NOT_MEASURED; ev_per_slot_h=NOT_MEASURED (s/m/l=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED; normalised NOT_MEASURED) over 0 attempts, halt=NOT_MEASURED (s/m/l=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED), resume=NOT_MEASURED, recut=NOT_MEASURED, review_iters(logs)=NOT_MEASURED (window NOT_MEASURED; consensus_posted NOT_MEASURED), queue_min(window)=NOT_MEASURED (n=NOT_MEASURED, longest NOT_MEASURED; all NOT_MEASURED), ready_to_queue_min(window)=NOT_MEASURED (all NOT_MEASURED), s4_ci_wait_h(window)=NOT_MEASURED; idle_slot_h=7.3/12.57 (58.1%, empty_min=202, over_cap_min=87, cap=2); orchestrator_tokens_per_pr=NOT_MEASURED; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `consensus_reviews_posted_median`: NOT_MEASURED: the gh PR timeline could not be read (gh missing, offline or refused)
- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `entropy_risk_correlation`: NOT_MEASURED: fewer than 3 calibrated flows or constant entropy or risk
- `held_out_pass_at_1`: NOT_MEASURED: no benchmark entrypoint (src/<pkg>/benchmark/**main**.py in a pyproject project)
- `orchestrator_tokens_per_merged_pr`: NOT_MEASURED: merged PR count unavailable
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
- `tokens_per_verified_merge`: NOT_MEASURED: calibration/execution rows contain tokens=null or no holon-knowledge
  ledgers
- `tool_call_failure_rate`: NOT_MEASURED: per-turn tool telemetry not present in checked-in repo ledgers (0/0 execution
  summary rows carry tool_call_count)

## Qualitative Review (self-improvement audit, 2026-12-17T07:05:00Z)

Scorecard means: HAC 9.09 (-0.08), Coherence 9.38 (-0.09), harness 8.46 (-0.09 against 8.55; the harness column header
shows the audit worktree directory name, so the script prints `new`: holon-agentic-coder-ref-metadata#351). The audit
ran with `--harness-root`; a first run without it scored harness Aspect 12 at 6.5 against 7.2 and was discarded. Window:
since 2026-12-17T00:48:28Z (6.27 h); 8 holon-agentic-coder PRs merged (#1485 to #1497), 0 holon-coherence PRs, 4 harness
PRs.

### Done well

- Aspects 4, 5 and 7 stay 10.0 in every column: 100% return typing, 0 docstrings and prose comments, 0 unittest, 0 flaky
  CI jobs (0/874 HAC, 0/585 COH, 0/111 harness). 0 reverts in the last 50 PRs of each repository.
- Aspect 8: 0 bare and 0 silent excepts everywhere. The 12 harness broad excepts all sit at loop or notification
  boundaries and each carries a `# why:` or reports the error (`slot_keeper_queue.py:147` prints the traceback,
  `archive_old_project_done.py:168` returns the error text); examined and in order.
- Aspect 9: 0 unpinned actions or Docker bases and 0 `--skip-review` mentions in all three; HAC touch precision 0.957,
  COH 0.991.
- Aspect 10: HAC pending fragments 10 files / 168 rows (22 / 167 at the last audit), COH 0; no extra ledger stores.

### Could be better

- Aspect 12 fell 1.1 on every column (HAC 5.9, COH 6.7, harness 7.2). The driver is the short window: idle share 58.0%
  against 30.9% with `cap=2` and 201 all-empty minutes; COH EV per slot-hour is -0.237 over 10 flows (8 merged); HAC
  halt rate 0.362 (0.348), resume rate 0.426 (0.413). Window noise and thin data move the score more than behaviour:
  holon-agentic-coder-ref-metadata#369 and #370 (comments added).
- Aspect 11 slow-improvement flags: HAC 3 (#1430 with 9 attempts and 0 merged is the real one), COH 2 are mis-attributed
  (`holon-coherence#933` is a bean id; `holon-coherence#106` is a merged PR): new holon-agentic-coder-ref-metadata#379.
- Aspect 6 (qualitative, harness): runner names, defaults and locality sets are repeated in eight scripts and disagree
  (`lowest_model.py`, `slot_keeper_queue.py`, `local_proto_runner.py`, `make_brief.py`, `flow_progress_live.py`,
  `watch_limits.py`, `flow_env.py`, `run_holon_flow.py`): new holon-agentic-coder-ref-metadata#380. The launch-readiness
  checks, by contrast, are already split into 14 `launch_readiness_*` modules with one entry point. HAC and COH Aspect 6
  (7.8 and 8.1) did not move; no new seam work landed in the window.
- Aspect 8, HAC: 145 `except Exception` handlers (136 at holon-agentic-coder#1439, 144 at the last audit); 11 in
  `calibration/refs.py` alone (comment added to #1439).
- Aspect 9, harness: `touch_precision` and module budgets are NOT_MEASURED (#351); `guardrail_commits` 8 in the window
  were all hook and registry additions, none loosening.
- Aspect 10, harness (7.0): knowledge and ledger signals NOT_MEASURED (#351). HAC home: port the audit into
  `holon-agentic-coder` so the harness column disappears.
- Aspect 3, harness (1.9): `run_flow` CC 161 and the file grew 2,018 to 2,060 lines (#350, comment added). HAC home:
  `holon flow` (#353) replaces the wrapper.
- HAC Aspects 1 and 2 unchanged: one 14-module import cycle (holon-agentic-coder#873), 6 modules over 350 lines and 17
  stale budget overrides (#892, #882).

### Coordinator failure ledger since the last audit

No new rows since CF-0234 (2026-12-16T18:44:09Z). Nothing to add to the rubric.

### Remediation matrix

| Gap                                         | Aspect | Issue                                                   |
| ------------------------------------------- | ------ | ------------------------------------------------------- |
| Slow-improvement refs not validated         | 11     | holon-agentic-coder-ref-metadata#379 (new, P2, Backlog) |
| Runner registry duplicated in eight scripts | 6      | holon-agentic-coder-ref-metadata#380 (new, P2, Backlog) |
| Idle share from a short window; one cap     | 12     | holon-agentic-coder-ref-metadata#369 (comment)          |
| Thin-data signals move the score            | 11, 12 | holon-agentic-coder-ref-metadata#370 (comment)          |
| Harness NOT_MEASURED gaps, column label     | 9, 10  | holon-agentic-coder-ref-metadata#351 (comment)          |
| Harness run_flow CC 161                     | 3      | holon-agentic-coder-ref-metadata#350 (comment)          |
| Held-out pass@1 constant                    | 11     | holon-agentic-coder-ref-metadata#371                    |
| HAC broad excepts                           | 8      | holon-agentic-coder#1439 (comment)                      |
| HAC resume halts, slow improvement          | 11, 12 | holon-agentic-coder#1430 (comment), #1446               |
| HAC import cycle, modules over 350          | 1, 2   | holon-agentic-coder#873, #892, #882                     |

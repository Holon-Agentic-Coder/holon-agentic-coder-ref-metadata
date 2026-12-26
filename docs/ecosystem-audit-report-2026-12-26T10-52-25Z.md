# Ecosystem Audit Report (2026-12-26T10:52:25Z)

- **Target**: `9.5+ / 10` per aspect (**advisory only**; latch first, no hard fail yet)
- **Repositories audited**: 3

## Deterministic 12-Aspect Scorecard

| #   | Aspect                                                  | HAC (vs ecosystem-audit-report-2026-12-26T05-50-11Z.md) | COH (vs ecosystem-audit-report-2026-12-26T05-50-11Z.md) | Harness (vs ecosystem-audit-report-2026-12-26T05-50-11Z.md) |
| --- | ------------------------------------------------------- | ------------------------------------------------------- | ------------------------------------------------------- | ----------------------------------------------------------- |
| 1   | Clean Architecture & Layer Boundaries                   | 9.6 (=)                                                 | 9.8 (=)                                                 | 10.0 (=)                                                    |
| 2   | Modularity, Cohesion & File Sizing                      | 9.9 (=)                                                 | 8.7 (=)                                                 | 8.3 (=)                                                     |
| 3   | Complexity & Control Flow                               | 10.0 (=)                                                | 10.0 (=)                                                | 0.0 (=)                                                     |
| 4   | Clean Code & Idiomatic Python                           | 10.0 (=)                                                | 10.0 (=)                                                | 10.0 (=)                                                    |
| 5   | Intention-Revealing & Self-Doc Code                     | 10.0 (=)                                                | 10.0 (=)                                                | 10.0 (=)                                                    |
| 6   | Extensibility & Plug-in Seams                           | 8.3 (-0.1)                                              | 8.1 (=)                                                 | 8.0 (=)                                                     |
| 7   | Testability, Verification & Determinism                 | 10.0 (=)                                                | 10.0 (=)                                                | 10.0 (=)                                                    |
| 8   | Error Handling, Resilience & Failure Modes              | 10.0 (=)                                                | 10.0 (=)                                                | 10.0 (=)                                                    |
| 9   | Security, Isolation, Blast Radius & Guardrail Integrity | 9.7 (-0.1)                                              | 9.9 (=)                                                 | 9.7 (=)                                                     |
| 10  | Observability, Provenance & Knowledge Retention         | 9.9 (=)                                                 | 10.0 (=)                                                | 7.0 (=)                                                     |
| 11  | Self-Improvement Efficacy & Non-Regression              | 7.7 (+0.3)                                              | 9.3 (-0.1)                                              | 9.5 (=)                                                     |
| 12  | Agent Loop Efficiency & Inference Economics             | 7.0 (-0.6)                                              | 6.7 (-0.7)                                              | 8.4 (-0.6)                                                  |
|     | **Mean (12 aspects)**                                   | **9.34 (-0.04)**                                        | **9.38 (-0.06)**                                        | **8.41 (-0.05)**                                            |

- Aspect 8 formula changed 2026-12-23: it scores unlogged broad except handlers (0.5 each) instead of the broad_except
  count, so its earlier scores and the means that include them are not directly comparable. Former formula
  (`aspect_8_legacy_broad_except_score`): HAC 9.5, COH 9.9, Harness 9.9.

## Snapshot Metrics

| Metric                                                    |                        holon-agentic-coder |                     holon-coherence | holon-agentic-coder-ref-metadata |
| --------------------------------------------------------- | -----------------------------------------: | ----------------------------------: | -------------------------------: |
| Commit                                                    |                `31eef0d61` (`origin/main`) |         `6de592585` (`origin/main`) |      `9c107e3d1` (`origin/main`) |
| Source files / LOC                                        |                              896 / 128,543 |                        140 / 16,363 |                     203 / 41,097 |
| Return-typed %                                            |                                     100.0% |                              100.0% |                           100.0% |
| Files >200L / >350L / >400L                               |                                248 / 0 / 0 |                          12 / 2 / 0 |                       90 / 1 / 1 |
| Max CC / Max nesting                                      |                                     15 / 4 |                              14 / 4 |                          202 / 7 |
| Import cycles                                             |                                          0 |                                   0 |                                0 |
| Shallow wrappers (audit AST)                              |                                  33 (0.4%) |                           43 (4.1%) |                       163 (6.4%) |
| Shallow wrappers (target ratchet script: count/functions) |                              0/8248 (0.0%) |                        NOT_MEASURED |                     NOT_MEASURED |
| Bare / broad / silent except                              |                                0 / 148 / 0 |                           0 / 5 / 0 |                       0 / 10 / 0 |
| Unlogged broad except                                     |                                          0 |                                   0 |                                0 |
| Docstrings / `# why:` / prose                             |                               0 / 2185 / 0 |                          0 / 83 / 0 |                       0 / 75 / 0 |
| Tests (`test_*` / LOC / unittest)                         |                       12,954 / 274,654 / 0 |                  1,942 / 37,564 / 0 |               1,387 / 29,307 / 0 |
| Budgets (over / orphaned / stale)                         |                                  0 / 0 / 0 |                           0 / 0 / 0 |                     NOT_MEASURED |
| Pending fragments (files / rows)                          |                                  94 / 2861 |                            48 / 777 |                     NOT_MEASURED |
| Held-out pass@1                                           |                   0.836735 (41/49), open 8 |            0.907407 (49/54), open 5 |                     NOT_MEASURED |
| CI flake rate                                             |                                0.0 (0/925) |                         0.0 (0/611) |                      0.0 (0/112) |
| Patch-to-verdict latency (median)                         |                                    1018.0s |                               59.5s |                            98.0s |
| Slow improvements (>2 attempts, small increments)         |                                         18 |                                   4 |                                0 |
| Idle slot-hours (window)                                  |                        11.13/40.27 (27.6%) |                 11.32/40.53 (27.9%) |              11.32/40.53 (27.9%) |
| Orchestrator tokens / merged PR                           |            in:0.0 cache:0.0 out:0.0 (0.0t) |                        NOT_MEASURED |                     NOT_MEASURED |
| Tool-call failure rate (measured/total executions)        | 0.0029 (14/4816 calls, 63/1046 executions) | 0.0 (0/277 calls, 9/168 executions) |                     NOT_MEASURED |
| Reverts in window                                         |                                       0/50 |                                0/50 |                             0/50 |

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
| 2026-12-17T13:56:51Z | audit-2026-12-17T13-56-46Z       | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-17T13:56:51Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-17T13:56:51Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-17T22:49:31Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-17T22:49:31Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-17T22:49:31Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-17T23:28:14Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-17T23:28:14Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-17T23:28:14Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-18T00:29:00Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-18T00:29:00Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-18T00:29:00Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-18T02:46:02Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-18T02:46:02Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-18T02:46:02Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-18T03:52:05Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-18T03:52:05Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-18T03:52:05Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-18T09:25:24Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-18T09:25:24Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-18T09:25:24Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-18T22:14:37Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-18T22:14:37Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-18T22:14:37Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-19T02:12:58Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-19T02:12:58Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-19T02:12:58Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-19T10:02:30Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-19T10:02:30Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-19T10:02:30Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-19T13:15:47Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-19T13:15:47Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-19T13:15:47Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-20T13:38:23Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-20T13:38:23Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-20T13:38:23Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-20T23:36:07Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-20T23:36:07Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-20T23:36:07Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-23T05:20:20Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-23T05:20:20Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-23T05:20:20Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-23T07:00:16Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-23T07:00:16Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-23T07:00:16Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-23T09:53:30Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-23T09:53:30Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-23T09:53:30Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-23T11:35:35Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-23T11:35:35Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-23T11:35:35Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-23T20:58:35Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-23T20:58:35Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-23T20:58:35Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-24T00:27:13Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-24T00:27:13Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-24T00:27:13Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-25T06:20:54Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-25T06:20:54Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-25T06:20:54Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-25T11:27:45Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-25T11:27:45Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-25T11:27:45Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-25T22:26:07Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-25T22:26:07Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-25T22:26:07Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-26T05:50:11Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-26T05:50:11Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-26T05:50:11Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-26T10:52:25Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-26T10:52:25Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-26T10:52:25Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |

## Verification per Audit

| Audit (UTC)          | Repo                             |     flake_rate | patch_to_verdict_seconds_median |
| -------------------- | -------------------------------- | -------------: | ------------------------------: |
| 2026-12-13T21:41:32Z | holon-agentic-coder              |   NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-13T21:41:32Z | holon-agentic-coder-ref-metadata |    0.0 (0/102) |                           28.0s |
| 2026-12-13T21:41:32Z | holon-coherence                  |   NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-14T04:44:03Z | holon-agentic-coder              |    0.0 (0/980) |                           84.0s |
| 2026-12-14T04:44:03Z | holon-coherence                  |    0.0 (0/588) |                           75.0s |
| 2026-12-14T04:44:03Z | local-llm-eval                   |    0.0 (0/129) |                           21.0s |
| 2026-12-16T13:18:05Z | holon-agentic-coder              |    0.0 (0/894) |                           88.0s |
| 2026-12-16T13:18:05Z | holon-agentic-coder-ref-metadata |    0.0 (0/112) |                           39.0s |
| 2026-12-16T13:18:05Z | holon-coherence                  |    0.0 (0/587) |                           68.0s |
| 2026-12-17T00:48:28Z | audit-2026-12-17                 |    0.0 (0/112) |                           80.0s |
| 2026-12-17T00:48:28Z | holon-agentic-coder              |    0.0 (0/875) |                           80.0s |
| 2026-12-17T00:48:28Z | holon-coherence                  |    0.0 (0/585) |                           66.5s |
| 2026-12-17T07:05:00Z | harness-audit-now                |    0.0 (0/111) |                           82.0s |
| 2026-12-17T07:05:00Z | holon-agentic-coder              |    0.0 (0/874) |                           80.5s |
| 2026-12-17T07:05:00Z | holon-coherence                  |    0.0 (0/585) |                           66.5s |
| 2026-12-17T13:56:51Z | audit-2026-12-17T13-56-46Z       |    0.0 (0/112) |                           82.0s |
| 2026-12-17T13:56:51Z | holon-agentic-coder              |    0.0 (0/874) |                           81.0s |
| 2026-12-17T13:56:51Z | holon-coherence                  |    0.0 (0/586) |                           66.5s |
| 2026-12-17T22:49:31Z | holon-agentic-coder              |    0.0 (0/868) |                           99.0s |
| 2026-12-17T22:49:31Z | holon-agentic-coder-ref-metadata |    0.0 (0/106) |                           81.0s |
| 2026-12-17T22:49:31Z | holon-coherence                  |    0.0 (0/586) |                           66.5s |
| 2026-12-17T23:28:14Z | holon-agentic-coder              |    0.0 (0/871) |                           96.0s |
| 2026-12-17T23:28:14Z | holon-agentic-coder-ref-metadata |    0.0 (0/104) |                           80.5s |
| 2026-12-17T23:28:14Z | holon-coherence                  |    0.0 (0/586) |                           66.5s |
| 2026-12-18T00:29:00Z | holon-agentic-coder              |    0.0 (0/872) |                           93.0s |
| 2026-12-18T00:29:00Z | holon-agentic-coder-ref-metadata |    0.0 (0/102) |                           82.5s |
| 2026-12-18T00:29:00Z | holon-coherence                  |    0.0 (0/586) |                           66.5s |
| 2026-12-18T02:46:02Z | holon-agentic-coder              |    0.0 (0/845) |                          365.0s |
| 2026-12-18T02:46:02Z | holon-agentic-coder-ref-metadata |     0.0 (0/96) |                           86.0s |
| 2026-12-18T02:46:02Z | holon-coherence                  |    0.0 (0/586) |                           66.5s |
| 2026-12-18T03:52:05Z | holon-agentic-coder              |    0.0 (0/859) |                          131.5s |
| 2026-12-18T03:52:05Z | holon-agentic-coder-ref-metadata |    0.0 (0/100) |                           88.0s |
| 2026-12-18T03:52:05Z | holon-coherence                  |    0.0 (0/586) |                           66.5s |
| 2026-12-18T09:25:24Z | holon-agentic-coder              |    0.0 (0/852) |                          129.0s |
| 2026-12-18T09:25:24Z | holon-agentic-coder-ref-metadata |    0.0 (0/100) |                           88.0s |
| 2026-12-18T09:25:24Z | holon-coherence                  |    0.0 (0/594) |                           66.5s |
| 2026-12-18T22:14:37Z | holon-agentic-coder              | 0.0011 (1/872) |                          224.5s |
| 2026-12-18T22:14:37Z | holon-agentic-coder-ref-metadata |    0.0 (0/104) |                           89.0s |
| 2026-12-18T22:14:37Z | holon-coherence                  |    0.0 (0/609) |                           66.5s |
| 2026-12-19T02:12:58Z | holon-agentic-coder              |    0.0 (0/864) |                          323.5s |
| 2026-12-19T02:12:58Z | holon-agentic-coder-ref-metadata |    0.0 (0/104) |                           90.5s |
| 2026-12-19T02:12:58Z | holon-coherence                  |    0.0 (0/609) |                           66.5s |
| 2026-12-19T10:02:30Z | holon-agentic-coder              |    0.0 (0/848) |                          191.0s |
| 2026-12-19T10:02:30Z | holon-agentic-coder-ref-metadata |    0.0 (0/108) |                           92.0s |
| 2026-12-19T10:02:30Z | holon-coherence                  |    0.0 (0/610) |                           66.5s |
| 2026-12-19T13:15:47Z | holon-agentic-coder              |    0.0 (0/867) |                          183.0s |
| 2026-12-19T13:15:47Z | holon-agentic-coder-ref-metadata |    0.0 (0/108) |                           91.0s |
| 2026-12-19T13:15:47Z | holon-coherence                  |    0.0 (0/610) |                           59.5s |
| 2026-12-20T13:38:23Z | holon-agentic-coder              |    0.0 (0/872) |                          195.0s |
| 2026-12-20T13:38:23Z | holon-agentic-coder-ref-metadata |    0.0 (0/114) |                           89.0s |
| 2026-12-20T13:38:23Z | holon-coherence                  | 0.0016 (1/611) |                           53.0s |
| 2026-12-20T23:36:07Z | holon-agentic-coder              |    0.0 (0/910) |                          102.5s |
| 2026-12-20T23:36:07Z | holon-agentic-coder-ref-metadata |    0.0 (0/112) |                           88.0s |
| 2026-12-20T23:36:07Z | holon-coherence                  | 0.0016 (1/610) |                           52.5s |
| 2026-12-23T05:20:20Z | holon-agentic-coder              |    0.0 (0/871) |                          100.5s |
| 2026-12-23T05:20:20Z | holon-agentic-coder-ref-metadata | 0.0091 (1/110) |                           90.5s |
| 2026-12-23T05:20:20Z | holon-coherence                  | 0.0016 (1/611) |                           52.5s |
| 2026-12-23T07:00:16Z | holon-agentic-coder              |    0.0 (0/877) |                          103.5s |
| 2026-12-23T07:00:16Z | holon-agentic-coder-ref-metadata | 0.0091 (1/110) |                           92.5s |
| 2026-12-23T07:00:16Z | holon-coherence                  | 0.0016 (1/611) |                           52.5s |
| 2026-12-23T09:53:30Z | holon-agentic-coder              |    0.0 (0/893) |                          111.0s |
| 2026-12-23T09:53:30Z | holon-agentic-coder-ref-metadata | 0.0094 (1/106) |                           88.5s |
| 2026-12-23T09:53:30Z | holon-coherence                  | 0.0016 (1/611) |                           52.5s |
| 2026-12-23T11:35:35Z | holon-agentic-coder              |    0.0 (0/914) |                          111.0s |
| 2026-12-23T11:35:35Z | holon-agentic-coder-ref-metadata |    0.0 (0/108) |                           90.5s |
| 2026-12-23T11:35:35Z | holon-coherence                  | 0.0016 (1/611) |                           52.5s |
| 2026-12-23T20:58:35Z | holon-agentic-coder              |    0.0 (0/920) |                          116.0s |
| 2026-12-23T20:58:35Z | holon-agentic-coder-ref-metadata |    0.0 (0/110) |                           91.5s |
| 2026-12-23T20:58:35Z | holon-coherence                  | 0.0016 (1/611) |                           52.5s |
| 2026-12-24T00:27:13Z | holon-agentic-coder              |    0.0 (0/915) |                          119.5s |
| 2026-12-24T00:27:13Z | holon-agentic-coder-ref-metadata |    0.0 (0/106) |                           92.0s |
| 2026-12-24T00:27:13Z | holon-coherence                  | 0.0016 (1/611) |                           52.5s |
| 2026-12-25T06:20:54Z | holon-agentic-coder              |    0.0 (0/910) |                          284.0s |
| 2026-12-25T06:20:54Z | holon-agentic-coder-ref-metadata |    0.0 (0/106) |                           95.5s |
| 2026-12-25T06:20:54Z | holon-coherence                  |    0.0 (0/621) |                           47.5s |
| 2026-12-25T11:27:45Z | holon-agentic-coder              |    0.0 (0/906) |                          477.0s |
| 2026-12-25T11:27:45Z | holon-agentic-coder-ref-metadata |    0.0 (0/106) |                           97.0s |
| 2026-12-25T11:27:45Z | holon-coherence                  |    0.0 (0/616) |                           47.5s |
| 2026-12-25T22:26:07Z | holon-agentic-coder              |    0.0 (0/909) |                          723.0s |
| 2026-12-25T22:26:07Z | holon-agentic-coder-ref-metadata |    0.0 (0/106) |                           97.5s |
| 2026-12-25T22:26:07Z | holon-coherence                  |    0.0 (0/613) |                           52.5s |
| 2026-12-26T05:50:11Z | holon-agentic-coder              |    0.0 (0/885) |                          770.0s |
| 2026-12-26T05:50:11Z | holon-agentic-coder-ref-metadata |    0.0 (0/108) |                           97.5s |
| 2026-12-26T05:50:11Z | holon-coherence                  |    0.0 (0/601) |                           53.0s |
| 2026-12-26T10:52:25Z | holon-agentic-coder              |    0.0 (0/925) |                         1018.0s |
| 2026-12-26T10:52:25Z | holon-agentic-coder-ref-metadata |    0.0 (0/112) |                           98.0s |
| 2026-12-26T10:52:25Z | holon-coherence                  |    0.0 (0/611) |                           59.5s |

## Slow Improvement Flags (>2 Attempts Without Large Increments)

- `holon-agentic-coder` `issue:holon-agentic-coder#113`: issue holon-agentic-coder#113 has 3 attempts across 1 cut(s)
  with 1 merged and 0 large increments (2.51h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#1765`: issue holon-agentic-coder#1765 has 3 attempts across 1 cut(s)
  with 0 merged and 0 large increments (0.02h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#194`: issue holon-agentic-coder#194 has 7 attempts across 1 cut(s)
  with 1 merged and 0 large increments (2.42h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#1976`: issue holon-agentic-coder#1976 has 14 attempts across 1 cut(s)
  with 1 merged and 0 large increments (10.03h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#2032`: issue holon-agentic-coder#2032 has 10 attempts across 2 cut(s)
  with 0 merged and 0 large increments (18.43h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#2039`: issue holon-agentic-coder#2039 has 3 attempts across 1 cut(s)
  with 1 merged and 0 large increments (2.35h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#2053`: issue holon-agentic-coder#2053 has 5 attempts across 1 cut(s)
  with 1 merged and 0 large increments (6.14h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#2056`: issue holon-agentic-coder#2056 has 4 attempts across 1 cut(s)
  with 0 merged and 0 large increments (3.05h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#2088`: issue holon-agentic-coder#2088 has 6 attempts across 1 cut(s)
  with 0 merged and 0 large increments (4.47h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#2099`: issue holon-agentic-coder#2099 has 3 attempts across 1 cut(s)
  with 0 merged and 0 large increments (10.7h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#2117`: issue holon-agentic-coder#2117 has 5 attempts across 1 cut(s)
  with 0 merged and 0 large increments (13.89h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#2128`: issue holon-agentic-coder#2128 has 17 attempts across 1 cut(s)
  with 0 merged and 0 large increments (10.72h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#2132`: issue holon-agentic-coder#2132 has 3 attempts across 1 cut(s)
  with 1 merged and 0 large increments (3.34h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#2166`: issue holon-agentic-coder#2166 has 6 attempts across 1 cut(s)
  with 0 merged and 0 large increments (11.78h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#2167`: issue holon-agentic-coder#2167 has 3 attempts across 1 cut(s)
  with 0 merged and 0 large increments (0.7h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#837`: issue holon-agentic-coder#837 has 15 attempts across 4 cut(s)
  with 3 merged and 0 large increments (4.58h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#883`: issue holon-agentic-coder#883 has 3 attempts across 2 cut(s)
  with 0 merged and 0 large increments (0.66h slot time)
- `holon-agentic-coder` `metric:agent_loop.knowledge.pending_fragment_files`:
  agent_loop.knowledge.pending_fragment_files took 8 improvement attempts (1482 -> 94, target 0) with 2 small and 6
  large increments
- `holon-coherence` `issue:holon-coherence#106`: issue holon-coherence#106 has 3 attempts across 1 cut(s) with 0 merged
  and 0 large increments (0.0h slot time)
- `holon-coherence` `issue:holon-coherence#360`: issue holon-coherence#360 has 7 attempts across 1 cut(s) with 0 merged
  and 0 large increments (1.91h slot time)
- `holon-coherence` `issue:holon-coherence#375`: issue holon-coherence#375 has 4 attempts across 1 cut(s) with 0 merged
  and 0 large increments (3.15h slot time)
- `holon-coherence` `issue:holon-coherence#933`: issue holon-coherence#933 has 6 attempts across 1 cut(s) with 0 merged
  and 0 large increments (0.29h slot time)

## 12-Aspect Signals: `holon-agentic-coder`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | Target                        |
| ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=10, unimported=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=896 (128543L), >200=248, >350=0, over=0, orphaned=0, stale=0, wrappers=33, ratchet_wrappers=0/8248 (0.0%)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=15, max_nesting=4, noqa=21                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=41, sys_exit=72                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=2185, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=1018 (274654L, 12954 tests), unittest=0, >900L=0; flake_rate=0.0 (0/925), patch_to_verdict_seconds_median=1018.0s                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=148, silent_pass=0, unlogged_broad=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=0, skip_review_mentions=0, touch_precision=0.948                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, chrono_hist=0, pending=94f/2861r, kb=648, wisdom=9                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=7, cals=1118, ev_err_med=8.38, bug_drag=23, size_cal_err(s/m/l)=3.98/9.425/18.62, entropy_risk_corr=0.216, pass@1=0.836735 (41/49), slow_improvements=18 (issue:holon-agentic-coder#113, issue:holon-agentic-coder#1765, issue:holon-agentic-coder#194, issue:holon-agentic-coder#1976, issue:holon-agentic-coder#2032)                                                                                                                                                                                                                                                                                                                                                                                                                 | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=1239.6s, tokens_med=1052806.0 (455/1118, 40.7%), diff_med=405.5; tool_fail_rate=0.0029 (14/4816 calls, 63/1046 executions); ev_per_slot_h=16.57 (s/m/l=26.629/20.294/9.71; normalised 0.406) over 844 attempts, halt=0.377 (s/m/l=0.239/0.455/0.833), resume=0.32, recut=0.043, review_iters(logs)=2.0 (window 7.0; consensus_posted 1.0), queue_min(window)=NOT_MEASURED (n=0, longest NOT_MEASURED; all NOT_MEASURED), ready_to_queue_min(window)=NOT_MEASURED (all NOT_MEASURED), s4_ci_wait_h(window)=2.09 (macOS 0.15, other 1.94, unattributed 0.0; macOS share 0.07 over 34 waits); idle_slot_h=11.13/40.27 (27.6%, empty_min=0, over_cap_min=0, cap=8); orchestrator_tokens_per_pr=in:0.0, cache:0.0, out:0.0, turns:0.0; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `slice_merge_queue_wait_median`: NOT_MEASURED: no merged flow PR of this repository in the audit window carries the
  event
- `slice_merge_queue_wait_median_all`: NOT_MEASURED: no merged flow PR of this repository in the audit window carries
  the event
- `slice_ready_to_queue_median`: NOT_MEASURED: no merged flow PR of this repository in the audit window carries the
  event
- `slice_ready_to_queue_median_all`: NOT_MEASURED: no merged flow PR of this repository in the audit window carries the
  event

## 12-Aspect Signals: `holon-coherence`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | Target                        |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=10, unimported=2                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=140 (16363L), >200=12, >350=2, over=0, orphaned=0, stale=0, wrappers=43, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=14, max_nesting=4, noqa=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=6, sys_exit=12                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=83, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=136 (37564L, 1942 tests), unittest=0, >900L=4; flake_rate=0.0 (0/611), patch_to_verdict_seconds_median=59.5s                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=5, silent_pass=0, unlogged_broad=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=13, skip_review_mentions=0, touch_precision=0.986                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, chrono_hist=16, pending=48f/777r, kb=99, wisdom=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=169, ev_err_med=0.59, bug_drag=0, size_cal_err(s/m/l)=1.042/1.905/0.35, entropy_risk_corr=-0.177, pass@1=0.907407 (49/54), slow_improvements=4 (issue:holon-coherence#106, issue:holon-coherence#360, issue:holon-coherence#375, issue:holon-coherence#933)                                                                                                                                                                                                                                                                                                                                                                                                                 | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=272.6s, tokens_med=626087.0 (59/169, 34.9%), diff_med=321.0; tool_fail_rate=0.0 (0/277 calls, 9/168 executions); ev_per_slot_h=3.47 (s/m/l=8.007/5.561/-0.419; normalised 0.891) over 65 attempts, halt=0.444 (s/m/l=0.231/0.5/0.333), resume=0.481, recut=0.1, review_iters(logs)=3.0 (window NOT_MEASURED; consensus_posted 1.0), queue_min(window)=NOT_MEASURED (n=0, longest NOT_MEASURED; all 17.4), ready_to_queue_min(window)=NOT_MEASURED (all 21.0), s4_ci_wait_h(window)=0.06 (macOS 0.0, other 0.06, unattributed 0.0; macOS share 0.0 over 3 waits); idle_slot_h=11.32/40.53 (27.9%, empty_min=0, over_cap_min=0, cap=8); orchestrator_tokens_per_pr=NOT_MEASURED; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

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
- `target_shallow_wrapper_ratchet`: NOT_MEASURED: scripts/check_shallow_wrappers.py not present in repository

## 12-Aspect Signals: `holon-agentic-coder-ref-metadata`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | Target                        |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=0, unimported=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=203 (41097L), >200=90, >350=1, budgets=NOT_MEASURED, wrappers=163, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=202, max_nesting=7, noqa=10                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=20, sys_exit=87                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=75, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=131 (29307L, 1387 tests), unittest=0, >900L=0; flake_rate=0.0 (0/112), patch_to_verdict_seconds_median=98.0s                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=10, silent_pass=0, unlogged_broad=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=6, skip_review_mentions=0, touch_precision=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | knowledge=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=NOT_MEASURED, size_cal_err(s/m/l)=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED, entropy_risk_corr=NOT_MEASURED, pass@1=NOT_MEASURED, slow_improvements=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | tokens=NOT_MEASURED, dur=NOT_MEASURED; tool_fail_rate=NOT_MEASURED; ev_per_slot_h=NOT_MEASURED (s/m/l=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED; normalised NOT_MEASURED) over 0 attempts, halt=NOT_MEASURED (s/m/l=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED), resume=NOT_MEASURED, recut=NOT_MEASURED, review_iters(logs)=NOT_MEASURED (window NOT_MEASURED; consensus_posted NOT_MEASURED), queue_min(window)=NOT_MEASURED (n=NOT_MEASURED, longest NOT_MEASURED; all NOT_MEASURED), ready_to_queue_min(window)=NOT_MEASURED (all NOT_MEASURED), s4_ci_wait_h(window)=NOT_MEASURED; idle_slot_h=11.32/40.53 (27.9%, empty_min=0, over_cap_min=0, cap=8); orchestrator_tokens_per_pr=NOT_MEASURED; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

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

## Score Movers by Merge

The target merges since the last audit are `holon-agentic-coder#2149`, `#2173`, `#2182`, `#2187` and `#2190`; Coherence
had none.

- Aspect 12 (HAC 7.6 to 7.0, Coherence 7.4 to 6.7, harness 9.0 to 8.4): the idle share of the slot window rose from
  13.1% to 27.6% at cap 8, which takes about 0.6; the Coherence halt rate rose from 0.407 to 0.444 and takes about 0.2
  more. No single merge sets this.
- HAC Aspect 11 (7.4 to 7.7): slow-improvement flags fell from 21 to 18.
- Coherence Aspect 11 (9.4 to 9.3): slow-improvement flags rose from 3 to 4 (`holon-coherence#375`, not yet merged).
- HAC Aspect 6 (8.4 to 8.3) and Aspect 9 (9.8 to 9.7): rounding movements from one more shallow wrapper (32 to 33) and
  touch-set precision 0.951 to 0.948.

## Threshold Findings

- `holon-coherence` files_over_350=2: covered by `holon-coherence#364`.
- `holon-agentic-coder-ref-metadata` files_over_350=1: covered by `holon-agentic-coder-ref-metadata#350`.
- idle_slot_hours 11.13/40.27 (27.6%): covered by `holon-agentic-coder-ref-metadata#553` (the renderer's match to
  `holon-agentic-coder-ref-metadata#413` is wrong, `holon-agentic-coder-ref-metadata#554`).

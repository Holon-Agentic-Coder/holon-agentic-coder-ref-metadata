# Ecosystem Audit Report (2026-12-24T00:27:13Z)

- **Target**: `9.5+ / 10` per aspect (**advisory only**; latch first, no hard fail yet)
- **Repositories audited**: 3

## Deterministic 12-Aspect Scorecard

| #   | Aspect                                                  | HAC (vs ecosystem-audit-report-2026-12-23T20-58-35Z.md) | COH (vs ecosystem-audit-report-2026-12-23T20-58-35Z.md) | Harness (vs ecosystem-audit-report-2026-12-23T20-58-35Z.md) |
| --- | ------------------------------------------------------- | ------------------------------------------------------- | ------------------------------------------------------- | ----------------------------------------------------------- |
| 1   | Clean Architecture & Layer Boundaries                   | 9.9 (=)                                                 | 9.8 (=)                                                 | 10.0 (=)                                                    |
| 2   | Modularity, Cohesion & File Sizing                      | 9.9 (=)                                                 | 8.8 (=)                                                 | 8.3 (=)                                                     |
| 3   | Complexity & Control Flow                               | 10.0 (=)                                                | 10.0 (=)                                                | 0.0 (=)                                                     |
| 4   | Clean Code & Idiomatic Python                           | 10.0 (=)                                                | 10.0 (=)                                                | 10.0 (=)                                                    |
| 5   | Intention-Revealing & Self-Doc Code                     | 10.0 (=)                                                | 10.0 (=)                                                | 10.0 (=)                                                    |
| 6   | Extensibility & Plug-in Seams                           | 8.5 (=)                                                 | 8.1 (=)                                                 | 8.0 (=)                                                     |
| 7   | Testability, Verification & Determinism                 | 10.0 (=)                                                | 10.0 (=)                                                | 10.0 (=)                                                    |
| 8   | Error Handling, Resilience & Failure Modes              | 10.0 (+0.5)                                             | 10.0 (+0.1)                                             | 10.0 (+0.1)                                                 |
| 9   | Security, Isolation, Blast Radius & Guardrail Integrity | 9.8 (=)                                                 | 10.0 (=)                                                | 9.7 (=)                                                     |
| 10  | Observability, Provenance & Knowledge Retention         | 10.0 (=)                                                | 10.0 (=)                                                | 7.0 (=)                                                     |
| 11  | Self-Improvement Efficacy & Non-Regression              | 8.6 (=)                                                 | 9.5 (=)                                                 | 9.5 (=)                                                     |
| 12  | Agent Loop Efficiency & Inference Economics             | 7.3 (+1.7)                                              | 7.6 (+1.8)                                              | 8.3 (+1.8)                                                  |
|     | **Mean (12 aspects)**                                   | **9.50 (+0.18)**                                        | **9.48 (+0.15)**                                        | **8.40 (+0.16)**                                            |

- Aspect 8 formula changed 2026-12-23: it scores unlogged broad except handlers (0.5 each) instead of the broad_except
  count, so its earlier scores and the means that include them are not directly comparable. Former formula
  (`aspect_8_legacy_broad_except_score`): HAC 9.5, COH 9.9, Harness 9.9.

## Snapshot Metrics

| Metric                                                    |                            holon-agentic-coder |                     holon-coherence | holon-agentic-coder-ref-metadata |
| --------------------------------------------------------- | ---------------------------------------------: | ----------------------------------: | -------------------------------: |
| Commit                                                    |                    `3c5cc5e8e` (`origin/main`) |         `bcaadd141` (`origin/main`) |      `12dfa2ea5` (`origin/main`) |
| Source files / LOC                                        |                                  781 / 107,953 |                        124 / 14,424 |                     199 / 39,910 |
| Return-typed %                                            |                                         100.0% |                              100.0% |                           100.0% |
| Files >200L / >350L / >400L                               |                                    200 / 0 / 0 |                          12 / 0 / 0 |                       87 / 1 / 1 |
| Max CC / Max nesting                                      |                                         15 / 4 |                              14 / 4 |                          201 / 7 |
| Import cycles                                             |                                              0 |                                   0 |                                0 |
| Shallow wrappers (audit AST)                              |                                      23 (0.3%) |                           43 (4.7%) |                       155 (6.3%) |
| Shallow wrappers (target ratchet script: count/functions) |                                  0/6846 (0.0%) |                        NOT_MEASURED |                     NOT_MEASURED |
| Bare / broad / silent except                              |                                    0 / 147 / 0 |                           0 / 5 / 0 |                       0 / 10 / 0 |
| Unlogged broad except                                     |                                              0 |                                   0 |                                0 |
| Docstrings / `# why:` / prose                             |                                   0 / 1679 / 0 |                          0 / 46 / 0 |                       0 / 69 / 0 |
| Tests (`test_*` / LOC / unittest)                         |                           11,051 / 229,258 / 0 |                  1,629 / 31,422 / 0 |               1,344 / 28,535 / 0 |
| Budgets (over / orphaned / stale)                         |                                      0 / 0 / 0 |                           0 / 0 / 0 |                     NOT_MEASURED |
| Pending fragments (files / rows)                          |                                       40 / 439 |                            21 / 174 |                     NOT_MEASURED |
| Held-out pass@1                                           |                       0.836735 (41/49), open 8 |            0.907407 (49/54), open 5 |                     NOT_MEASURED |
| CI flake rate                                             |                                    0.0 (0/915) |                      0.0016 (1/611) |                      0.0 (0/106) |
| Patch-to-verdict latency (median)                         |                                         119.5s |                               52.5s |                            92.0s |
| Slow improvements (>2 attempts, small increments)         |                                              9 |                                   2 |                                0 |
| Idle slot-hours (window)                                  |                             8.28/27.73 (29.9%) |                   8.48/28.0 (30.3%) |                8.47/28.0 (30.2%) |
| Orchestrator tokens / merged PR                           | in:132199.2 cache:782095.0 out:10634.8 (10.5t) |                        NOT_MEASURED |                     NOT_MEASURED |
| Tool-call failure rate (measured/total executions)        |      0.0023 (10/4365 calls, 57/975 executions) | 0.0 (0/203 calls, 8/159 executions) |                     NOT_MEASURED |
| Reverts in window                                         |                                           0/50 |                                0/50 |                             0/50 |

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

## Slow Improvement Flags (>2 Attempts Without Large Increments)

- `holon-agentic-coder` `issue:holon-agentic-coder#113`: issue holon-agentic-coder#113 has 3 attempts across 1 cut(s)
  with 1 merged and 0 large increments (2.51h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#1765`: issue holon-agentic-coder#1765 has 3 attempts across 1 cut(s)
  with 0 merged and 0 large increments (0.02h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#1851`: issue holon-agentic-coder#1851 has 9 attempts across 1 cut(s)
  with 0 merged and 0 large increments (1.0h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#1865`: issue holon-agentic-coder#1865 has 4 attempts across 1 cut(s)
  with 0 merged and 0 large increments (0.38h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#194`: issue holon-agentic-coder#194 has 7 attempts across 1 cut(s)
  with 1 merged and 0 large increments (2.42h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#1977`: issue holon-agentic-coder#1977 has 8 attempts across 3 cut(s)
  with 0 merged and 0 large increments (5.08h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#837`: issue holon-agentic-coder#837 has 15 attempts across 4 cut(s)
  with 3 merged and 0 large increments (4.58h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#883`: issue holon-agentic-coder#883 has 3 attempts across 2 cut(s)
  with 0 merged and 0 large increments (0.66h slot time)
- `holon-agentic-coder` `metric:agent_loop.knowledge.pending_fragment_files`:
  agent_loop.knowledge.pending_fragment_files took 7 improvement attempts (1482 -> 40, target 0) with 2 small and 5
  large increments
- `holon-coherence` `issue:holon-coherence#106`: issue holon-coherence#106 has 3 attempts across 1 cut(s) with 0 merged
  and 0 large increments (0.0h slot time)
- `holon-coherence` `issue:holon-coherence#933`: issue holon-coherence#933 has 6 attempts across 1 cut(s) with 0 merged
  and 0 large increments (0.29h slot time)

## 12-Aspect Signals: `holon-agentic-coder`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | Target                        |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=10, unimported=1                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=781 (107953L), >200=200, >350=0, over=0, orphaned=0, stale=0, wrappers=23, ratchet_wrappers=0/6846 (0.0%)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=15, max_nesting=4, noqa=21                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=40, sys_exit=70                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=1679, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=903 (229258L, 11051 tests), unittest=0, >900L=0; flake_rate=0.0 (0/915), patch_to_verdict_seconds_median=119.5s                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=147, silent_pass=0, unlogged_broad=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=2, skip_review_mentions=0, touch_precision=0.955                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, chrono_hist=0, pending=40f/439r, kb=645, wisdom=9                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=1017, ev_err_med=8.14, bug_drag=23, size_cal_err(s/m/l)=3.8/12.692/19.94, entropy_risk_corr=0.191, pass@1=0.836735 (41/49), slow_improvements=9 (issue:holon-agentic-coder#113, issue:holon-agentic-coder#1765, issue:holon-agentic-coder#1851, issue:holon-agentic-coder#1865, issue:holon-agentic-coder#194)                                                                                                                                                                                                                                                                                                                                                                                                                            | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=1182.5s, tokens_med=829436.0 (360/1017, 35.4%), diff_med=381.0; tool_fail_rate=0.0023 (10/4365 calls, 57/975 executions); ev_per_slot_h=22.948 (s/m/l=28.952/31.099/13.68; normalised 0.578) over 607 attempts, halt=0.3 (s/m/l=0.21/0.3/0.75), resume=0.266, recut=0.039, review_iters(logs)=2.0 (window 2.5; consensus_posted 1.0), queue_min(window)=NOT_MEASURED (n=0, longest NOT_MEASURED; all NOT_MEASURED), ready_to_queue_min(window)=NOT_MEASURED (all NOT_MEASURED), s4_ci_wait_h(window)=0.66 (macOS 0.05, other 0.62, unattributed 0.0; macOS share 0.069 over 13 waits); idle_slot_h=8.28/27.73 (29.9%, empty_min=1, over_cap_min=88, cap=8); orchestrator_tokens_per_pr=in:132199.2, cache:782095.0, out:10634.8, turns:10.5; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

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

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | Target                        |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=10, unimported=2                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=124 (14424L), >200=12, >350=0, over=0, orphaned=0, stale=0, wrappers=43, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=14, max_nesting=4, noqa=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=6, sys_exit=12                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=46, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=125 (31422L, 1629 tests), unittest=0, >900L=0; flake_rate=0.0016 (1/611), patch_to_verdict_seconds_median=52.5s                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=5, silent_pass=0, unlogged_broad=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=13, skip_review_mentions=0, touch_precision=0.992                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, chrono_hist=16, pending=21f/174r, kb=98, wisdom=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=154, ev_err_med=0.555, bug_drag=0, size_cal_err(s/m/l)=0.837/0.129/0.35, entropy_risk_corr=-0.278, pass@1=0.907407 (49/54), slow_improvements=2 (issue:holon-coherence#106, issue:holon-coherence#933)                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=254.8s, tokens_med=396077.0 (44/154, 28.6%), diff_med=300.5; tool_fail_rate=0.0 (0/203 calls, 8/159 executions); ev_per_slot_h=2.671 (s/m/l=5.477/-0.66/-0.419; normalised 1.402) over 31 attempts, halt=0.235 (s/m/l=0.1/0.0/0.333), resume=0.294, recut=0.143, review_iters(logs)=2.0 (window NOT_MEASURED; consensus_posted 1.0), queue_min(window)=NOT_MEASURED (n=0, longest NOT_MEASURED; all 17.4), ready_to_queue_min(window)=NOT_MEASURED (all 21.0), s4_ci_wait_h(window)=NOT_MEASURED; idle_slot_h=8.48/28.0 (30.3%, empty_min=1, over_cap_min=88, cap=8); orchestrator_tokens_per_pr=NOT_MEASURED; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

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

## 12-Aspect Signals: `holon-agentic-coder-ref-metadata`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | Target                        |
| ---------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=0, unimported=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=199 (39910L), >200=87, >350=1, budgets=NOT_MEASURED, wrappers=155, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=201, max_nesting=7, noqa=10                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=20, sys_exit=86                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=69, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=128 (28535L, 1344 tests), unittest=0, >900L=0; flake_rate=0.0 (0/106), patch_to_verdict_seconds_median=92.0s                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=10, silent_pass=0, unlogged_broad=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=3, skip_review_mentions=0, touch_precision=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | knowledge=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=8, cals=NOT_MEASURED, size_cal_err(s/m/l)=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED, entropy_risk_corr=NOT_MEASURED, pass@1=NOT_MEASURED, slow_improvements=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | tokens=NOT_MEASURED, dur=NOT_MEASURED; tool_fail_rate=NOT_MEASURED; ev_per_slot_h=NOT_MEASURED (s/m/l=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED; normalised NOT_MEASURED) over 0 attempts, halt=NOT_MEASURED (s/m/l=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED), resume=NOT_MEASURED, recut=NOT_MEASURED, review_iters(logs)=NOT_MEASURED (window NOT_MEASURED; consensus_posted NOT_MEASURED), queue_min(window)=NOT_MEASURED (n=NOT_MEASURED, longest NOT_MEASURED; all NOT_MEASURED), ready_to_queue_min(window)=NOT_MEASURED (all NOT_MEASURED), s4_ci_wait_h(window)=NOT_MEASURED; idle_slot_h=8.47/28.0 (30.2%, empty_min=1, over_cap_min=88, cap=8); orchestrator_tokens_per_pr=NOT_MEASURED; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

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

## Threshold Findings

- `harness` idle_slot_hours=8.28/27.73 (29.9%): the renderer matches `holon-agentic-coder-ref-metadata#413`, which is
  the wrong issue (meta#554); recorded on meta#553 (cap handling: meta#369).
- `holon-agentic-coder-ref-metadata` files_over_350=1 (`run_holon_flow.py`, 2,199 lines): owned by open meta#350
  (meta#111 was closed as its duplicate); nothing new filed.

## 2026-12-24T00:41:51Z Qualitative review: Aspect 6, Extensibility and plug-in seams (holon-agentic-coder, LLM synthesis)

Opt-in review requested by the maintainer (ecosystem-audit skill section 3) for `holon-agentic-coder#1440`. Read-only,
at `origin/main` 3c5cc5e8e; non-test Python only. Paths are under `apps/sandbox-executor/src/sandbox_executor/` unless
stated. The score stays 8.5.

### Runner-id dispatch sites outside the runner registry: 5

Searches: an AST scan of every non-test `.py` file for comparisons, `match` cases, dict keys, collections and
`startswith`/`get` calls holding a runner id or alias, then a text search for quoted runner ids outside `runners/`.

| Site                                      | What branches                                                                   |
| :---------------------------------------- | :------------------------------------------------------------------------------ |
| `claude_credential.py:93`                 | `!= "claude"` comparison; the ratchet test exempts the file                     |
| `budget_limits.py:48`                     | membership of `_LONG_THINKING_AGENTS` (antigravity, codex; line 11)             |
| `review_ensemble_isolation.py:78`, `:124` | lookup in `_AGENT_STATES`, keyed by five runner ids (lines 51-74); counted once |
| `flow_observability.py:144`               | membership of `_RUNNERS` (line 19)                                              |
| `turns.py:55` (used at `:85`, `:105`)     | `WRAPPED_AGENT_PROCESS_NAMES = {"codex"}`                                       |

Not counted: the instance registry `agent_runner_variants.py:202-208` (gap 2); `credential_kind(...) == "claude"` at
`preflight.py:75` and `credential_source.py:17` (a capability value from the spec, though the only non-generic kind);
the default ids at `agent_defaults.py:24`, `e2e_harness.py:71` and `launcher/role_dispatch.py:11` (values, not
branches).

Other dispatch kinds:

- CLI command registration: no hand-kept table; `cli/commands/discovery.py:14-28` and `cli/commands/ledger.py:39-43`
  discover modules.
- Stage dispatch: one handler table (`flow/pipeline.py:66-73`), with the stage order restated elsewhere (gap 4).
- Role switches: `launcher/containers.py:293` compares the literal `"intent-creator"`; `launcher/role_dispatch.py:22`,
  `:37` and `launcher/role_session_mounts.py:10` use the constant.
- Reviewer tables: none keyed by runner apart from `_AGENT_STATES` above.
- Config switches: the `mode`, `provider` and `kind` comparisons found are value handling, not plug-in selection.

### The zero-allowance test (PR #1785)

`apps/sandbox-executor/tests/test_runner_id_switch_ratchet.py::test_no_literal_runner_id_switches_outside_runners`
asserts an empty violation list, so it fails when a comparison such as `agent_id == "claude"` is added. Its detector,
run on snippets, reports 1 hit for that line and 0 for each of: the same comparison on a variable named `agent`;
`runner in {"claude"}`; `agent_id in X` for a named literal set; `match agent_id: case "claude"`;
`agent_id.startswith("claude")`; `T.get(agent_id)` on an id-keyed dict; an alias such as `"claude-agent"`. It reads only
the `sandbox_executor` package and exempts `runners/`, `claude_credential.py` and `local_llm.py`. Its count of 0 is
correct for what it matches and does not cover the 5 sites above.

### Seams that exist

- `RunnerSpec` and `RUNNER_SPECS` (`runners/spec.py`, `runners/registry.py:12`), queried through
  `agent_capabilities.py`; defaults, images, tickers and harness markers derive from it.
- `AgentRunner` base class (`agent_runner_base.py:52`) and the instance table `runners`
  (`agent_runner_variants.py:202`).
- Discovered CLI and ledger subcommands.
- Protocols including `GitForge` (`flow/github/forge.py:11`), `CheckpointStore` (`flow/checkpoint_store.py:11`),
  `CardMover`, `FlowLauncher`, `CardLauncher`, `DraftDispatcher` and `JobQueue` (`orchestration/`).
- Tables: `PipelineEngine.STAGE_HANDLERS`, `CHECKPOINT_MIGRATION_REGISTRY`, the held-out benchmark handler maps.

### Largest remaining gaps

|  #  | Gap                                                                                                                         | Next step                                            | Card       |
| :-: | :-------------------------------------------------------------------------------------------------------------------------- | :--------------------------------------------------- | :--------- |
|  1  | The 5 sites above and the test's blind spots                                                                                | move them to `RunnerSpec` fields, widen the detector | `hac#2005` |
|  2  | Second runner table, and pi-specific local-model preparation behind a generic capability (`launcher/containers.py:256-290`) | derive both from the spec                            | `hac#2006` |
|  3  | Per-runner stream decoding in shared modules (`flow_observability.py:24-26`, `:193-232`; `turn_telemetry.py:295`)           | a decoding Protocol per runner                       | `hac#2007` |
|  4  | Stage order written out in six modules                                                                                      | one definition beside `FlowStage`                    | `hac#2008` |

Deduplication: REST searches of open issues for each module name, `RunnerSpec`, `FlowStage` and "extensibility" found no
card for these. `hac#820` covers only dynamic model discovery, and `hac#876` covers the mount re-export shims.

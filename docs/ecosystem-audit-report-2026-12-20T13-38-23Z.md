# Ecosystem Audit Report (2026-12-20T13:38:23Z)

- **Target**: `9.5+ / 10` per aspect (**advisory only**; latch first, no hard fail yet)
- **Repositories audited**: 3

## Deterministic 12-Aspect Scorecard

| #   | Aspect                                                  | HAC (vs ecosystem-audit-report-2026-12-19T13-15-47Z.md) | COH (vs ecosystem-audit-report-2026-12-19T13-15-47Z.md) | Harness (vs ecosystem-audit-report-2026-12-19T13-15-47Z.md) |
| --- | ------------------------------------------------------- | ------------------------------------------------------- | ------------------------------------------------------- | ----------------------------------------------------------- |
| 1   | Clean Architecture & Layer Boundaries                   | 9.9 (=)                                                 | 9.8 (=)                                                 | 10.0 (=)                                                    |
| 2   | Modularity, Cohesion & File Sizing                      | 9.1 (+1.3)                                              | 8.8 (+0.3)                                              | 8.3 (=)                                                     |
| 3   | Complexity & Control Flow                               | 10.0 (=)                                                | 10.0 (=)                                                | 0.3 (-1.3)                                                  |
| 4   | Clean Code & Idiomatic Python                           | 10.0 (=)                                                | 10.0 (=)                                                | 10.0 (=)                                                    |
| 5   | Intention-Revealing & Self-Doc Code                     | 10.0 (=)                                                | 10.0 (=)                                                | 10.0 (=)                                                    |
| 6   | Extensibility & Plug-in Seams                           | 8.0 (=)                                                 | 8.1 (=)                                                 | 8.0 (=)                                                     |
| 7   | Testability, Verification & Determinism                 | 10.0 (=)                                                | 10.0 (=)                                                | 10.0 (=)                                                    |
| 8   | Error Handling, Resilience & Failure Modes              | 9.5 (=)                                                 | 9.9 (=)                                                 | 9.9 (=)                                                     |
| 9   | Security, Isolation, Blast Radius & Guardrail Integrity | 9.8 (=)                                                 | 10.0 (=)                                                | 9.7 (=)                                                     |
| 10  | Observability, Provenance & Knowledge Retention         | 10.0 (+0.2)                                             | 10.0 (=)                                                | 7.0 (=)                                                     |
| 11  | Self-Improvement Efficacy & Non-Regression              | 8.8 (+0.1)                                              | 9.5 (=)                                                 | 9.5 (=)                                                     |
| 12  | Agent Loop Efficiency & Inference Economics             | 5.7 (-1.1)                                              | 5.8 (-0.9)                                              | 6.5 (-1.0)                                                  |
|     | **Mean (12 aspects)**                                   | **9.23 (+0.04)**                                        | **9.33 (-0.05)**                                        | **8.27 (-0.19)**                                            |

## Snapshot Metrics

| Metric                                                    |                             holon-agentic-coder |                                       holon-coherence | holon-agentic-coder-ref-metadata |
| --------------------------------------------------------- | ----------------------------------------------: | ----------------------------------------------------: | -------------------------------: |
| Commit                                                    |                     `edc2e5a5b` (`origin/main`) |                           `95d7f999c` (`origin/main`) |      `4fb63580c` (`origin/main`) |
| Source files / LOC                                        |                                    721 / 97,549 |                                          124 / 14,417 |                     198 / 39,775 |
| Return-typed %                                            |                                          100.0% |                                                100.0% |                           100.0% |
| Files >200L / >350L / >400L                               |                                     167 / 0 / 0 |                                            12 / 0 / 0 |                       87 / 1 / 1 |
| Max CC / Max nesting                                      |                                          15 / 4 |                                                14 / 4 |                          194 / 7 |
| Import cycles                                             |                                               0 |                                                     0 |                                0 |
| Shallow wrappers (audit AST)                              |                                      237 (3.8%) |                                             43 (4.7%) |                       153 (6.3%) |
| Shallow wrappers (target ratchet script: count/functions) |                                265/6346 (4.18%) |                                          NOT_MEASURED |                     NOT_MEASURED |
| Bare / broad / silent except                              |                                     0 / 145 / 0 |                                             0 / 5 / 0 |                       0 / 12 / 0 |
| Unlogged broad except                                     |                                               1 |                                                     0 |                                3 |
| Docstrings / `# why:` / prose                             |                                    0 / 1453 / 0 |                                            0 / 46 / 0 |                       0 / 65 / 0 |
| Tests (`test_*` / LOC / unittest)                         |                             9,986 / 205,079 / 0 |                                    1,623 / 31,364 / 0 |               1,319 / 28,197 / 0 |
| Budgets (over / orphaned / stale)                         |                                       0 / 0 / 0 |                                             0 / 0 / 0 |                     NOT_MEASURED |
| Pending fragments (files / rows)                          |                                        34 / 340 |                                              18 / 159 |                     NOT_MEASURED |
| Held-out pass@1                                           |                        0.836735 (41/49), open 8 |                              0.907407 (49/54), open 5 |                     NOT_MEASURED |
| CI flake rate                                             |                                     0.0 (0/872) |                                        0.0016 (1/611) |                      0.0 (0/114) |
| Patch-to-verdict latency (median)                         |                                          195.0s |                                                 53.0s |                            89.0s |
| Slow improvements (>2 attempts, small increments)         |                                               7 |                                                     2 |                                0 |
| Idle slot-hours (window)                                  |                           168.77/194.93 (86.6%) |                                 168.85/195.07 (86.6%) |             168.98/195.2 (86.6%) |
| Orchestrator tokens / merged PR                           | in:468406.3 cache:4633797.4 out:19640.0 (31.1t) | in:13148265.0 cache:131230463.0 out:551846.0 (882.0t) |                     NOT_MEASURED |
| Tool-call failure rate (measured/total executions)        |            0.0 (0/676 calls, 13/876 executions) |                   0.0 (0/171 calls, 7/158 executions) |                     NOT_MEASURED |
| Reverts in window                                         |                                            0/50 |                                                  0/50 |                             0/50 |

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

## Slow Improvement Flags (>2 Attempts Without Large Increments)

- `holon-agentic-coder` `issue:holon-agentic-coder#113`: issue holon-agentic-coder#113 has 3 attempts across 1 cut(s)
  with 1 merged and 0 large increments (2.51h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#1655`: issue holon-agentic-coder#1655 has 4 attempts across 1 cut(s)
  with 0 merged and 0 large increments (0.22h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#1719`: issue holon-agentic-coder#1719 has 3 attempts across 1 cut(s)
  with 0 merged and 0 large increments (0.21h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#1720`: issue holon-agentic-coder#1720 has 4 attempts across 1 cut(s)
  with 0 merged and 0 large increments (0.24h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#1742`: issue holon-agentic-coder#1742 has 4 attempts across 1 cut(s)
  with 0 merged and 0 large increments (0.22h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#1765`: issue holon-agentic-coder#1765 has 3 attempts across 1 cut(s)
  with 0 merged and 0 large increments (0.02h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#844`: issue holon-agentic-coder#844 has 3 attempts across 1 cut(s)
  with 1 merged and 0 large increments (0.92h slot time)
- `holon-coherence` `issue:holon-coherence#106`: issue holon-coherence#106 has 3 attempts across 1 cut(s) with 0 merged
  and 0 large increments (0.0h slot time)
- `holon-coherence` `issue:holon-coherence#933`: issue holon-coherence#933 has 6 attempts across 1 cut(s) with 0 merged
  and 0 large increments (0.29h slot time)

## 12-Aspect Signals: `holon-agentic-coder`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | Target                        |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=10, unimported=1                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=721 (97549L), >200=167, >350=0, over=0, orphaned=0, stale=0, wrappers=237, ratchet_wrappers=265/6346 (4.18%)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=15, max_nesting=4, noqa=22                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=40, sys_exit=70                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=1453, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=816 (205079L, 9986 tests), unittest=0, >900L=0; flake_rate=0.0 (0/872), patch_to_verdict_seconds_median=195.0s                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=145, silent_pass=0, unlogged_broad=1                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=4, skip_review_mentions=0, touch_precision=0.956                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, chrono_hist=0, pending=34f/340r, kb=644, wisdom=8                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=2, cals=915, ev_err_med=9.005, bug_drag=23, size_cal_err(s/m/l)=3.8/12.692/27.94, entropy_risk_corr=0.214, pass@1=0.836735 (41/49), slow_improvements=7 (issue:holon-agentic-coder#113, issue:holon-agentic-coder#1655, issue:holon-agentic-coder#1719, issue:holon-agentic-coder#1720, issue:holon-agentic-coder#1742)                                                                                                                                                                                                                                                                                                                                                                                                                            | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=1182.5s, tokens_med=870429.0 (267/915, 29.2%), diff_med=378.0; tool_fail_rate=0.0 (0/676 calls, 13/876 executions); ev_per_slot_h=24.809 (s/m/l=27.164/32.88/16.0; normalised 0.641) over 387 attempts, halt=0.261 (s/m/l=0.198/0.25/1.0), resume=0.261, recut=0.029, review_iters(logs)=2.0 (window 1.0; consensus_posted 1.0), queue_min(window)=NOT_MEASURED (n=0, longest NOT_MEASURED; all NOT_MEASURED), ready_to_queue_min(window)=NOT_MEASURED (all NOT_MEASURED), s4_ci_wait_h(window)=3.68 (macOS 0.17, other 3.51, unattributed 0.0; macOS share 0.046 over 75 waits); idle_slot_h=168.77/194.93 (86.6%, empty_min=755, over_cap_min=0, cap=8); orchestrator_tokens_per_pr=in:468406.3, cache:4633797.4, out:19640.0, turns:31.1; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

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

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | Target                        |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=10, unimported=2                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=124 (14417L), >200=12, >350=0, over=0, orphaned=0, stale=0, wrappers=43, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=14, max_nesting=4, noqa=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=6, sys_exit=12                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=46, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=124 (31364L, 1623 tests), unittest=0, >900L=0; flake_rate=0.0016 (1/611), patch_to_verdict_seconds_median=53.0s                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=5, silent_pass=0, unlogged_broad=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=13, skip_review_mentions=0, touch_precision=0.992                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, chrono_hist=16, pending=18f/159r, kb=98, wisdom=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=153, ev_err_med=0.55, bug_drag=0, size_cal_err(s/m/l)=1.042/0.129/0.35, entropy_risk_corr=-0.3, pass@1=0.907407 (49/54), slow_improvements=2 (issue:holon-coherence#106, issue:holon-coherence#933)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=257.2s, tokens_med=420394.0 (43/153, 28.1%), diff_med=303.0; tool_fail_rate=0.0 (0/171 calls, 7/158 executions); ev_per_slot_h=1.283 (s/m/l=2.884/-0.66/-0.419; normalised 0.979) over 30 attempts, halt=0.25 (s/m/l=0.111/0.0/0.333), resume=0.312, recut=0.154, review_iters(logs)=2.0 (window 5.0; consensus_posted 1.0), queue_min(window)=NOT_MEASURED (n=0, longest NOT_MEASURED; all 17.4), ready_to_queue_min(window)=NOT_MEASURED (all 21.0), s4_ci_wait_h(window)=0.01 (macOS 0.0, other 0.01, unattributed 0.0; macOS share 0.0 over 1 waits); idle_slot_h=168.85/195.07 (86.6%, empty_min=755, over_cap_min=0, cap=8); orchestrator_tokens_per_pr=in:13148265.0, cache:131230463.0, out:551846.0, turns:882.0; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `slice_merge_queue_wait_median`: NOT_MEASURED: no merged flow PR of this repository in the audit window carries the
  event
- `slice_ready_to_queue_median`: NOT_MEASURED: no merged flow PR of this repository in the audit window carries the
  event
- `target_shallow_wrapper_ratchet`: NOT_MEASURED: scripts/check_shallow_wrappers.py not present in repository

## 12-Aspect Signals: `holon-agentic-coder-ref-metadata`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | Target                        |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=0, unimported=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=198 (39775L), >200=87, >350=1, budgets=NOT_MEASURED, wrappers=153, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=194, max_nesting=7, noqa=12                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=20, sys_exit=86                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=65, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=125 (28197L, 1319 tests), unittest=0, >900L=0; flake_rate=0.0 (0/114), patch_to_verdict_seconds_median=89.0s                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=12, silent_pass=0, unlogged_broad=3                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=3, skip_review_mentions=0, touch_precision=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | knowledge=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=9, cals=NOT_MEASURED, size_cal_err(s/m/l)=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED, entropy_risk_corr=NOT_MEASURED, pass@1=NOT_MEASURED, slow_improvements=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | tokens=NOT_MEASURED, dur=NOT_MEASURED; tool_fail_rate=NOT_MEASURED; ev_per_slot_h=NOT_MEASURED (s/m/l=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED; normalised NOT_MEASURED) over 0 attempts, halt=NOT_MEASURED (s/m/l=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED), resume=NOT_MEASURED, recut=NOT_MEASURED, review_iters(logs)=NOT_MEASURED (window NOT_MEASURED; consensus_posted NOT_MEASURED), queue_min(window)=NOT_MEASURED (n=NOT_MEASURED, longest NOT_MEASURED; all NOT_MEASURED), ready_to_queue_min(window)=NOT_MEASURED (all NOT_MEASURED), s4_ci_wait_h(window)=NOT_MEASURED; idle_slot_h=168.98/195.2 (86.6%, empty_min=756, over_cap_min=0, cap=8); orchestrator_tokens_per_pr=NOT_MEASURED; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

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

## Run Findings (2026-12-20 self-improvement audit)

Trigger: fifth-merge count due (latest merges hac#1779, hac#1778, hac#1772, meta#523).

Score trend against the 2026-12-19T13:15:47Z report: HAC 9.23 (+0.04), COH 9.33 (-0.05), harness 8.27 (-0.19). The only
large movers are harness Aspect 3 (0.3, -1.3, max CC 194 from 168) and Aspect 12 on all targets (-0.9 to -1.1, idle
slot-hours 86.6% measured against cap 8). HAC Aspect 2 recovered to 9.1 (+1.3) and Aspect 10 to 10.0.

Findings from this run:

- (a) Post-merge `install_holon` through bare `python3` failed with `ModuleNotFoundError: harness_lock`; only `uv run`
  worked. Already tracked as meta#451 (second occurrence, commented).
- (b) Two concurrent post-merge runs both closed parent hac#1540. New: meta#529 (P1).
- (c) The post-merge prune reported closed issues hac#1753, #1770 and #1771 as unresolved. New: meta#530 (P2).
- Existing issues commented: meta#350 (run_flow CC 194), meta#369 (idle slots, stale cap 8), meta#379 (slow improvements
  HAC 7, COH 2), meta#351 (harness NOT_MEASURED).

Qualitative review was not requested; this routine audit ran scripts only.

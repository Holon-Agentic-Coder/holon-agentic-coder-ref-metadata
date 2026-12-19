# Ecosystem Audit Report (2026-12-19T10:02:30Z)

- **Target**: `9.5+ / 10` per aspect (**advisory only**; latch first, no hard fail yet)
- **Repositories audited**: 3

## Deterministic 12-Aspect Scorecard

| #   | Aspect                                                  | HAC (vs ecosystem-audit-report-2026-12-19T02-12-58Z.md) | COH (vs ecosystem-audit-report-2026-12-19T02-12-58Z.md) | Harness (vs ecosystem-audit-report-2026-12-19T02-12-58Z.md) |
| --- | ------------------------------------------------------- | ------------------------------------------------------- | ------------------------------------------------------- | ----------------------------------------------------------- |
| 1   | Clean Architecture & Layer Boundaries                   | 9.9 (=)                                                 | 9.8 (=)                                                 | 10.0 (=)                                                    |
| 2   | Modularity, Cohesion & File Sizing                      | 7.8 (+0.3)                                              | 8.5 (=)                                                 | 8.3 (=)                                                     |
| 3   | Complexity & Control Flow                               | 10.0 (=)                                                | 10.0 (=)                                                | 1.6 (-0.1)                                                  |
| 4   | Clean Code & Idiomatic Python                           | 10.0 (=)                                                | 10.0 (=)                                                | 10.0 (=)                                                    |
| 5   | Intention-Revealing & Self-Doc Code                     | 10.0 (=)                                                | 10.0 (=)                                                | 10.0 (=)                                                    |
| 6   | Extensibility & Plug-in Seams                           | 8.0 (=)                                                 | 8.1 (=)                                                 | 8.0 (=)                                                     |
| 7   | Testability, Verification & Determinism                 | 10.0 (=)                                                | 10.0 (=)                                                | 10.0 (=)                                                    |
| 8   | Error Handling, Resilience & Failure Modes              | 9.5 (=)                                                 | 9.9 (=)                                                 | 9.9 (=)                                                     |
| 9   | Security, Isolation, Blast Radius & Guardrail Integrity | 9.8 (=)                                                 | 10.0 (=)                                                | 9.7 (=)                                                     |
| 10  | Observability, Provenance & Knowledge Retention         | 9.8 (=)                                                 | 10.0 (=)                                                | 7.0 (=)                                                     |
| 11  | Self-Improvement Efficacy & Non-Regression              | 9.1 (-0.3)                                              | 9.5 (=)                                                 | 9.5 (=)                                                     |
| 12  | Agent Loop Efficiency & Inference Economics             | 6.5 (-1.1)                                              | 6.8 (-1.0)                                              | 7.3 (-1.0)                                                  |
|     | **Mean (12 aspects)**                                   | **9.20 (-0.09)**                                        | **9.38 (-0.09)**                                        | **8.44 (-0.09)**                                            |

## Snapshot Metrics

| Metric                                                    |                         holon-agentic-coder |                                  holon-coherence | holon-agentic-coder-ref-metadata |
| --------------------------------------------------------- | ------------------------------------------: | -----------------------------------------------: | -------------------------------: |
| Commit                                                    |                 `333e67a44` (`origin/main`) |                      `075c02c32` (`origin/main`) |      `49837211d` (`origin/main`) |
| Source files / LOC                                        |                                677 / 92,643 |                                     124 / 14,417 |                     195 / 39,363 |
| Return-typed %                                            |                                      100.0% |                                           100.0% |                           100.0% |
| Files >200L / >350L / >400L                               |                                 163 / 2 / 0 |                                       12 / 0 / 0 |                       87 / 1 / 1 |
| Max CC / Max nesting                                      |                                      15 / 4 |                                           14 / 4 |                          168 / 7 |
| Import cycles                                             |                                           0 |                                                0 |                                0 |
| Shallow wrappers (audit AST)                              |                                  190 (3.3%) |                                        43 (4.7%) |                       149 (6.2%) |
| Shallow wrappers (target ratchet script: count/functions) |                            211/5923 (3.56%) |                                     NOT_MEASURED |                     NOT_MEASURED |
| Bare / broad / silent except                              |                                 0 / 146 / 0 |                                        0 / 5 / 0 |                       0 / 12 / 0 |
| Unlogged broad except                                     |                                           1 |                                                0 |                                3 |
| Docstrings / `# why:` / prose                             |                                0 / 1401 / 0 |                                       0 / 46 / 0 |                       0 / 65 / 0 |
| Tests (`test_*` / LOC / unittest)                         |                         9,400 / 195,072 / 0 |                               1,623 / 31,364 / 0 |               1,284 / 27,684 / 0 |
| Budgets (over / orphaned / stale)                         |                                  0 / 1 / 21 |                                        0 / 0 / 7 |                     NOT_MEASURED |
| Pending fragments (files / rows)                          |                                  196 / 1788 |                                         15 / 139 |                     NOT_MEASURED |
| Held-out pass@1                                           |                    0.836735 (41/49), open 8 |                         0.907407 (49/54), open 5 |                     NOT_MEASURED |
| CI flake rate                                             |                                 0.0 (0/848) |                                      0.0 (0/610) |                      0.0 (0/108) |
| Patch-to-verdict latency (median)                         |                                      191.0s |                                            66.5s |                            92.0s |
| Slow improvements (>2 attempts, small increments)         |                                           4 |                                                2 |                                0 |
| Idle slot-hours (window)                                  |                         107.9/192.0 (56.2%) |                            107.92/192.13 (56.2%) |             107.8/192.13 (56.1%) |
| Orchestrator tokens / merged PR                           | in:26663.9 cache:317380.1 out:2547.1 (3.8t) | in:828806.5 cache:9861007.5 out:81842.0 (122.0t) |                     NOT_MEASURED |
| Tool-call failure rate (measured/total executions)        |        0.0 (0/525 calls, 10/833 executions) |              0.0 (0/152 calls, 6/157 executions) |                     NOT_MEASURED |
| Reverts in window                                         |                                        0/50 |                                             0/50 |                             0/50 |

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

## Slow Improvement Flags (>2 Attempts Without Large Increments)

- `holon-agentic-coder` `issue:holon-agentic-coder#113`: issue holon-agentic-coder#113 has 3 attempts across 1 cut(s)
  with 1 merged and 0 large increments (2.51h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#1575`: issue holon-agentic-coder#1575 has 5 attempts across 1 cut(s)
  with 1 merged and 0 large increments (2.43h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#1576`: issue holon-agentic-coder#1576 has 5 attempts across 2 cut(s)
  with 1 merged and 0 large increments (3.68h slot time)
- `holon-agentic-coder` `issue:holon-agentic-coder#1682`: issue holon-agentic-coder#1682 has 3 attempts across 1 cut(s)
  with 0 merged and 0 large increments (0.01h slot time)
- `holon-coherence` `issue:holon-coherence#106`: issue holon-coherence#106 has 3 attempts across 1 cut(s) with 0 merged
  and 0 large increments (0.0h slot time)
- `holon-coherence` `issue:holon-coherence#933`: issue holon-coherence#933 has 6 attempts across 1 cut(s) with 0 merged
  and 0 large increments (0.29h slot time)

## 12-Aspect Signals: `holon-agentic-coder`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | Target                        |
| ---------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=10, unimported=1                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=677 (92643L), >200=163, >350=2, over=0, orphaned=1, stale=21, wrappers=190, ratchet_wrappers=211/5923 (3.56%)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=15, max_nesting=4, noqa=22                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=40, sys_exit=70                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=1401, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=759 (195072L, 9400 tests), unittest=0, >900L=0; flake_rate=0.0 (0/848), patch_to_verdict_seconds_median=191.0s                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=146, silent_pass=0, unlogged_broad=1                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=0, skip_review_mentions=0, touch_precision=0.955                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, chrono_hist=0, pending=196f/1788r, kb=636, wisdom=8                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=3, cals=872, ev_err_med=9.3, bug_drag=23, size_cal_err(s/m/l)=3.885/12.692/27.94, entropy_risk_corr=0.287, pass@1=0.836735 (41/49), slow_improvements=4 (issue:holon-agentic-coder#113, issue:holon-agentic-coder#1575, issue:holon-agentic-coder#1576, issue:holon-agentic-coder#1682)                                                                                                                                                                                                                                                                                                                                                                                                                                                        | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=1193.0s, tokens_med=891843.0 (234/872, 26.8%), diff_med=383.0; tool_fail_rate=0.0 (0/525 calls, 10/833 executions); ev_per_slot_h=21.692 (s/m/l=24.745/31.665/16.0; normalised 0.58) over 282 attempts, halt=0.252 (s/m/l=0.198/0.167/1.0), resume=0.252, recut=0.025, review_iters(logs)=2.0 (window 1.0; consensus_posted 1.0), queue_min(window)=NOT_MEASURED (n=0, longest NOT_MEASURED; all NOT_MEASURED), ready_to_queue_min(window)=NOT_MEASURED (all NOT_MEASURED), s4_ci_wait_h(window)=6.67 (macOS 0.24, other 6.43, unattributed 0.0; macOS share 0.036 over 118 waits); idle_slot_h=107.9/192.0 (56.2%, empty_min=208, over_cap_min=0, cap=8); orchestrator_tokens_per_pr=in:26663.9, cache:317380.1, out:2547.1, turns:3.8; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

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

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Target                        |
| ---------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=10, unimported=2                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=124 (14417L), >200=12, >350=0, over=0, orphaned=0, stale=7, wrappers=43, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=14, max_nesting=4, noqa=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=6, sys_exit=12                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=46, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=124 (31364L, 1623 tests), unittest=0, >900L=0; flake_rate=0.0 (0/610), patch_to_verdict_seconds_median=66.5s                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=5, silent_pass=0, unlogged_broad=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=12, skip_review_mentions=0, touch_precision=0.992                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, chrono_hist=16, pending=15f/139r, kb=98, wisdom=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=152, ev_err_med=0.555, bug_drag=0, size_cal_err(s/m/l)=1.478/0.129/0.35, entropy_risk_corr=-0.266, pass@1=0.907407 (49/54), slow_improvements=2 (issue:holon-coherence#106, issue:holon-coherence#933)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=259.6s, tokens_med=435575.5 (42/152, 27.6%), diff_med=306.0; tool_fail_rate=0.0 (0/152 calls, 6/157 executions); ev_per_slot_h=1.417 (s/m/l=3.572/-0.66/-0.419; normalised 1.483) over 27 attempts, halt=0.188 (s/m/l=0.0/0.0/0.333), resume=0.25, recut=0.083, review_iters(logs)=2.0 (window 2.0; consensus_posted 1.0), queue_min(window)=NOT_MEASURED (n=0, longest NOT_MEASURED; all 17.4), ready_to_queue_min(window)=NOT_MEASURED (all 21.0), s4_ci_wait_h(window)=0.02 (macOS 0.0, other 0.02, unattributed 0.0; macOS share 0.0 over 3 waits); idle_slot_h=107.92/192.13 (56.2%, empty_min=208, over_cap_min=0, cap=8); orchestrator_tokens_per_pr=in:828806.5, cache:9861007.5, out:81842.0, turns:122.0; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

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
| 2. Modularity, Cohesion & File Sizing                      | src_files=195 (39363L), >200=87, >350=1, budgets=NOT_MEASURED, wrappers=149, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=168, max_nesting=7, noqa=12                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=20, sys_exit=86                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=65, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=122 (27684L, 1284 tests), unittest=0, >900L=0; flake_rate=0.0 (0/108), patch_to_verdict_seconds_median=92.0s                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=12, silent_pass=0, unlogged_broad=3                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=4, skip_review_mentions=0, touch_precision=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | knowledge=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=NOT_MEASURED, size_cal_err(s/m/l)=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED, entropy_risk_corr=NOT_MEASURED, pass@1=NOT_MEASURED, slow_improvements=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | tokens=NOT_MEASURED, dur=NOT_MEASURED; tool_fail_rate=NOT_MEASURED; ev_per_slot_h=NOT_MEASURED (s/m/l=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED; normalised NOT_MEASURED) over 0 attempts, halt=NOT_MEASURED (s/m/l=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED), resume=NOT_MEASURED, recut=NOT_MEASURED, review_iters(logs)=NOT_MEASURED (window NOT_MEASURED; consensus_posted NOT_MEASURED), queue_min(window)=NOT_MEASURED (n=NOT_MEASURED, longest NOT_MEASURED; all NOT_MEASURED), ready_to_queue_min(window)=NOT_MEASURED (all NOT_MEASURED), s4_ci_wait_h(window)=NOT_MEASURED; idle_slot_h=107.8/192.13 (56.1%, empty_min=208, over_cap_min=0, cap=8); orchestrator_tokens_per_pr=NOT_MEASURED; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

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

## Qualitative Review (aspects 6, 8, 9, 10, 11, 12)

Window: 12 hac PRs merged since the 2026-12-19T02:12:58Z audit. Deltas versus that report: HAC mean 9.29 to 9.20
(-0.09), COH 9.47 to 9.38 (-0.09), harness 8.53 to 8.44 (-0.09); every drop is Aspect 12 (HAC -1.1, COH -1.0, harness
-1.0) plus HAC Aspect 11 (-0.3, slow improvements 1 to 4) and Aspect 2 (+0.3, files over 350L 5 to 2). Part of the
Aspect 12 drop is an accounting artefact: idle slot-hours are measured against cap 8 (107.9/192.0, 56%), while the local
cap in force was 1 to 3 (meta#369, meta#499).

- **Aspect 6, Extensibility (HAC 8.0, COH 8.1, harness 8.0):** the flow cap is a switch table copied into five places
  (engine 1 local / 8 hosted in `flow_lease.py`; wrapper `LOCAL_FLOW_CAP = 3`; slot keeper `LOCAL_CAP = 3`,
  `DEFAULT_CAP = 8`, `HOLON_FLOW_CAP`, log-parsed `cap=`; `check_slot_utilisation.py` 8; audit `--slot-cap`). A shared
  registry would have prevented the mismatch (c). Filed meta#499; engine side is hac#1669.
- **Aspect 8, Resilience (HAC 9.5, COH 9.9, harness 9.9):** the unlogged broad-except count is unchanged (HAC 1, harness
  3, tracked by hac#1439 and meta#431). The resilience gaps this session were behavioural: (b) hac#1671 burnt all 25
  review iterations with unanimous 0/0/0 approvals and the same two CI checks failing each round, because the only
  blocker (a stale override outside the intent) cannot be fixed by review. Filed hac#1693 (halt on an unchanged CI
  failure with no findings). (d) Amended resumes adopted the pre-amendment execution branch and kept the exhausted
  iteration count (hac#1576); fixed by hac#1686 (merged 2026-12-19T09:53:24Z): an amendment fences off the old execution
  branch and resets the review count, re-executing on the same branch and PR. The end-to-end same-branch, same-PR
  assertion of hac#1655 is not covered; commented there. hac#1658 (resume refusing on the flow's own staged ledger row)
  stays open.
- **Aspect 9, Security and guardrail integrity (HAC 9.8, COH 10.0, harness 9.7):** the guardrails worked: the
  budget-file rule held and no unauthorised loosening landed (guardrail commits HAC 0). The weak point is override
  discipline: `--allow-overlap` was used to hold whole-tree ratchet files (CF-0261), which defeated the very
  serialisation the ratchet files exist for, and the rule is prose only. Filed meta#497 (refuse `--allow-overlap` on
  whole-tree files; hold-age report) (a).
- **Aspect 10, Observability and knowledge retention (HAC 9.8, COH 10.0, harness 7.0):** hac pending ledger fragments
  grew from 157 files / 1457 rows to 196 / 1788 in about 8 hours (hac#887 commented); the harness column is still
  NOT_MEASURED for budgets, knowledge and the gh timeline (meta#351). The 3 hour deadlock (a) was visible only after the
  fact: no signal reports a whole-tree hold age or refused-launch count (covered by meta#497) and `tests:slot-wait` is
  still unmeasured (meta#484).
- **Aspect 11, Self-improvement efficacy (HAC 9.1, COH 9.5, harness 9.5):** HAC dropped 0.3 because slow-improvement
  flags rose from 1 to 4 (hac#1575, hac#1576, hac#1682 added to hac#113); hac#1576 alone cost 3.68 slot-hours over 5
  attempts with 0 large increments, and the cause is the readiness gap that let a budget-file intent launch without
  running the budget check. Filed meta#498 (launch readiness runs the live module-budget check when the scope names the
  budget file) (b). Budget overrides on main are 0 over / 1 orphaned / 21 stale (18 before): every split adds a stale
  override unless the intent prunes it (hac#1578 commented; meta#439 open).
- **Aspect 12, Agent loop efficiency (HAC 6.5, COH 6.8, harness 7.3):** (a) whole-tree ratchet holds from split work
  blocked every original-card launch for about 3 hours (CF-0261); (c) the cap mismatch (engine 1, wrapper 3, slot
  keeper 2) left local slots idle while the engine refused launches the keeper believed it could make; (b) 25 review
  rounds on one flow. EV per slot-hour is unchanged for HAC (21.692 against 21.249), so the loss is idle and stalled
  slots, not flow quality; halt rate 0.252 (0.257 before).

### Issues filed by this audit

- meta#497 (P1, EV 20): refuse `--allow-overlap` on whole-tree ratchet files and report whole-tree holds that block
  launches.
- hac#1693 (P1, EV 15): Stage 4 halts when the same CI checks fail on consecutive iterations with unanimous approval and
  no findings.
- meta#498 (P2, EV 12): launch readiness runs the live module-budget check when the scope names the budget file.
- meta#499 (P1, EV 14): one source for the local and hosted flow caps across wrapper, slot keeper, audit and engine.

Deduplicated, commented only: hac#1655, hac#1669, hac#1578, hac#887, meta#369. Already open and not re-filed: hac#1658,
hac#1684, hac#1685, meta#431, meta#439, meta#484, meta#485, meta#351.

Harness porting note: the four findings name their HAC homes (holon admission-check, the Stage 4 review loop, holon
launch-check, hac#1669 / hac#1535).

Measurement note: the harness column was scored from the shared harness checkout's `origin/main` (`--repo` on the main
checkout, `--ref origin/main`); a first run against this audit's own worktree path mislabelled the column and read an
empty `.subagent`, and was discarded.

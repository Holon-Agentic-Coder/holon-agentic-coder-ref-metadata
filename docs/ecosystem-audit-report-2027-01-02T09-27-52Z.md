# Ecosystem Audit Report (2027-01-02T09:27:52Z)

- **Target**: `9.5+ / 10` per aspect (**advisory only**; latch first, no hard fail yet)
- **Repositories audited**: 1

## Deterministic 12-Aspect Scorecard

| #   | Aspect                                                  | AHW (vs ecosystem-audit-report-2027-01-02T08-00-06Z.md) |
| --- | ------------------------------------------------------- | ------------------------------------------------------- |
| 1   | Clean Architecture & Layer Boundaries                   | 10.0 (new)                                              |
| 2   | Modularity, Cohesion & File Sizing                      | 8.3 (new)                                               |
| 3   | Complexity & Control Flow                               | 0.0 (new)                                               |
| 4   | Clean Code & Idiomatic Python                           | 10.0 (new)                                              |
| 5   | Intention-Revealing & Self-Doc Code                     | 10.0 (new)                                              |
| 6   | Extensibility & Plug-in Seams                           | 8.0 (new)                                               |
| 7   | Testability, Verification & Determinism                 | 10.0 (new)                                              |
| 8   | Error Handling, Resilience & Failure Modes              | 10.0 (new)                                              |
| 9   | Security, Isolation, Blast Radius & Guardrail Integrity | 9.7 (new)                                               |
| 10  | Observability, Provenance & Knowledge Retention         | 7.0 (new)                                               |
| 11  | Self-Improvement Efficacy & Non-Regression              | 9.5 (new)                                               |
| 12  | Agent Loop Efficiency & Inference Economics             | 6.5 (new)                                               |
|     | **Mean (12 aspects)**                                   | **8.25 (new)**                                          |

- Aspect 8 formula changed 2026-12-23: it scores unlogged broad except handlers (0.5 each) instead of the broad_except
  count, so its earlier scores and the means that include them are not directly comparable. Former formula
  (`aspect_8_legacy_broad_except_score`): AHW 9.9.

## Snapshot Metrics

| Metric                                                    |            audit-harness-wt |
| --------------------------------------------------------- | --------------------------: |
| Commit                                                    | `d35c9d1c1` (`origin/main`) |
| Source files / LOC                                        |                255 / 48,976 |
| Return-typed %                                            |                      100.0% |
| Files >200L / >350L / >400L                               |                 102 / 1 / 1 |
| Max CC / Max nesting                                      |                     214 / 7 |
| Import cycles                                             |                           0 |
| Shallow wrappers (audit AST)                              |                  211 (6.7%) |
| Shallow wrappers (target ratchet script: count/functions) |                NOT_MEASURED |
| Bare / broad / silent except                              |                  0 / 12 / 0 |
| Unlogged broad except                                     |                           0 |
| Docstrings / `# why:` / prose                             |                 0 / 194 / 0 |
| Tests (`test_*` / LOC / unittest)                         |          1,939 / 38,935 / 0 |
| Budgets (over / orphaned / stale)                         |                NOT_MEASURED |
| Pending fragments (files / rows)                          |                NOT_MEASURED |
| Held-out pass@1                                           |                NOT_MEASURED |
| CI flake rate                                             |                 0.0 (0/119) |
| Patch-to-verdict latency (median)                         |                      369.5s |
| Slow improvements (>2 attempts, small increments)         |                           0 |
| Idle slot-hours (window)                                  |        192.0/192.0 (100.0%) |
| Orchestrator tokens / merged PR                           |                NOT_MEASURED |
| Tool-call failure rate (measured/total executions)        |                NOT_MEASURED |
| Reverts in window                                         |                        0/50 |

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
| 2026-12-26T13:34:33Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-26T13:34:33Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-26T13:34:33Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-26T21:26:37Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-26T21:26:37Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-26T21:26:37Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-29T14:19:48Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-29T14:19:48Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-29T14:19:48Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-29T15:31:34Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-29T15:31:34Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-29T15:31:34Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-29T23:35:24Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-29T23:35:24Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-29T23:35:24Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-31T03:59:13Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-31T03:59:13Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-31T03:59:13Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2026-12-31T15:25:32Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-31T15:25:32Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-31T15:25:32Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2027-01-01T02:03:07Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2027-01-01T02:03:07Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2027-01-01T02:03:07Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2027-01-01T03:44:18Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2027-01-01T03:44:18Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2027-01-01T03:44:18Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2027-01-01T07:24:02Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2027-01-01T07:24:02Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2027-01-01T07:24:02Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2027-01-02T02:06:42Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2027-01-02T02:06:42Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2027-01-02T02:06:42Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2027-01-02T08:00:06Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2027-01-02T08:00:06Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2027-01-02T08:00:06Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |
| 2027-01-02T09:27:52Z | audit-harness-wt                 | NOT_MEASURED |              - | NOT_MEASURED           |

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
| 2026-12-26T13:34:33Z | holon-agentic-coder              |    0.0 (0/917) |                          886.0s |
| 2026-12-26T13:34:33Z | holon-agentic-coder-ref-metadata |    0.0 (0/112) |                           97.5s |
| 2026-12-26T13:34:33Z | holon-coherence                  |    0.0 (0/608) |                           59.5s |
| 2026-12-26T21:26:37Z | holon-agentic-coder              |    0.0 (0/922) |                         1002.0s |
| 2026-12-26T21:26:37Z | holon-agentic-coder-ref-metadata |    0.0 (0/109) |                          108.0s |
| 2026-12-26T21:26:37Z | holon-coherence                  |    0.0 (0/608) |                           59.5s |
| 2026-12-29T14:19:48Z | holon-agentic-coder              |   0.0 (0/1061) |                          996.0s |
| 2026-12-29T14:19:48Z | holon-agentic-coder-ref-metadata | 0.0093 (1/108) |                          133.5s |
| 2026-12-29T14:19:48Z | holon-coherence                  |    0.0 (0/600) |                           85.0s |
| 2026-12-29T15:31:34Z | holon-agentic-coder              |   0.0 (0/1061) |                         1130.0s |
| 2026-12-29T15:31:34Z | holon-agentic-coder-ref-metadata | 0.0094 (1/106) |                          138.0s |
| 2026-12-29T15:31:34Z | holon-coherence                  |    0.0 (0/600) |                           85.0s |
| 2026-12-29T23:35:24Z | holon-agentic-coder              |   0.0 (0/1089) |                         1131.5s |
| 2026-12-29T23:35:24Z | holon-agentic-coder-ref-metadata |    0.0 (0/104) |                          138.0s |
| 2026-12-29T23:35:24Z | holon-coherence                  |    0.0 (0/600) |                           85.0s |
| 2026-12-31T03:59:13Z | holon-agentic-coder              |   0.0 (0/1219) |                         1105.0s |
| 2026-12-31T03:59:13Z | holon-agentic-coder-ref-metadata |    0.0 (0/113) |                          166.5s |
| 2026-12-31T03:59:13Z | holon-coherence                  |    0.0 (0/601) |                           85.0s |
| 2026-12-31T15:25:32Z | holon-agentic-coder              |   0.0 (0/1257) |                         1124.5s |
| 2026-12-31T15:25:32Z | holon-agentic-coder-ref-metadata |    0.0 (0/116) |                          184.5s |
| 2026-12-31T15:25:32Z | holon-coherence                  |    0.0 (0/601) |                           85.0s |
| 2027-01-01T02:03:07Z | holon-agentic-coder              |   0.0 (0/1154) |                         1249.0s |
| 2027-01-01T02:03:07Z | holon-agentic-coder-ref-metadata |    0.0 (0/117) |                          324.0s |
| 2027-01-01T02:03:07Z | holon-coherence                  |    0.0 (0/601) |                           85.0s |
| 2027-01-01T03:44:18Z | holon-agentic-coder              |   0.0 (0/1221) |                         1195.0s |
| 2027-01-01T03:44:18Z | holon-agentic-coder-ref-metadata |    0.0 (0/120) |                          335.0s |
| 2027-01-01T03:44:18Z | holon-coherence                  |    0.0 (0/601) |                           85.0s |
| 2027-01-01T07:24:02Z | holon-agentic-coder              |   0.0 (0/1296) |                         1140.0s |
| 2027-01-01T07:24:02Z | holon-agentic-coder-ref-metadata |    0.0 (0/120) |                          339.5s |
| 2027-01-01T07:24:02Z | holon-coherence                  |    0.0 (0/601) |                           85.0s |
| 2027-01-02T02:06:42Z | holon-agentic-coder              |   0.0 (0/1364) |                          686.0s |
| 2027-01-02T02:06:42Z | holon-agentic-coder-ref-metadata |    0.0 (0/120) |                          339.5s |
| 2027-01-02T02:06:42Z | holon-coherence                  |    0.0 (0/601) |                           85.0s |
| 2027-01-02T08:00:06Z | holon-agentic-coder              |   0.0 (0/1285) |                          181.5s |
| 2027-01-02T08:00:06Z | holon-agentic-coder-ref-metadata |    0.0 (0/120) |                          353.0s |
| 2027-01-02T08:00:06Z | holon-coherence                  |    0.0 (0/601) |                           85.0s |
| 2027-01-02T09:27:52Z | audit-harness-wt                 |    0.0 (0/119) |                          369.5s |

## 12-Aspect Signals: `audit-harness-wt`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                       | Target                        |
| ---------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=0, unimported=0                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=255 (48976L), >200=102, >350=1, budgets=NOT_MEASURED, wrappers=211, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                            | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=214, max_nesting=7, noqa=13                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=25, sys_exit=93                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=194, other_prose=0                                                                                                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=166 (38935L, 1939 tests), unittest=0, >900L=0; flake_rate=0.0 (0/119), patch_to_verdict_seconds_median=369.5s                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=12, silent_pass=0, unlogged_broad=0                                                                                                                                                                                                                        | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=2, skip_review_mentions=0, touch_precision=NOT_MEASURED                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | knowledge=NOT_MEASURED                                                                                                                                                                                                                                                                 | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=NOT_MEASURED, size_cal_err=NOT_MEASURED, pass@1=NOT_MEASURED, slow_improvements=0                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | tokens=NOT_MEASURED, dur=NOT_MEASURED; tool_fail_rate=NOT_MEASURED; ev_per_slot_h=NOT_MEASURED, halt=NOT_MEASURED, resume=NOT_MEASURED; idle_slot_h=192.0/192.0 (100.0%, empty_min=1440, over_cap_min=0, cap=8); orchestrator_tokens_per_pr=NOT_MEASURED; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `consensus_reviews_posted_median`: NOT_MEASURED: no harness flow state directory (.subagent) supplied
- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `held_out_pass_at_1`: NOT_MEASURED: no benchmark entrypoint (src/<pkg>/benchmark/**main**.py in a pyproject project)
- `orchestrator_tokens_per_merged_pr`: NOT_MEASURED: merged PR count unavailable
- `risk_adjusted_ev_per_slot_hour`: NOT_MEASURED: no harness flow state directory (.subagent) supplied
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `slice_merge_queue_wait_median`: NOT_MEASURED: no harness flow state directory (.subagent) supplied
- `slice_merge_queue_wait_median_all`: NOT_MEASURED: no harness flow state directory (.subagent) supplied
- `slice_ready_to_queue_median`: NOT_MEASURED: no harness flow state directory (.subagent) supplied
- `slice_ready_to_queue_median_all`: NOT_MEASURED: no harness flow state directory (.subagent) supplied
- `slice_recut_rate`: NOT_MEASURED: no harness flow state directory (.subagent) supplied
- `slice_review_iterations_median`: NOT_MEASURED: no harness flow state directory (.subagent) supplied
- `slice_review_iterations_window_median`: NOT_MEASURED: no harness flow state directory (.subagent) supplied
- `stage4_ci_wait_slot_hours`: NOT_MEASURED: no harness flow state directory (.subagent) supplied
- `target_shallow_wrapper_ratchet`: NOT_MEASURED: scripts/check_shallow_wrappers.py not present in repository
- `tokens_per_verified_merge`: NOT_MEASURED: calibration/execution rows contain tokens=null or no holon-knowledge
  ledgers
- `tool_call_failure_rate`: NOT_MEASURED: per-turn tool telemetry not present in checked-in repo ledgers (0/0 execution
  summary rows carry tool_call_count)

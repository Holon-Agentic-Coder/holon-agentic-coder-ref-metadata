# Ecosystem Audit Report (2026-12-13T21:41:32Z)

- **Target**: `9.5+ / 10` per aspect (**advisory only**; latch first, no hard fail yet)
- **Repositories audited**: 3

## Snapshot Metrics

| Metric                                                    |                  holon-agentic-coder |                     holon-coherence | holon-agentic-coder-ref-metadata |
| --------------------------------------------------------- | -----------------------------------: | ----------------------------------: | -------------------------------: |
| Commit                                                    |                 `b20be12b1` (`HEAD`) |                `8ca090809` (`HEAD`) |             `1361b959b` (`HEAD`) |
| Source files / LOC                                        |                         547 / 77,904 |                        120 / 13,884 |                     171 / 35,535 |
| Return-typed %                                            |                               100.0% |                              100.0% |                           100.0% |
| Files >200L / >350L / >400L                               |                          130 / 6 / 6 |                          13 / 0 / 0 |                       80 / 1 / 1 |
| Max CC / Max nesting                                      |                               15 / 4 |                              14 / 4 |                          157 / 7 |
| Import cycles                                             |                                    1 |                                   0 |                                0 |
| Shallow wrappers (audit AST)                              |                           107 (2.3%) |                           43 (4.8%) |                       133 (6.1%) |
| Shallow wrappers (target ratchet script: count/functions) |                     113/4835 (2.34%) |                        NOT_MEASURED |                     NOT_MEASURED |
| Bare / broad / silent except                              |                          0 / 144 / 0 |                           0 / 5 / 0 |                       0 / 12 / 0 |
| Docstrings / `# why:` / prose                             |                         9 / 1068 / 3 |                          0 / 46 / 0 |                       0 / 64 / 0 |
| Tests (`test_*` / LOC / unittest)                         |                  7,591 / 165,924 / 0 |                  1,574 / 30,606 / 0 |               1,150 / 23,691 / 0 |
| Budgets (over / orphaned / stale)                         |                           0 / 1 / 17 |                           0 / 0 / 6 |                     NOT_MEASURED |
| Pending fragments (files / rows)                          |                         1380 / 13922 |                          357 / 3081 |                     NOT_MEASURED |
| Held-out pass@1                                           |             0.836735 (41/49), open 8 |            0.907407 (49/54), open 5 |                     NOT_MEASURED |
| CI flake rate                                             |                         NOT_MEASURED |                        NOT_MEASURED |                      0.0 (0/102) |
| Patch-to-verdict latency (median)                         |                         NOT_MEASURED |                        NOT_MEASURED |                            28.0s |
| Slow improvements (>2 attempts, small increments)         |                                   16 |                                   1 |                                0 |
| Idle slot-hours (window)                                  |                  48.58/64.53 (75.3%) |                 48.58/64.53 (75.3%) |              48.58/64.53 (75.3%) |
| Tool-call failure rate (measured/total executions)        | 0.0 (0/525 calls, 10/682 executions) | 0.0 (0/152 calls, 6/149 executions) |                     NOT_MEASURED |
| Reverts in window                                         |                                 0/50 |                                0/50 |                             0/50 |

## Baseline Latch Comparison

- **Improved**: 11 | **Unchanged**: 4 | **Regressed**: 1 | **Skipped (`NOT_MEASURED`)**: 2
- Regression `holon-agentic-coder` `agent_loop.knowledge.pending_fragment_files`: 423 -> 1380 (delta 957.0)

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
| 2026-12-13T21:41:32Z | holon-agentic-coder              |        0.837 |          41/49 | `#################...` |
| 2026-12-13T21:41:32Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-13T21:41:32Z | holon-coherence                  |        0.907 |          49/54 | `##################..` |

## Verification per Audit

| Audit (UTC)          | Repo                             |   flake_rate | patch_to_verdict_seconds_median |
| -------------------- | -------------------------------- | -----------: | ------------------------------: |
| 2026-12-03T11:33:16Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-03T13:29:15Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-03T21:21:08Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-03T21:57:34Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-03T23:02:23Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-04T02:43:59Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-04T05:21:05Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-04T05:21:14Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-05T09:55:16Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-05T09:55:19Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-05T09:56:38Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-05T09:58:06Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-05T10:00:01Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-05T10:01:26Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-05T11:47:51Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-05T11:47:54Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-05T12:35:31Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-05T12:35:35Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-05T14:54:30Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-05T14:54:37Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-06T13:42:54Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-06T13:42:54Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-06T13:42:54Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-06T21:09:56Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-06T21:09:56Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-06T21:09:56Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-06T21:38:10Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-06T21:38:10Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-06T21:38:10Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-06T23:29:16Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-06T23:29:16Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-06T23:29:16Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T00:14:33Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T00:14:33Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T00:14:33Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T01:48:29Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T01:48:29Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T01:48:29Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T02:34:54Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T02:34:54Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T02:34:54Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T03:02:05Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T03:02:05Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T03:02:05Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T07:21:49Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T07:21:49Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T07:21:49Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T10:54:44Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T10:54:44Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T10:54:44Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T11:55:38Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T11:55:38Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T11:55:38Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T15:57:19Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T15:57:19Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T15:57:19Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T20:51:56Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T20:51:56Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-07T20:51:56Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-08T10:09:48Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-08T10:09:48Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-08T10:09:48Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-08T11:41:43Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-08T11:41:43Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-08T11:41:43Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-08T12:40:49Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-08T12:40:49Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-08T12:40:49Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-08T22:10:34Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-08T22:10:34Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-08T22:10:34Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T03:41:32Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T03:41:32Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T03:41:32Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T11:01:04Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T11:01:04Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T11:01:04Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T11:58:40Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T11:58:40Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T11:58:40Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T12:42:32Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T12:42:32Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T12:42:32Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T14:37:43Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T14:37:43Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T14:37:43Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T21:53:21Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T21:53:21Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-09T21:53:21Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-10T00:27:27Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-10T00:27:27Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-10T02:23:24Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-10T02:23:24Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-10T02:23:24Z | local-llm-eval                   | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-10T04:08:38Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-10T04:08:38Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-10T07:06:42Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-10T07:06:42Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-10T12:06:21Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-10T12:06:21Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-10T15:28:42Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-10T15:28:42Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-10T23:13:09Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-10T23:13:09Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-12T14:03:06Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-12T14:03:06Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-12T14:03:06Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-13T13:37:52Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-13T13:37:52Z | holon-agentic-coder-ref-metadata | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-13T13:37:52Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-13T21:41:32Z | holon-agentic-coder              | NOT_MEASURED |                    NOT_MEASURED |
| 2026-12-13T21:41:32Z | holon-agentic-coder-ref-metadata |  0.0 (0/102) |                           28.0s |
| 2026-12-13T21:41:32Z | holon-coherence                  | NOT_MEASURED |                    NOT_MEASURED |

## Slow Improvement Flags (>2 Attempts Without Large Increments)

- `holon-agentic-coder` `bean:0384`: bean 0384 has 11 attempts across 6 cut(s) with 4 merged and 0 large increments
  (8.75h slot time)
- `holon-agentic-coder` `bean:0386`: bean 0386 has 3 attempts across 1 cut(s) with 1 merged and 0 large increments
  (1.81h slot time)
- `holon-agentic-coder` `bean:0409`: bean 0409 has 7 attempts across 3 cut(s) with 1 merged and 0 large increments
  (5.17h slot time)
- `holon-agentic-coder` `bean:0412`: bean 0412 has 9 attempts across 5 cut(s) with 4 merged and 0 large increments
  (7.35h slot time)
- `holon-agentic-coder` `bean:0428`: bean 0428 has 3 attempts across 1 cut(s) with 1 merged and 0 large increments
  (1.04h slot time)
- `holon-agentic-coder` `bean:0856`: bean 0856 has 3 attempts across 1 cut(s) with 0 merged and 0 large increments (1.5h
  slot time)
- `holon-agentic-coder` `bean:0861`: bean 0861 has 3 attempts across 2 cut(s) with 2 merged and 0 large increments
  (1.65h slot time)
- `holon-agentic-coder` `bean:0904`: bean 0904 has 3 attempts across 2 cut(s) with 1 merged and 0 large increments
  (2.69h slot time)
- `holon-agentic-coder` `bean:0945`: bean 0945 has 3 attempts across 1 cut(s) with 0 merged and 0 large increments
  (0.84h slot time)
- `holon-agentic-coder` `metric:src.shallow_wrappers`: src.shallow_wrappers took 10 improvement attempts (278 -> 107,
  target 0) with 10 small and 0 large increments
- `holon-agentic-coder` `metric:codebase.target_shallow_wrapper_ratchet.wrapper_count`:
  codebase.target_shallow_wrapper_ratchet.wrapper_count took 4 improvement attempts (252 -> 113, target 0) with 4 small
  and 0 large increments
- `holon-agentic-coder` `metric:src.files_over_350`: src.files_over_350 took 9 improvement attempts (21 -> 6, target 0)
  with 9 small and 0 large increments
- `holon-agentic-coder` `metric:src.broad_except`: src.broad_except took 5 improvement attempts (147 -> 144, target 0)
  with 5 small and 0 large increments
- `holon-agentic-coder` `metric:src.docstrings_total`: src.docstrings_total took 9 improvement attempts (402 -> 9,
  target 0) with 8 small and 1 large increments
- `holon-agentic-coder` `metric:src.other_prose_comments`: src.other_prose_comments took 5 improvement attempts (64 ->
  3, target 0) with 4 small and 1 large increments
- `holon-agentic-coder` `metric:architecture.import_cycle_count`: architecture.import_cycle_count took 3 improvement
  attempts (7 -> 1, target 0) with 2 small and 1 large increments
- `holon-coherence` `bean:0870`: bean 0870 has 3 attempts across 1 cut(s) with 1 merged and 0 large increments (1.32h
  slot time)

## 12-Aspect Signals: `holon-agentic-coder`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | Target                        |
| ---------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=1, hubs=10, unimported=1                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=547 (77904L), >200=130, >350=6, over=0, orphaned=1, stale=17, wrappers=107, ratchet_wrappers=113/4835 (2.34%)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=15, max_nesting=4, noqa=22                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=37, sys_exit=62                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=9, why=1068, other_prose=3                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=623 (165924L, 7591 tests), unittest=0, >900L=0; flake_rate=NOT_MEASURED, patch_to_verdict_seconds_median=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=144, silent_pass=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=6, skip_review_mentions=0, touch_precision=0.956                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, chrono_hist=0, pending=1380f/13922r, kb=623, wisdom=7                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=8, cals=718, ev_err_med=10.71, bug_drag=23, size_cal_err(s/m/l)=3.529/2.635/4.155, entropy_risk_corr=0.084, pass@1=0.836735 (41/49), slow_improvements=16 (bean:0384, bean:0386, bean:0409, bean:0412, bean:0428)                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=1055.1s, tokens_med=583323.5 (178/718, 24.8%), diff_med=409.0; tool_fail_rate=0.0 (0/525 calls, 10/682 executions); ev_per_slot_h=34.628 (s/m/l=40.287/33.363/33.817; normalised 0.614) over 353 attempts, halt=0.396 (s/m/l=0.337/0.25/0.0), resume=0.37, recut=0.059, review_iters(logs)=1.0 (window 1.0; consensus_posted 1.0), queue_min(window)=12.4 (n=7, longest 12.8; all 0.4), ready_to_queue_min(window)=87.9 (all 56.0), s4_ci_wait_h(window)=0.22 (macOS 0.0, other 0.22, unattributed 0.0; macOS share 0.0 over 7 waits); idle_slot_h=48.58/64.53 (75.3%, empty_min=3, over_cap_min=0); compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `patch_to_verdict_latency_seconds`: NOT_MEASURED: gh exited 1: Resource limits for this query exceeded.
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `test_flakiness_rate`: NOT_MEASURED: gh exited 1: Resource limits for this query exceeded.

## 12-Aspect Signals: `holon-coherence`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | Target                        |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=10, unimported=2                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=120 (13884L), >200=13, >350=0, over=0, orphaned=0, stale=6, wrappers=43, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=14, max_nesting=4, noqa=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=6, sys_exit=11                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=46, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=117 (30606L, 1574 tests), unittest=0, >900L=0; flake_rate=NOT_MEASURED, patch_to_verdict_seconds_median=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=5, silent_pass=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=9, skip_review_mentions=0, touch_precision=0.991                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, chrono_hist=16, pending=357f/3081r, kb=96, wisdom=4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=144, ev_err_med=0.545, bug_drag=0, size_cal_err(s/m/l)=0.504/1.017/0.266, entropy_risk_corr=0.191, pass@1=0.907407 (49/54), slow_improvements=1 (bean:0870)                                                                                                                                                                                                                                                                                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=250.3s, tokens_med=435575.5 (42/144, 29.2%), diff_med=315.5; tool_fail_rate=0.0 (0/152 calls, 6/149 executions); ev_per_slot_h=2.683 (s/m/l=3.752/-0.259/-0.399; normalised 1.659) over 85 attempts, halt=0.313 (s/m/l=0.226/0.4/0.5), resume=0.313, recut=0.065, review_iters(logs)=1.0 (window 2.0; consensus_posted 1.0), queue_min(window)=6.2 (n=2, longest 10.0; all 0.3), ready_to_queue_min(window)=311.8 (all 21.0), s4_ci_wait_h(window)=0.0 (macOS 0.0, other 0.0, unattributed 0.0; macOS share 0.0 over 1 waits); idle_slot_h=48.58/64.53 (75.3%, empty_min=3, over_cap_min=0); compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `patch_to_verdict_latency_seconds`: NOT_MEASURED: gh exited 1: Resource limits for this query exceeded.
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `target_shallow_wrapper_ratchet`: NOT_MEASURED: scripts/check_shallow_wrappers.py not present in repository
- `test_flakiness_rate`: NOT_MEASURED: gh exited 1: Resource limits for this query exceeded.

## 12-Aspect Signals: `holon-agentic-coder-ref-metadata`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | Target                        |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=0, unimported=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=171 (35535L), >200=80, >350=1, budgets=NOT_MEASURED, wrappers=133, ratchet_wrappers=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=157, max_nesting=7, noqa=11                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[ty], env_reads=18, sys_exit=79                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=64, other_prose=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=94 (23691L, 1150 tests), unittest=0, >900L=0; flake_rate=0.0 (0/102), patch_to_verdict_seconds_median=28.0s                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=12, silent_pass=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=10, skip_review_mentions=0, touch_precision=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | knowledge=NOT_MEASURED                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=NOT_MEASURED, size_cal_err(s/m/l)=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED, entropy_risk_corr=NOT_MEASURED, pass@1=NOT_MEASURED, slow_improvements=0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | tokens=NOT_MEASURED, dur=NOT_MEASURED; tool_fail_rate=NOT_MEASURED; ev_per_slot_h=NOT_MEASURED (s/m/l=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED; normalised NOT_MEASURED) over 0 attempts, halt=NOT_MEASURED (s/m/l=NOT_MEASURED/NOT_MEASURED/NOT_MEASURED), resume=NOT_MEASURED, recut=NOT_MEASURED, review_iters(logs)=NOT_MEASURED (window NOT_MEASURED; consensus_posted NOT_MEASURED), queue_min(window)=NOT_MEASURED (n=NOT_MEASURED, longest NOT_MEASURED; all NOT_MEASURED), ready_to_queue_min(window)=NOT_MEASURED (all NOT_MEASURED), s4_ci_wait_h(window)=NOT_MEASURED; idle_slot_h=48.58/64.53 (75.3%, empty_min=3, over_cap_min=0); compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `consensus_reviews_posted_median`: NOT_MEASURED: the gh PR timeline could not be read (gh missing, offline or refused)
- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `entropy_risk_correlation`: NOT_MEASURED: fewer than 3 calibrated flows or constant entropy or risk
- `held_out_pass_at_1`: NOT_MEASURED: no benchmark entrypoint (src/<pkg>/benchmark/**main**.py in a pyproject project)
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

## Three-Target Scorecard (HAC, Coherence, harness)

Audit trigger: fifth merge (`2026-12-13` UTC). Covers `9` PRs merged since the `2026-12-13T13:37:52Z` session-start
audit (HAC `#801`–`#804`, `#806`–`#808`; Coherence `#185`, `#186`). Measured at `HAC b20be12b1` (`origin/main` /
`HEAD`), `COH 8ca090809` (`origin/main` / `HEAD`), and `harness 1361b959b` (`HEAD`), compared against
`docs/ecosystem-audit-report-2026-12-13T13-37-52Z.md` (`--baseline todo/ecosystem-baseline-hac.json`).

| #   | Aspect                        | HAC (vs 12-13 13:37) | COH (vs 12-13 13:37) | Harness (vs 12-13 13:37) | Open Beans                                                         |
| --- | ----------------------------- | -------------------- | -------------------- | ------------------------ | ------------------------------------------------------------------ |
| 1   | Architecture & boundaries     | 8.9 (=)              | **9.5** (=)          | 9.3 (=)                  | HAC `0531`, `0537`                                                 |
| 2   | Modularity & sizing           | 9.4 (=)              | **9.5** (=)          | 7.7 (-0.1)               | HAC `0746`, `0713`, `0537` (17 stale); COH 6 stale; `0894` (2018L) |
| 3   | Complexity & control flow     | **9.5** (=)          | **9.6** (=)          | 6.9 (=)                  | harness `0894` (`run_flow` CC 157, nesting 7)                      |
| 4   | Clean code & idiomatic Python | **9.6** (+0.1)       | **9.7** (+0.1)       | 9.0 (+0.1)               | `mypy` retired across all 3; `ty==1.4.0` sole gate                 |
| 5   | Self-documenting code         | **9.8** (=)          | **9.6** (=)          | **9.5** (=)              | -                                                                  |
| 6   | Extensibility & seams         | 9.0 (=)              | **9.6** (=)          | 7.8 (+0.1)               | HAC `0794`                                                         |
| 7   | Verification & determinism    | 9.4 (-0.1)           | 9.4 (-0.1)           | 9.2 (+0.2)               | **`0948`** (`gh_ci_fetch` GraphQL limit on HAC/COH)                |
| 8   | Resilience & failure modes    | **9.6** (+0.1)       | **9.6** (=)          | 8.5 (+0.2)               | `0945` (parked), `0941`, `0939`                                    |
| 9   | Security & guardrails         | **9.6** (+0.1)       | **9.7** (=)          | 8.7 (+0.1)               | `0931`, `CF-0220`                                                  |
| 10  | Observability & knowledge     | 8.6 (=)              | 8.1 (+0.1)           | 7.0 (=)                  | `0636` (1,380 / 357), `chrono_hist=16`                             |
| 11  | Self-improvement efficacy     | 9.3 (=)              | 9.4 (=)              | 7.3 (+0.2)               | `0909`, `0887`, `0945` (`slow_improvements`)                       |
| 12  | Loop efficiency & economics   | 7.2 (-0.1)           | 8.2 (=)              | 5.0 (+0.4)               | **`0950`**, **`0949`**, `0927`, `0904`, `0883`                     |
|     | **Mean (12 aspects)**         | **9.16** (+0.01)     | **9.33** (+0.01)     | **7.99** (+0.10)         | At 9.5+: HAC 3,4,5,8,9; COH 1–6,8,9                                |

Score changes vs `2026-12-13T13:37:52Z`:

- **HAC 4 +0.1, 8 +0.1, 9 +0.1:** `#806` retired `mypy` (`typecheckers=[ty]`); `#804` (`0944`) enforced strict
  fail-closed attribution checks before push; `#807` (`0384`) prevented turn-stall loops; `#801` (`0931`) gated moved
  refs; `#802`/`#803` reduced `>350L` from `9 -> 6` (offset under Aspect 2 by `stale` overrides rising `14 -> 17` and
  `ratchet_wrappers` `111 -> 113`).
- **HAC 7 -0.1, 12 -0.1; COH 7 -0.1:** `gh_ci_fetch.py` GraphQL `CI_QUERY` hit
  `Resource limits for this query exceeded.` on both HAC and Coherence, dropping `flake_rate` and
  `patch_to_verdict_seconds_median` to `NOT_MEASURED` (`0948`); HAC `verify:batch-readiness` hit 3 concurrent test-order
  flakes and held slots `484.5 s` median (`0950`), while `CF-0222` (`.holon/` heartbeat mutation) and `CF-0223`
  (`helpers.py` scope) halted 3 flows (`ev_per_slot_h` `35.884 -> 34.628`).
- **COH 4 +0.1, 10 +0.1:** `#186` retired `mypy` beside `ty` (`typecheckers=[ty]`); `chrono_bad` separated live vs
  historical (`0` live, `16` historical).
- **Harness 2 -0.1, 4 +0.1, 6 +0.1, 7 +0.2, 8 +0.2, 9 +0.1, 11 +0.2, 12 +0.4:** `mypy` retired and `noqa` dropped
  `92 -> 11` via package cleanup (`dc577230`), `ci_verification` measured `flake_rate=0.0 (0/102)` / `28.0 s` median,
  `c22df56` stopped `host_sleep.py` `.holon/` mutations (`CF-0222`), `slot_keeper` kept local 2-slot utilisation at
  `98.8%` (`15.95 / 16.14` local slot-hours, only `3` all-empty minutes), and `run_holon_flow.py` grew
  `1,431 -> 2,018 LOC` / `CC 69 -> 157` (`0894`, HAC home: `apps/sandbox-executor/src/sandbox_executor/flow/launcher/`).

## Timing Summary (since `2026-12-13T13:37:52Z`)

- **Flow steps (count / median / longest):** pre-flight ok `15 / 29.1s / 52.2s`, stopped `2 / 0.9s / 1.4s`; Stage 1 ok
  `12 / 8.2s / 65.6s`, failed `1 / 0.0s / 0.0s`; Stage 2 ok `12 / 531.1s / 1054.4s`, failed `1 / 207.4s / 207.4s`,
  interrupted `1 / 512.5s / 512.5s`; Stage 3 ok `8 / 2565.8s / 3504.4s`, failed `5 / 1440.9s / 6584.2s` (Stage 3 tests
  `10 / 303.1s / 3718.1s`); Stage 4 approved `7 / 676.3s / 1171.7s`, failed `2 / 1506.8s / 1591.9s` (review turns
  `8 / 543.0s / 864.0s`, resolver passes `3 / 454.2s / 1004.3s`); Stage 5 calibrate `7 / 242.3s / 250.2s`; CI wait
  `6 / 98.4s / 146.4s` (HAC `0.22 h`, `0.0` macOS share; COH `#186` `16.1 s`); verify `7 / 3.5s / 3.7s`;
  `verify:batch-readiness` `5 / 484.5s / 666.9s` (`~40.5` slot-min total).
- **Runners (`pi-agent / Qwen4-35B-A3B-oQ4e-mtp`):** exit 0 `7 / 4399.8s / 5126.3s`, exit 1 `7 / 1482.2s / 7773.5s`,
  exit 143 `1 / 7700.7s / 7700.7s`.
- **Merge queue & ready-to-queue (`gh api graphql`):** HAC (`#801`–`#804`, `#806`–`#808`, `n=7`): queue median
  **`12.4 min`** (`10.7–12.8 min`, `0` ejections), ready-to-queue median **`87.9 min`** (`18.3–391.7 min`); COH (`#185`,
  `#186`, `n=2`): queue median **`6.2 min`** (`2.4 / 10.0 min`, `0` ejections), ready-to-queue `311.8 min`.
- **Not measured:** `flake_rate` and `patch_to_verdict_seconds_median` on HAC and Coherence (`gh` GraphQL resource
  limit, `0948`), `context_compaction_loss`, `slice_diff_package_dispersion`, `slice_intent_concerns`, and Claude runner
  tokens (`0748`).

## Coordinator Failures Reviewed (`CF-0219`–`CF-0223`)

- Active classes in window: `overlap-scheduling` (`CF-0219`, fixed in `slot_keeper`), `git-safety` (`CF-0220` `.venv` in
  `apps/holon-agentic-coder/main`, `CF-0222` `host_sleep.py` `.holon/` mutation fixed in `c22df56`), `intent-scope`
  (`CF-0221` `(delete)` suffix in `intent.scope`, `CF-0223` missing `tests/flow/helpers.py` consolidation scope on
  `#809`). All five rows record explicit `hac_home` targets.

## Findings Ranked by Value (Audit `2026-12-13T21:41:32Z`)

1. **Harness `run_holon_flow.py` holds live flow slots during `verify:batch-readiness` (`484.5 s` median, `666.9 s` max;
   bean `0950`, new, high).** Across `#803`, `#804`, `#806`, `#807`, `#808`, post-Stage-5 batch readiness held a live
   slot ~8–11 min per PR (~40.5 slot-min total), and `#806`/`#807` launched overlapping batch CI runs 37 s apart while
   occupying both local slots. Release the slot claim before running `verify:batch-readiness` (or run detached
   out-of-band). HAC home: `apps/sandbox-executor/src/sandbox_executor/flow/launcher/` (under `0887`).
2. **Ecosystem audit `gh_ci_fetch.py` exceeds GitHub GraphQL resource limits on HAC and Coherence (bean `0948`, new,
   high).** `CI_QUERY` nests `pullRequests(30)` + `history(30)` x `checkSuites(20)` x `checkRuns(100)` (`120k` nodes),
   failing with `Resource limits for this query exceeded.` and forcing `flake_rate` and
   `patch_to_verdict_seconds_median` to `NOT_MEASURED` on both target repos. Split into separate bounded queries. HAC
   home: `apps/sandbox-executor/src/sandbox_executor/audit/` (under `0887`).
3. **Harness `check_slot_utilisation.py` measures `idle_slot_h` against hardcoded `DEFAULT_CAP=8` on `cap=2` local
   runtimes (bean `0949`, new, normal).** Reported `48.58/64.53 (75.3%)` idle and `under_cap_minutes=484` during a
   window that ran at `98.8%` of local 2-slot capacity (`15.95 / 16.14 h`, `3` empty min). Resolve the effective runtime
   slot cap (`2` local vs `8` hosted). HAC home: `apps/sandbox-executor/src/sandbox_executor/flow/launcher/` and
   `holon status` (under `0887`).
4. **Harness `run_holon_flow.py` grew from `1,431` to `2,018` LOC and `CC 69 -> 157` / `nesting 5 -> 7` (bean `0894`,
   `0887`).** Every other harness file is `<= 350` LOC and `<= 15` CC. Port preflight/launch into HAC and delete the
   monolith. HAC home: `apps/sandbox-executor/src/sandbox_executor/flow/launcher/` (`0894` / `0887`).
5. **HAC stale budget overrides (`14 -> 17`, bean `0537`) & `review_ensemble.py` (`925` LOC, `0746`) blocking `0945`.**
   Two Stage 3 attempts on `0945` (`hac-review-ensemble-retry`) halted on output-token truncation editing
   `925L review_ensemble.py`; splitting `review_ensemble.py` (`0746`) unblocks `0945`, and `0537` cleans the 17 stale +
   1 orphaned overrides.
6. **Pending ledger fragments baseline regression (bean `0636`).** HAC rose `1,359 -> 1,380` files (`13,922` rows vs
   `423` baseline); COH `351 -> 357` files (`3,081` rows).

Examined and found in order: `0/50` reverts across all three targets; `100.0%` return typing across all three;
`ty==1.4.0` is the sole blocking type checker across HAC, Coherence, and harness (`mypy` retired cleanly,
`check_ty_pins.py` green); `0` bare excepts and `0` silent `pass`; `0` unpinned GitHub Actions or Docker `FROM`; `0`
unittest imports and `0` test files over 900L; `tool_call_failure_rate` `0.0`; HAC merge-queue median `12.4 min` and COH
`6.2 min` with `0` ejections; harness CI `flake_rate=0.0 (0/102)` and `28.0 s` patch-to-verdict median;
`check_main_worktrees.py` clean after `CF-0220`.

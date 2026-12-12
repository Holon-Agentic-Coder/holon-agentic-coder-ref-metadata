# Ecosystem Audit Report (2026-12-10T00:27:27Z)

- **Target**: `9.5+ / 10` per aspect (**advisory only**; latch first, no hard fail yet)
- **Repositories audited**: 2

## Snapshot Metrics

| Metric                                                    |                  holon-agentic-coder |                     holon-coherence |
| --------------------------------------------------------- | -----------------------------------: | ----------------------------------: |
| Commit                                                    |          `94b05dce1` (`origin/main`) |         `ec459ee17` (`origin/main`) |
| Source files / LOC                                        |                         508 / 75,052 |                        119 / 14,457 |
| Return-typed %                                            |                               100.0% |                              100.0% |
| Files >200L / >350L / >400L                               |                        126 / 17 / 15 |                          14 / 0 / 0 |
| Max CC / Max nesting                                      |                               15 / 4 |                              14 / 4 |
| Import cycles                                             |                                    1 |                                   0 |
| Shallow wrappers (audit AST)                              |                           221 (4.7%) |                           49 (5.6%) |
| Shallow wrappers (target ratchet script: count/functions) |                     257/4713 (5.45%) |                        NOT_MEASURED |
| Bare / broad / silent except                              |                          0 / 144 / 0 |                           0 / 5 / 0 |
| Docstrings / `# why:` / prose                             |                         9 / 1017 / 3 |                          0 / 43 / 0 |
| Tests (`test_*` / LOC / unittest)                         |                  7,212 / 158,089 / 0 |                  1,497 / 29,048 / 0 |
| Budgets (over / orphaned / stale)                         |                            0 / 1 / 6 |                           0 / 0 / 5 |
| Pending fragments (files / rows)                          |                         1185 / 12575 |                          312 / 2775 |
| Held-out pass@1                                           |             0.836735 (41/49), open 8 |            0.907407 (49/54), open 5 |
| Tool-call failure rate (measured/total executions)        | 0.0 (0/525 calls, 10/617 executions) | 0.0 (0/152 calls, 6/134 executions) |
| Reverts in window                                         |                                 0/50 |                                0/50 |

## Three-Target Scorecard (HAC, Coherence, harness)

Audit trigger: maintainer `/ecosystem_audit` at `2026-12-10T00:26:01Z`. Compared with
`docs/ecosystem-audit-report-2026-12-09T21-53-21Z.md`. HAC measured at `origin/main` `94b05dce1` (after `#734`, `#736`,
`#737`; `#738`/`#739` merged at `00:30:27Z`, after measurement); Coherence at `ec459ee17` (no merges since the last
audit); harness at `HEAD` `f6869796f`. The script's `--ref` is global, so the harness ran as a second run
(`--repo <harness root> --ref HEAD`, snapshot in the session scratchpad) and its column is merged here by hand (bean
`0886` notes the per-repo ref gap).

| #   | Aspect                        | HAC (vs 21:53)   | COH (vs 21:53) | Harness (first) | Beans (improvement, large increments)                                    |
| --- | ----------------------------- | ---------------- | -------------- | --------------- | ------------------------------------------------------------------------ |
| 1   | Architecture & boundaries     | 9.0 (=)          | **9.6** (=)    | 9.0             | HAC 0531; harness 0895                                                   |
| 2   | Modularity & sizing           | 8.6 (=)          | **9.5** (=)    | 5.5             | HAC 0713 (257 to <100 to 0), 0746 (17 to <6 to 0); harness 0894          |
| 3   | Complexity & control flow     | **9.5** (=)      | **9.6** (=)    | 4.5             | harness 0890 (CC 105 to 15)                                              |
| 4   | Clean code & idiomatic Python | 8.9 (=)          | 9.4 (=)        | 6.5             | HAC 0533; harness 0891 (144 untyped to 0, mypy)                          |
| 5   | Self-documenting code         | **9.8** (=)      | **9.6** (=)    | 4.0             | harness **0889** (300 docstrings/prose to 0)                             |
| 6   | Extensibility & seams         | 9.0 (=)          | 9.4 (=)        | 6.5             | HAC 0794; harness 0895 (18 duplicate helpers to 0)                       |
| 7   | Verification & determinism    | 9.4 (=)          | **9.5** (=)    | 8.0             | HAC 0759; harness 0892 (unittest import), 0894 (2 test files over 900)   |
| 8   | Resilience & failure modes    | **9.6** (=)      | **9.6** (=)    | 7.5             | harness 0892 (6 silent pass + 11 broad to 0)                             |
| 9   | Security & guardrails         | **9.6** (+0.1)   | **9.7** (=)    | 7.5             | harness 0893 (4 unpinned to 0)                                           |
| 10  | Observability & knowledge     | 8.8 (=)          | 8.0 (=)        | 7.0             | HAC 0636 (1,185 to <100 to 0); COH 0620 (312 to 0); 0412                 |
| 11  | Self-improvement efficacy     | 9.4 (=)          | **9.5** (=)    | 6.5             | 0605 (CF-0181 repeats CF-0177), 0887 (94% ledger repeat rate)            |
| 12  | Loop efficiency & economics   | 7.6 (+0.1)       | 8.4 (=)        | 5.5             | 0886 (idle slots 46%), 0883 (queue macOS wait), 0872 (duplicate main CI) |
|     | **Mean (12 aspects)**         | **9.10** (+0.02) | **9.32** (=)   | **6.50**        | At 9.5+: HAC 3, 5, 8, 9; COH 1, 2, 3, 5, 7, 8, 9, 11; harness none       |

Score changes:

- **HAC 9 +0.1:** the required checks (ruleset `29140381`) ran in the merge queue for the first time: `#734`,
  `#736`-`#739` entered at `23:59:47`-`00:00:16Z` and all 5 merged, 0 ejected; the shared `macOS gate` context did not
  block (`0883`'s main fear did not happen).
- **HAC 12 +0.1:** 4 of 5 window flows ran launch to verify in `31.5`-`39` min, every one approved at review iteration 1
  (Stage 4 `537`-`840 s`, was median `3,341 s`); offset by the newly measured idle slot time and `#734` (calibrate
  failed after `2,050 s`, then a `1,224 s` `preflight:base-ci` wait refused on main `024f1f52` capacity-cancelled macOS
  CI, fixed since by bean `0885`).
- HAC 2: the target's own wrapper ratchet rose `256 -> 257` / `4,713`; not enough to move the score.

### Harness signals (`holon-agentic-coder-ref-metadata@f6869796f`, `HEAD`)

54 source files / 18,951 LOC; 48 test files / 11,556 LOC / 712 tests; return-typed 83.4%, no type checker; max CC 105,
nesting 8, 56 `noqa`; 0 cycles, 0 hubs, 0 unimported; shallow wrappers 77 (8.9%); bare/broad/silent except 0 / 11 / 6;
docstrings / `# why:` / prose 158 / 20 / 142 (tests 35 docstrings, 45 prose); 1 `unittest` import; 3 unpinned actions, 1
unpinned `FROM`; reverts 0/50; coordinator ledger 183 rows, 94% category repeat rate.

#### 12-Aspect Signals: `holon-agentic-coder-ref-metadata`

| Aspect                                                     | Measured Signals                                                                                                 | Target                        |
| ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=0, unimported=0                                                                                   | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=54 (18951L), >200=26, >350=15, budgets=NOT_MEASURED, wrappers=77, ratchet_wrappers=NOT_MEASURED        | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=105, max_nesting=8, noqa=56                                                                               | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=83.4%, typecheckers=[none], env_reads=8, sys_exit=60                                                | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=158, why=20, other_prose=142                                                                      | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                 | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=48 (11556L, 712 tests), unittest=1, >900L=2; flakiness=NOT_MEASURED                                   | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=11, silent_pass=6                                                                    | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=3, unpinned_docker=1, guardrail_commits=0, skip_review_mentions=0, touch_precision=NOT_MEASURED | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | knowledge=NOT_MEASURED                                                                                           | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=7, cals=NOT_MEASURED, pass@1=NOT_MEASURED                                         | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | tokens=NOT_MEASURED, dur=NOT_MEASURED; tool_fail_rate=NOT_MEASURED; compaction_loss=NOT_MEASURED                 | 9.5+ (advisory, not enforced) |

Harness findings, port versus patch (each bean names its HAC home):

| Bean     | Improvement (large increments)                                   | Port or patch                            | HAC home                                                                         |
| -------- | ---------------------------------------------------------------- | ---------------------------------------- | -------------------------------------------------------------------------------- |
| **0889** | docstrings + prose 300 to <100 to 0, gate fail-closed            | patch                                    | HAC `scripts/self_explaining_comments.py` (same check on harness)                |
| **0890** | max CC 105 to <34 to 15, ruff C901                               | patch; port `run_flow`                   | `sandbox_executor/flow/`, `launcher/` for `run_holon_flow.run_flow` (CC 66)      |
| **0891** | return typing 144 untyped to <50 to 0, mypy gate                 | patch                                    | none (survives the port unchanged)                                               |
| **0892** | 6 silent pass + 11 broad + 1 unittest to 0, ruff BLE/S110/TID251 | patch                                    | none                                                                             |
| **0893** | 4 unpinned actions/FROM to 0 with a check                        | patch                                    | HAC hygiene pin rule                                                             |
| **0894** | 15 files over 350 to <8 to 0; 4 over 900 first                   | port `run_holon_flow.py`; patch the rest | `flow/`, `launcher/`; `cli/` (`holon status`) for bean_progress/prioritise_beans |
| **0895** | 18 duplicate git/gh/run/utc_now helpers to 0                     | patch                                    | HAC git/gh helpers in `sandbox_executor/flow/`                                   |

## Merge Queue: First Run Under Required Checks

| PR     | Flow ready (verify) | Queued      | Merged      | Ready to queue | In queue | Note                                                             |
| ------ | ------------------- | ----------- | ----------- | -------------- | -------- | ---------------------------------------------------------------- |
| `#734` | `22:17:24Z`         | `23:59:47Z` | `00:09:18Z` | 102 min        | 9.5 min  |                                                                  |
| `#736` | `22:52:07Z`         | `23:59:55Z` | `00:16:55Z` | 68 min         | 17.0 min | merged with `#737`                                               |
| `#737` | `22:48:52Z`         | `00:00:01Z` | `00:16:55Z` | 71 min         | 16.9 min |                                                                  |
| `#738` | `22:55:17Z`         | `00:00:09Z` | `00:30:27Z` | 65 min         | 30.3 min | `unit (macos-latest, shard 1 of 2)` waited 18.1 min for a runner |
| `#739` | `23:00:28Z`         | `00:00:16Z` | `00:30:27Z` | 60 min         | 30.2 min | its group green at `00:24:08Z`, waited on `#738`                 |

- 5 merged, 0 ejected; queue median 17.0 min. Queue time is macOS runner wait, not test time (`0883` extended).
- After each queue merge, main's push workflows re-ran all 7 workflows on the very SHA the queue had just tested
  (`a291d30` at `00:09:20Z`, `94b05dce` at `00:16:57Z`): duplicate CI (`0872` extended).
- Coherence workflows now carry `merge_group` on `origin/main`; no Coherence queue entry yet, so its ruleset `29140384`
  remains unexercised.

## Aspect 12: Idle Slot-Hours and Ready-Intent Waits (CF-0182 signal)

Measured from `todo/flow-*.log` (LAUNCH line to the last line or `Released the host power assertion`), one-minute bins,
8 slots:

| Window                      | Hours | Slot-hours | Slot-hours with fewer than 8 live | Share | All 8 empty                                    |
| --------------------------- | ----- | ---------- | --------------------------------- | ----- | ---------------------------------------------- |
| `2026-12-09T00:00Z` to now  | 24.5  | 195.9      | 91.0                              | 46%   | `05:10-05:58Z`, `19:44-19:59Z`, `23:01-00:14Z` |
| Since the `21:53:21Z` audit | 2.6   | 20.8       | 17.8                              | 86%   | `23:01Z-00:14Z` (73 min, CF-0182)              |

- Hourly mean live flows, 2026-12-09: `00h 4.9`, `01h 7.7`, `02h 8.0`, `03h 6.3`, `04h 3.6`, `05h 0.3`, `06-10h 4.0`,
  `11h 5.7`, `15h 7.3`, `18h 5.1`, `19h 2.7`, `20h 2.1`, `21h 1.0`, `22h 2.7`, `23h 0.0`.
- This is an upper bound on idle time: whether beans were ready in every idle minute is not recorded (bean `0886` makes
  the coordinator check and the audit measure both, from the same source).
- Ready intent to merge: 60-102 min from flow verify to queue entry (human merge step), then 9.5-30.3 min in the queue.
  Merges no longer hold slots (commit `1187dab`), so this wait costs PR latency, not slot time.

## Coordinator Failures Since the Last Audit

| Row     | Class                           | Time cost           | Measured signal now                               | Bean                                             |
| ------- | ------------------------------- | ------------------- | ------------------------------------------------- | ------------------------------------------------ |
| CF-0181 | brief (unawaited launch)        | none (run survived) | repeat of CF-0177 the same day: rule broken again | **0605** extended (repeat, wrapper must enforce) |
| CF-0182 | overlap-scheduling (idle slots) | about 8 slot-hours  | idle slot-hours (table above)                     | **0886** extended                                |

Earlier rows named in the brief: `CF-0175` (launch before the prototype's full suite) and `CF-0180` (coverage refusal)
did not recur in this window (beans 0580 and 0775 landed in `445316d`). `CF-0176`/`CF-0179` (stale brief preconditions):
no driver refusal since. The runner-image preflight step ran on 7 launches or resumes since `21:53Z`: 0 rebuilds, 0
waits, longest 13.7 s. `preflight:base-ci` waited 1,224 s once (`21:39-21:59Z`, resume of `hac-s3-test-time-logged`) and
refused on a capacity-cancelled macOS job; bean 0885 (`0d08b2c`) now treats that as capacity. `#713`-style merges before
Stage 5: none; every window PR merged after its flow's verify step.

## Examined and Found in Order

- 5 HAC flows in the window: all approved at review iteration 1 with 0 resolver passes; calibration 168-268 s.
- HAC docstrings 9, prose 3, `# why:` 1,017 (+1); Coherence unchanged; 0 reverts in both windows.
- HAC tokens median 230,553 (`n=121/651`, was 219,077); duration median 982.35 s (was 990.0 s); diff median 436.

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

## 12-Aspect Signals: `holon-agentic-coder`

| Aspect                                                     | Measured Signals                                                                                                                                         | Target                        |
| ---------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=1, hubs=10, unimported=0                                                                                                                          | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=508 (75052L), >200=126, >350=17, over=0, orphaned=1, stale=6, wrappers=221, ratchet_wrappers=257/4713 (5.45%)                                  | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=15, max_nesting=4, noqa=22                                                                                                                        | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[mypy], env_reads=75, sys_exit=61                                                                                      | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=9, why=1017, other_prose=3                                                                                                                | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                         | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=584 (158089L, 7212 tests), unittest=0, >900L=0; flakiness=NOT_MEASURED                                                                        | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=144, silent_pass=0                                                                                                           | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=4, skip_review_mentions=0, touch_precision=0.951                                                | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, pending=1185f/12575r, kb=617, wisdom=7                                                                                     | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=0, cals=651, ev_err_med=11.52, bug_drag=23, pass@1=0.836735 (41/49)                                                       | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=982.35s, tokens_med=230553.0 (121/651, 18.6%), diff_med=436.0; tool_fail_rate=0.0 (0/525 calls, 10/617 executions); compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `patch_to_verdict_latency_seconds`: NOT_MEASURED: CI check timestamps require GitHub API logs outside local git
- `test_flakiness_rate`: NOT_MEASURED: read-only audit does not execute multi-seed test suites

## 12-Aspect Signals: `holon-coherence`

| Aspect                                                     | Measured Signals                                                                                                                                       | Target                        |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=10, unimported=0                                                                                                                        | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=119 (14457L), >200=14, >350=0, over=0, orphaned=0, stale=5, wrappers=49, ratchet_wrappers=NOT_MEASURED                                       | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=14, max_nesting=4, noqa=4                                                                                                                       | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[mypy], env_reads=5, sys_exit=11                                                                                     | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=43, other_prose=0                                                                                                                | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                       | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=111 (29048L, 1497 tests), unittest=0, >900L=0; flakiness=NOT_MEASURED                                                                       | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=5, silent_pass=0                                                                                                           | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=2, skip_review_mentions=0, touch_precision=0.991                                              | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=16, pending=312f/2775r, kb=95, wisdom=4                                                                                     | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=129, ev_err_med=0.55, bug_drag=0, pass@1=0.907407 (49/54)                                                      | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=240.75s, tokens_med=107878.0 (29/129, 22.5%), diff_med=311.0; tool_fail_rate=0.0 (0/152 calls, 6/134 executions); compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `patch_to_verdict_latency_seconds`: NOT_MEASURED: CI check timestamps require GitHub API logs outside local git
- `target_shallow_wrapper_ratchet`: NOT_MEASURED: scripts/check_shallow_wrappers.py not present in repository
- `test_flakiness_rate`: NOT_MEASURED: read-only audit does not execute multi-seed test suites

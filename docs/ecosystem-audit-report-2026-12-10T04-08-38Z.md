# Ecosystem Audit Report (2026-12-10T04:08:38Z)

- **Target**: `9.5+ / 10` per aspect (**advisory only**; latch first, no hard fail yet)
- **Repositories audited**: 2

## Snapshot Metrics

| Metric                                                    |                  holon-agentic-coder |                     holon-coherence |
| --------------------------------------------------------- | -----------------------------------: | ----------------------------------: |
| Commit                                                    |          `d6a458669` (`origin/main`) |         `ec459ee17` (`origin/main`) |
| Source files / LOC                                        |                         508 / 74,997 |                        119 / 14,457 |
| Return-typed %                                            |                               100.0% |                              100.0% |
| Files >200L / >350L / >400L                               |                        126 / 17 / 15 |                          14 / 0 / 0 |
| Max CC / Max nesting                                      |                               15 / 4 |                              14 / 4 |
| Import cycles                                             |                                    1 |                                   0 |
| Shallow wrappers (audit AST)                              |                           190 (4.1%) |                           49 (5.6%) |
| Shallow wrappers (target ratchet script: count/functions) |                     218/4678 (4.66%) |                        NOT_MEASURED |
| Bare / broad / silent except                              |                          0 / 144 / 0 |                           0 / 5 / 0 |
| Docstrings / `# why:` / prose                             |                         9 / 1018 / 3 |                          0 / 43 / 0 |
| Tests (`test_*` / LOC / unittest)                         |                  7,242 / 158,854 / 0 |                  1,497 / 29,048 / 0 |
| Budgets (over / orphaned / stale)                         |                            0 / 1 / 6 |                           0 / 0 / 5 |
| Pending fragments (files / rows)                          |                         1218 / 12736 |                          312 / 2775 |
| Held-out pass@1                                           |             0.836735 (41/49), open 8 |            0.907407 (49/54), open 5 |
| Tool-call failure rate (measured/total executions)        | 0.0 (0/525 calls, 10/628 executions) | 0.0 (0/152 calls, 6/134 executions) |
| Reverts in window                                         |                                 0/50 |                                0/50 |

## Baseline Latch Comparison

- **Improved**: 11 | **Unchanged**: 4 | **Regressed**: 1 | **Skipped (`NOT_MEASURED`)**: 1
- Regression `holon-agentic-coder` `agent_loop.knowledge.pending_fragment_files`: 423 -> 1218 (delta 795.0)

## Three-Target Scorecard (HAC, Coherence, harness)

Audit trigger: fifth merge. Since the `02:23:24Z` audit, HAC `#742`, `#743`, `#745`, `#748`, `#749`, `#750` and `#751`
merged (one queue run, `03:48:38-04:07:35Z`); `#740` and `#741` were counted in the last audit. Compared with
`docs/ecosystem-audit-report-2026-12-10T02-23-24Z.md`. HAC was measured at `origin/main` `d6a458669` and Coherence at
`ec459ee17` (no merge since `COH #169`), with `--baseline todo/ecosystem-baseline-hac.json`. The harness was measured at
`HEAD` `b4ae40974` in a second run with `--repo <harness root> --ref HEAD`, because `--ref` is global (bean `0886`), and
its column was merged in here by hand. Harness source and tests did not change since `30259363d` (`git diff --stat` is
empty for `.agents/scripts`, `.agents/skills` and `tests`).

| #   | Aspect                        | HAC (vs 02:23)   | COH (vs 02:23) | Harness (vs 02:23) | Beans (improvement, large increments)                     |
| --- | ----------------------------- | ---------------- | -------------- | ------------------ | --------------------------------------------------------- |
| 1   | Architecture & boundaries     | 9.0 (=)          | **9.6** (=)    | 9.0 (=)            | HAC 0531; harness 0895                                    |
| 2   | Modularity & sizing           | 8.8 (+0.2)       | **9.5** (=)    | 5.5 (=)            | HAC 0713 (218 to <100 to 0), 0746; harness 0894           |
| 3   | Complexity & control flow     | **9.5** (=)      | **9.6** (=)    | 4.5 (=)            | harness 0890 (CC 105 to 15)                               |
| 4   | Clean code & idiomatic Python | 8.9 (=)          | 9.4 (=)        | 6.5 (=)            | HAC 0533; harness 0891                                    |
| 5   | Self-documenting code         | **9.8** (=)      | **9.6** (=)    | **9.5** (=)        | -                                                         |
| 6   | Extensibility & seams         | 9.0 (=)          | 9.4 (=)        | 6.5 (=)            | HAC 0794; harness 0895                                    |
| 7   | Verification & determinism    | 9.4 (=)          | **9.5** (=)    | 8.0 (=)            | HAC 0759, 0898                                            |
| 8   | Resilience & failure modes    | **9.5** (=)      | **9.6** (=)    | 7.5 (=)            | HAC 0897, **0901**; harness 0892, 0605                    |
| 9   | Security & guardrails         | **9.6** (=)      | **9.7** (=)    | 8.5 (=)            | -                                                         |
| 10  | Observability & knowledge     | 8.8 (=)          | 8.0 (=)        | 7.0 (=)            | HAC 0636 (1,218 to <100 to 0); COH 0620; 0887             |
| 11  | Self-improvement efficacy     | 9.4 (=)          | **9.5** (=)    | 6.2 (-0.3)         | 0605 (rule broken 4 more times), 0888 (0409 third cut)    |
| 12  | Loop efficiency & economics   | 7.8 (+0.3)       | 8.4 (=)        | 5.5 (=)            | **0901**, 0409, 0872, 0898, 0886 (idle 8%, over-cap 29 m) |
|     | **Mean (12 aspects)**         | **9.13** (+0.05) | **9.32** (=)   | **7.02** (-0.02)   | At 9.5+: HAC 3, 5, 8, 9; COH 1, 2, 3, 5, 7, 8, 9, 11; H 5 |

Score changes:

- **HAC 2 +0.2:** the target's own wrapper ratchet fell from `253` to `218 / 4,678` (5.37% to 4.66%), and the audit AST
  count from `221` to `190`. Four wave-1 slices of bean 0713 merged (`#743`, `#745`, `#748`, `#749`) and four more are
  open (`#744`, `#752`, `#753`, `#754`). The large increment (to under 100) is in progress; files over 350 lines are
  still 17 (bean 0746).
- **HAC 12 +0.3:** idle slot share fell from 50% to 8%. Seven PRs merged in one queue run, and every approved flow
  except `#744` (6 iterations, one halt) was approved at iteration 1 or 2. Held below 8: two wrappers were killed at the
  2 h mark (CF-0186, CF-0189), 0409 v2 spent about 1.5 h on a scope miss (CF-0192), and the median of completed Stage 3
  runs rose from 1,347 s to 1,899 s under host load.
- **Harness 11 -0.3:** the rule "launch the flow wrapper in the background with a short await" was broken four more
  times (CF-0186, CF-0188, CF-0189, CF-0191), after CF-0036, CF-0038, CF-0177 and CF-0181. The ledger repeat rate is
  94.3% (was 94.1%). A rule held only in brief text does not stick (bean `0605`).

### Harness signals (`holon-agentic-coder-ref-metadata@b4ae40974`, `HEAD`)

The harness source is unchanged since `30259363d`:

- Size: 55 source files / 18,673 LOC; 51 test files / 11,658 LOC / 727 tests; 2 test files over 900 lines.
- Typing and complexity: return typing 83.5%, no type checker; max CC 105 (`bean_progress.build_in_flight_rows`),
  nesting 8, 57 `noqa`.
- Structure: 0 cycles; 77 shallow wrappers (8.8%).
- Errors and comments: bare / broad / silent except 0 / 11 / 6; docstrings / `# why:` / prose 0 / 41 / 0.
- Supply chain and history: 0 unpinned actions and `FROM`; 0 reverts in the last 50 commits.
- Hot files: bean 0713 (12 touches in 50 commits), the coordinator ledger (7) and `.agents/invariants.yml` (5).
- Coordinator ledger: 193 rows, `+7` (CF-0186 to CF-0192).

`NOT_MEASURED` as before: budgets, ratchet wrappers, knowledge, pass@1, tokens, duration and tool-call failure rate.

## Qualitative Review (Aspects 6, 8, 9, 10, 11, 12)

- **6 Extensibility (HAC 9.0, COH 9.4, harness 6.5; unchanged).** The wave-1 slices inline pass-through wrappers at
  their call sites and keep the ones that are test seams, each with its reason stated in the intent. That is the right
  shape. No new seam was added.
- **8 Resilience (HAC 9.5).**
  - Done well: the two wrappers killed at 2 h (0829, 0867) resumed from their checkpoints with no work lost beyond one
    re-run of execute (about 21 min).
  - Could be better: Stage 4 fails closed on a consensus blocker that has nothing left to resolve. `#744` halted at
    iteration 4 when the only objection was a nit that adjudication had already suppressed (bean `0901`).
- **9 Security & guardrails (HAC 9.6, COH 9.7, harness 8.5).**
  - HAC guardrail commits in the window fell from 2 to 1 (`#721`, already counted); 0 `--skip-review` mentions; touch
    precision 0.951 and recall 0.920 (=).
  - All 7 queued PRs passed every required `merge_group` check before merging; 0 ejected.
- **10 Observability & knowledge (HAC 8.8, COH 8.0).** Pending fragments rose from 1,197 to 1,218. All 75 new execution
  rows landed as fragments and the canonical counts did not move (bean `0636`). Every Stage 4 halt and resume is in the
  flow log with its cause.
- **11 Self-improvement efficacy (HAC 9.4, COH 9.5, harness 6.2).**
  - Both targets: 0 reverts. HAC EV error median fell from 11.51 to 11.33; held-out pass@1 is unchanged (HAC `41/49`,
    open 8; COH `49/54`, open 5).
  - The large-increment rule is working on bean 0713: 35 wrappers in one wave, against 4 in `#741`.
  - It is failing on bean 0409, now on its third cut: v1 halted twice in Stage 3 and v2 halted twice in Stage 4 (bean
    `0888`).
  - No Goodhart sign: the ceiling (310) did not move and the count fell by inlining.
- **12 Loop economics (HAC 7.8, COH 8.4, harness 5.5).** The timing and idle tables follow.
  - Churn: `#744` ran 5 full re-reviews on an unchanged diff (about 38 min; beans `0409`, `0901`).
  - Duplicate CI: main-push CI re-ran all workflows on 5 SHAs that `merge_group` had just tested (bean `0872`).
  - Host load: one resolver pass took 1,618 s (`#746`, bean `0898`).

## Per-Step Timing (window flows since `02:23:24Z`)

Source: `todo/flow-*.log` step lines (17 logs, 16 launches or resumes since the last audit); PR and merge-queue
timelines from GitHub.

| Step                        | Count | Median       | Longest   | Note                                                            |
| --------------------------- | ----- | ------------ | --------- | --------------------------------------------------------------- |
| preflight (total)           | 16    | 22.1 s       | 378.4 s   | longest: 0409 v3, base-ci 362.5 s                               |
| preflight:base-ci           | 16    | 9.5 s        | 362.5 s   |                                                                 |
| preflight:runner-image      | 16    | 0.1 s        | 0.5 s     | 0 rebuilds, 0 refusals                                          |
| preflight:worktree          | 16    | 3.6 s        | 9.7 s     |                                                                 |
| preflight:overlap           | 12    | 5.6 s        | 11.7 s    |                                                                 |
| Stage 1 intent              | 11    | 59.5 s       | 77.0 s    |                                                                 |
| Stage 2 plan (opus 5.5)     | 12    | 233.5 s      | 272.7 s   |                                                                 |
| Stage 3 execute (completed) | 13    | 1,898.9 s    | 6,839 s   | was 1,347 s; 6,839 s is 0829 including its killed run (CF-0186) |
| Stage 3 execute (failed)    | 1     | 3,777.8 s    | 3,777.8 s | 0409 v1 (git timeout, CF-0184)                                  |
| Stage 4 review (approved)   | 9     | 883.5 s      | 3,506.1 s | longest `#746`: resolver pass 1,618 s, macOS shard queued 749 s |
| Stage 4 review (failed)     | 3     | 1,656.7 s    | 1,945.5 s | `#744` adjudication halt (0901); 0409 v2 scope halts (CF-0192)  |
| Stage 5 calibrate           | 7     | 195.9 s      | 317.0 s   |                                                                 |
| verify                      | 7     | 3.8 s        | 4.0 s     |                                                                 |
| verify to queue (human)     | 7     | 17.5 min     | 48.1 min  | the maintainer queued all 7 at 03:40-03:41Z as one batch        |
| merge queue                 | 7     | 15.0 min     | 26.2 min  | 6 groups; was 9.6 min for 2 PRs                                 |
| `#744` review iterations    | 6     | 8.3 min      | 17.5 min  | 5 full on an unchanged diff, 4 resolver passes changed nothing  |
| tests:slot-wait             | -     | NOT_MEASURED | -         | no full-suite slot yet (bean 0898)                              |
| ready intent held, reason   | -     | NOT_MEASURED | -         | not recorded (bean 0886)                                        |

Churn:

- 7 merged flows: each approved at review iteration 1; `#746` (0793) at iteration 2 after one resolver push.
- `#744`: 6 iterations and 1 halt, none caused by a defect in the change.
- 0409 v2: 2 Stage 4 halts on scope (CF-0192), a flow of about 1.5 h with no merge.
- 0829 and 0867: killed at 2 h by the launch timeout (CF-0186, CF-0189), costing one execute re-run.

## Aspect 12: Idle Slot-Hours (CF-0182 signal)

Window `02:23:24Z` to `04:08:38Z`, in one-minute bins with 8 slots. Each flow counts as live from its LAUNCH or RESUME
line to its last log line.

| Window                      | Hours | Slot-hours | Slot-hours with fewer than 8 live | Share | Minutes with 9 live |
| --------------------------- | ----- | ---------- | --------------------------------- | ----- | ------------------- |
| Since the `02:23:24Z` audit | 1.75  | 14.1       | 1.1                               | 8%    | 29 (CF-0187)        |

- Hourly mean live flows: `02h 8.0`, `03h 8.0`, `04h 4.1`. The 04h bin is 8 minutes long and ends while 4 flows were
  still running, so it overstates idle time.
- The CF-0182 fix (backfill at once, a drafter always running) cut idle from 50% to 8%. The over-cap side is not
  checked: 9 flows were live for 29 minutes on load 25-38, the condition that produced the git timeouts of bean 0897.
  The bean 0886 check now covers both sides.

## Coordinator Failures Since the Last Audit

| Row     | Class              | Time cost                                | Measured signal now                       | Bean          | HAC home                         |
| ------- | ------------------ | ---------------------------------------- | ----------------------------------------- | ------------- | -------------------------------- |
| CF-0186 | brief              | Stage 4 killed, one resume               | Stage 3 includes the killed run (6,839 s) | 0605 extended | `launcher/` detached supervision |
| CF-0187 | overlap-scheduling | host overload risk                       | minutes with 9 live flows (29)            | 0886 extended | `launcher/` admission            |
| CF-0188 | brief              | about 10 min and a relaunch              | launches with no stage line (1)           | 0605 extended | `launcher/` detached supervision |
| CF-0189 | brief              | about 2 h on one slot, orphaned executor | killed wrappers (2)                       | 0605 extended | `launcher/` detached supervision |
| CF-0190 | readiness-check    | post-merge 1.5 h late                    | not measured (merge to post-merge delay)  | 0791 extended | `holon status`, merge watcher    |
| CF-0191 | brief              | two flows killed, two wasted drivers     | see CF-0186 and CF-0189                   | 0605 extended | `launcher/` detached supervision |
| CF-0192 | intent-scope       | about 1.5 h, closed draft `#747`         | Stage 4 failed on out-of-touch-set (2)    | 0648 extended | Stage 1 scope derivation         |

Repeats, all high priority: four rows break the background-launch rule again (bean 0605). CF-0192 is the 61st
intent-scope row (bean 0648).

## Top Gaps (ranked by value)

1. The flow wrapper is still killable by its caller: four kills or deaths in 90 minutes (bean **0605**).
2. Review churn on unchanged diffs, and a halt on an already-suppressed nit (beans **0901**, **0409**).
3. Host load: Stage 3 median 1,899 s and resolver passes up to 27 min (bean **0898**); live flows over the cap (bean
   **0886**).
4. Main-push CI duplicates every merge-group run (bean **0872**).
5. HAC pending fragments at 1,218 and rising (bean **0636**); harness complexity and size unchanged (beans **0890**,
   **0894**).

## Examined and Found in Order

- `#742`, `#743`, `#745`, `#748`, `#749`, `#750` and `#751` all passed every `merge_group` check, with 0 ejections.
- `preflight:runner-image`: median 0.1 s, 0 rebuilds or refusals in 16 launches.
- HAC: max CC 15, nesting 4; docstrings 9, prose 3, `# why:` 1,018; return typing 100%.
- HAC loop figures: tokens median 254,405 (`n=132/662`); duration median 993.6 s; diff median 426.
- Coherence: no commit since `ec459ee17`; every signal unchanged.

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

## 12-Aspect Signals: `holon-agentic-coder`

| Aspect                                                     | Measured Signals                                                                                                                                        | Target                        |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=1, hubs=10, unimported=0                                                                                                                         | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=508 (74997L), >200=126, >350=17, over=0, orphaned=1, stale=6, wrappers=190, ratchet_wrappers=218/4678 (4.66%)                                 | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=15, max_nesting=4, noqa=22                                                                                                                       | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[mypy], env_reads=75, sys_exit=61                                                                                     | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=9, why=1018, other_prose=3                                                                                                               | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                        | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=590 (158854L, 7242 tests), unittest=0, >900L=0; flakiness=NOT_MEASURED                                                                       | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=144, silent_pass=0                                                                                                          | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=1, skip_review_mentions=0, touch_precision=0.951                                               | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, pending=1218f/12736r, kb=617, wisdom=7                                                                                    | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=0, cals=662, ev_err_med=11.33, bug_drag=23, pass@1=0.836735 (41/49)                                                      | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=993.6s, tokens_med=254404.5 (132/662, 19.9%), diff_med=426.0; tool_fail_rate=0.0 (0/525 calls, 10/628 executions); compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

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

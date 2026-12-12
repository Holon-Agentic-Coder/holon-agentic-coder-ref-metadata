# Ecosystem Audit Report (2026-12-10T07:06:42Z)

- **Target**: `9.5+ / 10` per aspect (**advisory only**; latch first, no hard fail yet)
- **Repositories audited**: 2

## Snapshot Metrics

| Metric                                                    |                  holon-agentic-coder |                     holon-coherence |
| --------------------------------------------------------- | -----------------------------------: | ----------------------------------: |
| Commit                                                    |          `b493beacb` (`origin/main`) |         `ec459ee17` (`origin/main`) |
| Source files / LOC                                        |                         512 / 75,044 |                        119 / 14,457 |
| Return-typed %                                            |                               100.0% |                              100.0% |
| Files >200L / >350L / >400L                               |                        124 / 15 / 14 |                          14 / 0 / 0 |
| Max CC / Max nesting                                      |                               15 / 4 |                              14 / 4 |
| Import cycles                                             |                                    1 |                                   0 |
| Shallow wrappers (audit AST)                              |                           135 (3.0%) |                           49 (5.6%) |
| Shallow wrappers (target ratchet script: count/functions) |                     141/4621 (3.05%) |                        NOT_MEASURED |
| Bare / broad / silent except                              |                          0 / 144 / 0 |                           0 / 5 / 0 |
| Docstrings / `# why:` / prose                             |                         9 / 1025 / 3 |                          0 / 43 / 0 |
| Tests (`test_*` / LOC / unittest)                         |                  7,286 / 159,658 / 0 |                  1,497 / 29,048 / 0 |
| Budgets (over / orphaned / stale)                         |                            0 / 1 / 8 |                           0 / 0 / 5 |
| Pending fragments (files / rows)                          |                         1254 / 13025 |                          312 / 2775 |
| Held-out pass@1                                           |             0.836735 (41/49), open 8 |            0.907407 (49/54), open 5 |
| Tool-call failure rate (measured/total executions)        | 0.0 (0/525 calls, 10/640 executions) | 0.0 (0/152 calls, 6/134 executions) |
| Reverts in window                                         |                                 0/50 |                                0/50 |

## Baseline Latch Comparison

- **Improved**: 11 | **Unchanged**: 4 | **Regressed**: 1 | **Skipped (`NOT_MEASURED`)**: 2
- Regression `holon-agentic-coder` `agent_loop.knowledge.pending_fragment_files`: 423 -> 1254 (delta 831.0)

## Three-Target Scorecard (HAC, Coherence, harness)

Audit trigger: fifth merge. Since the `04:08:38Z` audit, HAC `#744`, `#746`, `#752`, `#753`, `#754`, `#755`, `#757`,
`#758`, `#759`, `#760`, `#761` and `#762` merged in two queue runs (`04:24-05:18Z`, `06:30-07:03Z`). Compared with
`docs/ecosystem-audit-report-2026-12-10T04-08-38Z.md`. HAC was measured at `origin/main` `b493beacb` (`#762`) and
Coherence at `ec459ee17` (`COH #169`), with `--baseline todo/ecosystem-baseline-hac.json`. HAC `#763` (07:06:50Z) and
`COH #170` (07:07:16Z) merged seconds after the run and are not in these figures. The harness was measured at `HEAD`
`3817b3bf5` in a second run with `--repo <harness root> --ref HEAD` (`--ref` is still global, bean `0886`), and its
column was merged in here by hand. The harness wave `0890`, `0891`, `0892`, `0894`, `0895` landed since the last audit.

| #   | Aspect                        | HAC (vs 04:08) | COH (vs 04:08) | Harness (vs 04:08) | Beans (improvement, large increments)                |
| --- | ----------------------------- | -------------- | -------------- | ------------------ | ---------------------------------------------------- |
| 1   | Architecture & boundaries     | 8.9 (-0.1)     | **9.6** (=)    | 9.3 (+0.3)         | HAC 0531, 0537 (dead `review/workspace.py`)          |
| 2   | Modularity & sizing           | 9.1 (+0.3)     | **9.5** (=)    | 8.0 (+2.5)         | HAC 0713 (141 to 0), 0746, 0537; harness 0887        |
| 3   | Complexity & control flow     | **9.5** (=)    | **9.6** (=)    | 7.0 (+2.5)         | harness **0912** (76 E402 `noqa`), 0887 (`run_flow`) |
| 4   | Clean code & idiomatic Python | 9.0 (+0.1)     | 9.4 (=)        | 8.8 (+2.3)         | HAC 0533; harness **0912**                           |
| 5   | Self-documenting code         | **9.8** (=)    | **9.6** (=)    | **9.5** (=)        | -                                                    |
| 6   | Extensibility & seams         | 9.0 (=)        | 9.4 (=)        | 7.5 (+1.0)         | HAC 0794                                             |
| 7   | Verification & determinism    | 9.4 (=)        | **9.5** (=)    | 8.8 (+0.8)         | HAC 0759, 0898, 0905                                 |
| 8   | Resilience & failure modes    | **9.6** (+0.1) | **9.6** (=)    | 8.3 (+0.8)         | HAC 0901; harness 0605                               |
| 9   | Security & guardrails         | **9.6** (=)    | **9.7** (=)    | 8.5 (=)            | -                                                    |
| 10  | Observability & knowledge     | 8.7 (-0.1)     | 8.0 (=)        | 7.0 (=)            | HAC 0636 (1,254), 0904; COH 0620; 0887               |
| 11  | Self-improvement efficacy     | 9.4 (=)        | **9.5** (=)    | 7.0 (+0.8)         | **0911**, 0909, 0902 (CF-0193 repeat)                |
| 12  | Loop efficiency & economics   | 7.5 (-0.3)     | 8.4 (=)        | 5.3 (-0.2)         | 0383, 0872, 0886, **0911**, 0910                     |
|     | **Mean (12 aspects)**         | **9.13** (=)   | **9.32** (=)   | **7.92** (+0.90)   | At 9.5+: HAC 3, 5, 8, 9; COH 1, 2, 3, 5, 7, 8, 9, 11 |

Score changes:

- **HAC 1 -0.1:** `#759` inlined `reviewers_sandboxed` and left `flow/review/workspace.py` holding only
  `HOST_REVIEW_REFUSAL`, which no production code reads (one test of the export map does). Unimported modules 0 to 1.
  The import cycle (15 modules through `sandbox_executor.flow`) is unchanged.
- **HAC 2 +0.3:** the target's wrapper ratchet fell from `218 / 4,678` to `141 / 4,621` (4.66% to 3.05%); the audit AST
  count from `190` to `135`. Files over 350 lines fell from 17 to 15 (`#760`). Held back: stale budget overrides rose
  from 6 to 8 (10 shrinkable) because the cut shrank files without tightening their overrides (bean `0537`).
- **HAC 4 +0.1:** the mypy baseline went to 32 entries (`#761`).
- **HAC 8 +0.1:** `#746` (resume keeps done reviewers) and `#757` (no full re-review on an unchanged diff, bean 0409's
  third cut) merged.
- **HAC 10 -0.1:** pending fragments rose from 1,218 to 1,254 files (13,025 rows).
- **HAC 12 -0.3:** idle slot share rose from 8% to 22%. Stage 5 median rose from 196 s to 696 s, almost all of it
  merged-head CI wait (2.5 slot-hours in the window). Stage 4 approved median rose from 884 s to 1,919 s, and the
  review-iteration median from 1 to 2. Preflight `base-ci` median rose from 9.5 s to 125 s.
- **Harness 2/3/4/6/7/8 up:** the 0890-0895 wave. Source files over 350 lines went from 15 to 1, test files over 900
  from 2 to 0, and return typing from 83.5% to 100% with mypy in CI. Max CC fell from 105 to 66, and the 66 is the one
  exempt function, `run_flow`, waiting for its port (0887); every other function is at CC 15 or less. Nesting fell from
  8 to 5, broad and silent excepts from 11/6 to 8/0, and the 18 duplicate shell helpers to 0. Held back on 3: `noqa`
  rose from 57 to 85, 76 of them `E402` from 26 `sys.path` inserts (new bean **0912**).
- **Harness 11 +0.8:** five beans each landed in one or two large increments, each with a gate. One repeat in the
  ledger: CF-0193 repeats CF-0190 (bean `0902`, raised to high). Last window there were four.
- **Harness 12 -0.2:** the coordinator's idle share rose to 22%, and intent 0904 waited 12 min after its blocker merged.

### Harness signals (`holon-agentic-coder-ref-metadata@3817b3bf5`, `HEAD`)

- Size: 106 source files / 18,823 LOC (was 55 / 18,673 after the 0894 split). Tests: 58 files / 12,816 LOC / 767 tests,
  0 over 900 lines.
- Typing and complexity: return typing 100.0%, mypy configured; max CC 66 (`run_holon_flow.run_flow`, 1,418 lines,
  exempt for its port); next highest CC 15; nesting 5; 85 `noqa` (71 `E402`, 5 `E402, F401`, 6 `BLE001`).
- Structure: 0 cycles; 85 shallow wrappers (7.3%, was 77 / 8.8%).
- Errors and comments: bare / broad / silent except 0 / 8 / 0; docstrings / `# why:` / prose 0 / 51 / 0.
- Supply chain and history: 0 unpinned actions and `FROM`; 0 reverts in 50 commits. Guardrail commits: 5, all the wave's
  new gates (tightening, none loosening).
- Coordinator ledger: 194 rows, `+1` (CF-0193).

`NOT_MEASURED` as before: budgets, ratchet wrappers, knowledge, pass@1, tokens, duration, tool-call failure rate and
slice economics (no harness flows).

## Slice Economics (bean 0908 metrics)

From `agent_loop.slice_economics` (all flows with a state file), with `gh` figures filled by hand for the 12 window PRs.

| Signal                                                        | HAC                        | COH                      |
| ------------------------------------------------------------- | -------------------------- | ------------------------ |
| Flows / merged / with slot-hours                              | 164 / 154 / 162            | 49 / 48 / 48             |
| `risk_adjusted_ev_per_slot_hour` (overall)                    | 54.6                       | 6.2                      |
| EV per slot-hour: small / medium / large                      | 59.5 / 38.9 / 26.1         | 6.2 / 8.4 / NOT_MEASURED |
| Flows per band: small / medium / large / unbanded             | 144 / 9 / 1 / 10           | 44 / 4 / 0 / 1           |
| Calibration error median: small / medium / large (Aspect 11)  | 3.08 / 2.15 / 4.67         | 0.52 / 0.88 / -          |
| Entropy: calibration error median / variance; slot-h variance | 3.09 / 20.36; 0.615        | 0.53 / 0.20; 0.039       |
| Risk: halt rate / resume rate                                 | 0.012 / 0.335              | 0.0 / 0.286              |
| Entropy-risk correlation (Pearson)                            | 0.19                       | 0.20                     |
| Review iterations, window median (gh, by hand)                | 2 (1 x5, 2 x5, 3 x1, 6 x1) | - (`#170` after the run) |
| Merge-queue wait, window median / longest (gh, by hand)       | 19.2 min / 24.4 min        | -                        |
| Maintainer ready-to-queue, window median / longest (by hand)  | 9.7 min / 61.3 min         | -                        |
| Re-cuts in window (by hand)                                   | 1 of 12 (`#757` = 0409 v3) | 0                        |
| Diff dispersion / concerns per intent                         | NOT_MEASURED               | NOT_MEASURED             |

Reading:

- **The script's risk figures are not trustworthy yet (new bean `0911`).** It reads only the latest wrapper run per
  slug, so halts in earlier attempts vanish. Halt rate reads 0.012, but the gh-timeline audit of 718 PRs found 0.14-0.18
  per band in December. EV per slot-hour reads 54.6, about 3x the portfolio 18.5 / 7.1 / 5.2 from the same audit. Resume
  rate is 0.335, so a third of the flows have slot-hours missing from the denominator.
- **Small beats large on this figure, but the figure favours splitting.** EV is scored per PR on a capped scale (bean
  `0909`), so the band order (59.5 > 38.9 > 26.1, with one large flow) is not evidence for small slices. Keep the 0908
  sizing policy: cap concerns, not files.
- **EV scales differ between targets.** Coherence EV is about 1/100 of HAC's (`COH #170` predicted 0.47), so 6.2 vs 54.6
  says nothing about which target pays better (extended `0909`).
- **Entropy and risk are weakly coupled** (r 0.19 and 0.20), in line with the 0908 finding (rho at most 0.13 for
  re-cuts). Tracking them separately is justified.
- **Review iterations rose:** 7 of 12 window PRs needed 2 or more iterations (median 2, was 1). `#744` took 6 and `#759`
  (49 files, the only large-band PR) took 3 and 4,078 s of review. Both are within the 0910 stop rule (halt at more
  than 4) except `#744`, which predates it.

## Qualitative Review (Aspects 6, 8, 9, 10, 11, 12)

- **6 Extensibility (HAC 9.0, COH 9.4, harness 7.5).** `#760` split the scaffold executor run along its stage seam. The
  harness now has one shared shell helper module (0895), so the duplicate `git`/`gh`/`run` definitions are gone.
- **8 Resilience (HAC 9.6).**
  - Done well: `#746` keeps reviewers that already finished when a run resumes, and `#757` skips a full re-review when
    the resolver pushes nothing new. That was the 18-iteration churn class of bean 0409, now on its third cut.
  - Could be better: one 0713 slice (`hac-shallow-w1-calibration`) exited 1 after a 6.3 s Stage 4 failure, resumed for 6
    min and was re-cut as v2 (`#765`, still running).
- **9 Security & guardrails (HAC 9.6, COH 9.7, harness 8.5).** `#752` touched five CI and hygiene check scripts while
  inlining wrappers. The diff is behaviour-preserving: the same git commands and the same refusal texts, and every
  `# why:` moved with its line. There were 0 `--skip-review` mentions; touch precision is 0.952.
- **10 Observability & knowledge (HAC 8.7).** Every window step is in the flow logs with its duration, and Stage 5 logs
  its excluded CI wait. Pending fragments keep rising (bean `0636`); `0904` (the engine commits its own pending rows) is
  drafted and now unblocked.
- **11 Self-improvement efficacy (HAC 9.4, COH 9.5, harness 7.0).**
  - Both targets have 0 reverts. HAC EV error median fell from 11.33 to 11.13; held-out pass@1 is unchanged (HAC
    `41/49`, open 8; COH `49/54`, open 5).
  - The large-increment rule worked on 0713 (ratchet 218 to 141 in 7 PRs in this window) and on the harness wave (five
    beans, one turn each).
  - No Goodhart sign: the ceiling (310) did not move, and the count fell by inlining and deletion.
- **12 Loop economics (HAC 7.5, COH 8.4, harness 5.3).** The timing and idle tables follow. The largest removable wait
  is Stage 5's merged-head CI wait (bean `0383`): 2.5 slot-hours in 3 hours.

## Per-Step Timing (window flows since `04:08:38Z`)

Source: `todo/flow-*.log` step lines (18 logs, 17 runs with steps in the window); PR and merge-queue timelines from
GitHub.

| Step                          | Count | Median       | Longest   | Note                                                       |
| ----------------------------- | ----- | ------------ | --------- | ---------------------------------------------------------- |
| preflight (total)             | 11    | 137.4 s      | 675.9 s   | was 22.1 s; driven by base-ci                              |
| preflight:base-ci             | 11    | 125.4 s      | 663.6 s   | was 9.5 s; waits on main-push CI after queue merges (0872) |
| preflight:runner-image        | 11    | 0.1 s        | 37.3 s    | one COH image check                                        |
| preflight:worktree            | 11    | 3.3 s        | 5.9 s     |                                                            |
| preflight:overlap             | 10    | 7.4 s        | 8.7 s     |                                                            |
| Stage 1 intent                | 10    | 42.5 s       | 61.5 s    |                                                            |
| Stage 2 plan (opus 5.5)       | 11    | 210.0 s      | 752.9 s   | longest: 0533 mypy baseline                                |
| Stage 3 execute (completed)   | 13    | 1,714.6 s    | 2,459.4 s | was 1,899 s; longest: 0898 full-suite test slots           |
| Stage 4 review (approved)     | 16    | 1,919.2 s    | 4,078.1 s | was 884 s; longest `#759` (3 iterations, 49 files)         |
| Stage 4 review (failed)       | 1     | 6.3 s        | 6.3 s     | hac-shallow-w1-calibration, re-cut as v2                   |
| Stage 5 calibrate             | 15    | 695.5 s      | 1,351.3 s | was 196 s; deferred-head CI wait median 582 s (0383)       |
| Stage 5 deferred-head CI wait | 16    | 581.7 s      | 1,236.5 s | total 7,652 s                                              |
| Stage 5 final-head CI wait    | 15    | 1.9 s        | 579.0 s   | total 1,450 s                                              |
| verify                        | 15    | 3.9 s        | 4.3 s     |                                                            |
| wrapper run (exit 0)          | 15    | 4,465.1 s    | 6,653.1 s |                                                            |
| PR created to merged          | 12    | 82.3 min     | 122.1 min |                                                            |
| verify to queue (maintainer)  | 10    | 9.7 min      | 61.3 min  | was 17.5 min; second batch queued at 06:30Z                |
| merge queue                   | 12    | 19.2 min     | 24.4 min  | was 15.0 min; 2 runs of 6 PRs, 0 ejections                 |
| tests:slot-wait               | -     | NOT_MEASURED | -         | 0898 (full-suite slots) PR `#764` still in Stage 5         |
| ready intent held, reason     | -     | NOT_MEASURED | -         | not recorded (0886); 0904 held on `#759` overlap, by hand  |

Churn (pipeline and review runs not caused by a defect in the change):

- 16 Stage 5 runs each waited once more for CI on a head that only added the calibration report and ledger rows (bean
  `0383`).
- 12 queue merges each started a full main-push CI set that the next launches waited on in `base-ci` (bean `0872`).
- `#744`: 6 review iterations (counted last audit; merged in this window).

## Aspect 12: Idle Slot-Hours (CF-0182 signal)

Window `04:08:38Z` to `07:06:42Z`, one-minute bins, 8 slots; a flow is live from its LAUNCH or RESUME line to its last
log line (live wrapper processes count to the end of the window).

| Window                      | Hours | Slot-hours | Slot-hours with fewer than 8 live | Share | Minutes with 9 live |
| --------------------------- | ----- | ---------- | --------------------------------- | ----- | ------------------- |
| Since the `04:08:38Z` audit | 2.98  | 23.9       | 5.25                              | 22%   | 0                   |

- Hourly mean live flows: `04h 7.8`, `05h 7.3`, `06h 4.4`, `07h 1.0` (7 minutes).
- From `06:43Z` one flow was live (0713 calibration v2). Intent 0904 was held from `06:00Z` on overlap with `#759`,
  which merged at `06:54Z`; at `07:06Z` 0904 was still unlaunched. The over-cap side is clean: 0 minutes with 9 live
  flows.

## Coordinator Failures Since the Last Audit

| Row     | Class           | Time cost                                      | Measured signal now                      | Bean               | HAC home                      |
| ------- | --------------- | ---------------------------------------------- | ---------------------------------------- | ------------------ | ----------------------------- |
| CF-0193 | readiness-check | stale ready list twice, post-merge 30 min late | not measured (merge to post-merge delay) | 0902 (raised high) | `holon status`, merge watcher |

This is a repeat of CF-0190 (the same `pr_readiness.py` gap, the second row in 3 hours), so it is high priority. The
merge-queue watcher (bean 0906) would close it from the other side.

## Top Gaps (ranked by value)

1. Stage 5 waits again for CI on a calibration-only head: 2.5 slot-hours in 3 hours, the calibrate median up 3.5x (bean
   **0383**).
2. Idle slots back to 22%, with an unblocked intent unlaunched (bean **0886**, raised to high).
3. The slice-economics risk figures undercount halts about 10x and overstate EV per slot-hour about 3x, so drafters
   ranking by them would under-price risk (new bean **0911**); EV scales differ by target (bean **0909**).
4. Main-push CI duplicates every queue run, and launches now wait a median 125 s (up to 11 min) in `base-ci` (bean
   **0872**).
5. Harness: 76 `E402` `noqa` from `sys.path` inserts (new bean **0912**); `run_flow` CC 66 waits on its port (0887).
6. HAC: stale overrides 8 and a dead `review/workspace.py` (bean **0537**); pending fragments 1,254 (bean **0636**).

## Examined and Found in Order

- All 12 window PRs passed every `merge_group` check, with 0 ejections, in two queue runs of 6.
- `#752`'s edits to guardrail scripts are behaviour-preserving inlines (checked in the diff).
- HAC: max CC 15, nesting 4; return typing 100%; docstrings 9, prose 3, `# why:` 1,025; 0 reverts in 50 commits.
- HAC loop figures: tokens median 318,452 (`n=144/674`); duration median 1,009.8 s; diff median 416.
- `preflight:runner-image`: median 0.1 s, 0 refusals in 11 launches; `preflight:overlap` at most 8.7 s.
- Coherence: no commit measured (`#170` merged after the run); every signal unchanged.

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

## 12-Aspect Signals: `holon-agentic-coder`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                      | Target                        |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=1, hubs=10, unimported=1                                                                                                                                                                                                       | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=512 (75044L), >200=124, >350=15, over=0, orphaned=1, stale=8, wrappers=135, ratchet_wrappers=141/4621 (3.05%)                                                                                                               | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=15, max_nesting=4, noqa=22                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[mypy], env_reads=75, sys_exit=61                                                                                                                                                                   | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=9, why=1025, other_prose=3                                                                                                                                                                                             | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=594 (159658L, 7286 tests), unittest=0, >900L=0; flakiness=NOT_MEASURED                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=144, silent_pass=0                                                                                                                                                                                        | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=2, skip_review_mentions=0, touch_precision=0.952                                                                                                                             | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, pending=1254f/13025r, kb=617, wisdom=7                                                                                                                                                                  | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=0, cals=674, ev_err_med=11.13, bug_drag=23, size_cal_err(s/m/l)=3.08/2.145/4.665, entropy_risk_corr=0.192, pass@1=0.836735 (41/49)                                                                     | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=1009.8s, tokens_med=318451.5 (144/674, 21.4%), diff_med=416.0; tool_fail_rate=0.0 (0/525 calls, 10/640 executions); ev_per_slot_h=54.632 (s/m/l=59.532/38.902/26.149), halt=0.012, resume=0.335; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `patch_to_verdict_latency_seconds`: NOT_MEASURED: CI check timestamps require GitHub API logs outside local git
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `slice_merge_queue_wait_median`: NOT_MEASURED: merge-queue enqueue and merge times live in the gh PR timeline
- `slice_recut_rate`: NOT_MEASURED: flow state files do not link a re-cut to the PR it replaces; the EV numerator
  assumes no re-cut
- `slice_review_iterations_median`: NOT_MEASURED: review iterations per PR live in the gh PR review timeline
- `test_flakiness_rate`: NOT_MEASURED: read-only audit does not execute multi-seed test suites

## 12-Aspect Signals: `holon-coherence`

| Aspect                                                     | Measured Signals                                                                                                                                                                                                                     | Target                        |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=10, unimported=0                                                                                                                                                                                                      | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=119 (14457L), >200=14, >350=0, over=0, orphaned=0, stale=5, wrappers=49, ratchet_wrappers=NOT_MEASURED                                                                                                                     | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=14, max_nesting=4, noqa=4                                                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[mypy], env_reads=5, sys_exit=11                                                                                                                                                                   | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=43, other_prose=0                                                                                                                                                                                              | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=111 (29048L, 1497 tests), unittest=0, >900L=0; flakiness=NOT_MEASURED                                                                                                                                                     | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=5, silent_pass=0                                                                                                                                                                                         | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=2, skip_review_mentions=0, touch_precision=0.991                                                                                                                            | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=16, pending=312f/2775r, kb=95, wisdom=4                                                                                                                                                                   | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=10, cals=129, ev_err_med=0.55, bug_drag=0, size_cal_err(s/m/l)=0.516/0.879/NOT_MEASURED, entropy_risk_corr=0.199, pass@1=0.907407 (49/54)                                                             | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=240.75s, tokens_med=107878.0 (29/129, 22.5%), diff_med=311.0; tool_fail_rate=0.0 (0/152 calls, 6/134 executions); ev_per_slot_h=6.241 (s/m/l=6.167/8.369/NOT_MEASURED), halt=0.0, resume=0.286; compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `patch_to_verdict_latency_seconds`: NOT_MEASURED: CI check timestamps require GitHub API logs outside local git
- `slice_diff_package_dispersion`: NOT_MEASURED: calibration rows record files_changed, not paths per package
- `slice_intent_concerns`: NOT_MEASURED: intents record no count of distinct concerns
- `slice_merge_queue_wait_median`: NOT_MEASURED: merge-queue enqueue and merge times live in the gh PR timeline
- `slice_recut_rate`: NOT_MEASURED: flow state files do not link a re-cut to the PR it replaces; the EV numerator
  assumes no re-cut
- `slice_review_iterations_median`: NOT_MEASURED: review iterations per PR live in the gh PR review timeline
- `target_shallow_wrapper_ratchet`: NOT_MEASURED: scripts/check_shallow_wrappers.py not present in repository
- `test_flakiness_rate`: NOT_MEASURED: read-only audit does not execute multi-seed test suites

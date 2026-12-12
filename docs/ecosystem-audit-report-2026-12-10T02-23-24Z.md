# Ecosystem Audit Report (2026-12-10T02:23:24Z)

- **Target**: `9.5+ / 10` per aspect (**advisory only**; latch first, no hard fail yet)
- **Repositories audited**: 3

## Snapshot Metrics

| Metric                                                    |                  holon-agentic-coder |                     holon-coherence |              local-llm-eval |
| --------------------------------------------------------- | -----------------------------------: | ----------------------------------: | --------------------------: |
| Commit                                                    |          `c44abf491` (`origin/main`) |         `ec459ee17` (`origin/main`) | `11b72c782` (`origin/main`) |
| Source files / LOC                                        |                         508 / 75,083 |                        119 / 14,457 |                     3 / 784 |
| Return-typed %                                            |                               100.0% |                              100.0% |                        0.0% |
| Files >200L / >350L / >400L                               |                        126 / 17 / 15 |                          14 / 0 / 0 |                   1 / 1 / 1 |
| Max CC / Max nesting                                      |                               15 / 4 |                              14 / 4 |                      16 / 4 |
| Import cycles                                             |                                    1 |                                   0 |                           0 |
| Shallow wrappers (audit AST)                              |                           221 (4.8%) |                           49 (5.6%) |                    5 (9.3%) |
| Shallow wrappers (target ratchet script: count/functions) |                     253/4710 (5.37%) |                        NOT_MEASURED |                NOT_MEASURED |
| Bare / broad / silent except                              |                          0 / 144 / 0 |                           0 / 5 / 0 |                   0 / 0 / 0 |
| Docstrings / `# why:` / prose                             |                         9 / 1018 / 3 |                          0 / 43 / 0 |                   0 / 0 / 0 |
| Tests (`test_*` / LOC / unittest)                         |                  7,227 / 158,470 / 0 |                  1,497 / 29,048 / 0 |                76 / 891 / 0 |
| Budgets (over / orphaned / stale)                         |                            0 / 1 / 6 |                           0 / 0 / 5 |                NOT_MEASURED |
| Pending fragments (files / rows)                          |                         1197 / 12633 |                          312 / 2775 |                NOT_MEASURED |
| Held-out pass@1                                           |             0.836735 (41/49), open 8 |            0.907407 (49/54), open 5 |                NOT_MEASURED |
| Tool-call failure rate (measured/total executions)        | 0.0 (0/525 calls, 10/621 executions) | 0.0 (0/152 calls, 6/134 executions) |                NOT_MEASURED |
| Reverts in window                                         |                                 0/50 |                                0/50 |                        0/13 |

## Baseline Latch Comparison

- **Improved**: 11 | **Unchanged**: 4 | **Regressed**: 1 | **Skipped (`NOT_MEASURED`)**: 1
- Regression `holon-agentic-coder` `agent_loop.knowledge.pending_fragment_files`: 423 -> 1197 (delta 774.0)

## Three-Target Scorecard (HAC, Coherence, harness)

Audit trigger: maintainer `/ecosystem-audit` at `2026-12-10T02:22:19Z`. Compared with
`docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md`. HAC measured at `origin/main` `c44abf491` (after `#738`, `#739`,
`#740`, `#741`); Coherence at `ec459ee17` (no merges since the last audit); harness at `HEAD` `30259363d`, run
separately with `--repo <harness root> --ref HEAD` because `--ref` is global (bean `0886`), its column merged here by
hand. Auto-discovery picked up `apps/local-llm-eval` (`11b72c782`) this time; it is listed in the snapshot but not
scored, as in earlier audits (outside the two managed targets).

| #   | Aspect                        | HAC (vs 00:27)   | COH (vs 00:27) | Harness (vs 00:27) | Beans (improvement, large increments)                      |
| --- | ----------------------------- | ---------------- | -------------- | ------------------ | ---------------------------------------------------------- |
| 1   | Architecture & boundaries     | 9.0 (=)          | **9.6** (=)    | 9.0 (=)            | HAC 0531; harness 0895                                     |
| 2   | Modularity & sizing           | 8.6 (=)          | **9.5** (=)    | 5.5 (=)            | HAC 0713 (253 to <100 to 0), 0746; harness 0894            |
| 3   | Complexity & control flow     | **9.5** (=)      | **9.6** (=)    | 4.5 (=)            | harness 0890 (CC 105 to 15)                                |
| 4   | Clean code & idiomatic Python | 8.9 (=)          | 9.4 (=)        | 6.5 (=)            | HAC 0533; harness 0891                                     |
| 5   | Self-documenting code         | **9.8** (=)      | **9.6** (=)    | **9.5** (+5.5)     | harness 0889 landed (`d3dfd9c`)                            |
| 6   | Extensibility & seams         | 9.0 (=)          | 9.4 (=)        | 6.5 (=)            | HAC 0794; harness 0895                                     |
| 7   | Verification & determinism    | 9.4 (=)          | **9.5** (=)    | 8.0 (=)            | HAC 0759; **0898** (timeout-only full-suite failures)      |
| 8   | Resilience & failure modes    | **9.5** (-0.1)   | **9.6** (=)    | 7.5 (=)            | HAC **0897** (git timeout, stale index.lock); harness 0892 |
| 9   | Security & guardrails         | **9.6** (=)      | **9.7** (=)    | 8.5 (+1.0)         | harness 0893 landed (`d9e1d82`)                            |
| 10  | Observability & knowledge     | 8.8 (=)          | 8.0 (=)        | 7.0 (=)            | HAC 0636 (1,197 to <100 to 0); COH 0620; 0887 (HAC home)   |
| 11  | Self-improvement efficacy     | 9.4 (=)          | **9.5** (=)    | 6.5 (=)            | 0887 (CF rows without HAC home)                            |
| 12  | Loop efficiency & economics   | 7.5 (-0.1)       | 8.4 (=)        | 5.5 (=)            | **0898** (host load), 0886 (idle 50%), 0872 (duplicate CI) |
|     | **Mean (12 aspects)**         | **9.08** (-0.02) | **9.32** (=)   | **7.04** (+0.54)   | At 9.5+: HAC 3, 5, 8, 9; COH 1, 2, 3, 5, 7, 8, 9, 11; H 5  |

Score changes:

- **Harness 5 +5.5:** docstrings / prose `158 / 142 -> 0 / 0` (tests too), `# why:` `20 -> 41`, behind the fail-closed
  self-explaining check from bean `0889` (one turn, whole gap, as the large-increment rule asks).
- **Harness 9 +1.0:** unpinned actions / `FROM` `3 / 1 -> 0 / 0` with a fail-closed check (bean `0893`). Held below 9.5:
  the coordinator still breaks readiness rules by hand (CF-0183 repeats CF-0174; the wrapper fix, bean `0896`, landed at
  `cce159a` after it).
- **HAC 8 -0.1:** bean `0409`'s flow halted in Stage 3 on a 60 s `git status --porcelain` timeout, and its resume halted
  again on the `index.lock` the timed-out run left (CF-0184, bean `0897`). The engine neither retried the slow git call
  nor cleared the stale lock; a third launch was needed.
- **HAC 12 -0.1:** both window flows that finished (`#740`, `#741`) were approved at review iteration 1 and queued
  within a minute of their verify step, but host oversubscription (CF-0185) held three live flows in Stage 3 for 58-101
  min, against 1,145-1,549 s for the two that finished; idle slot share 50%.
- HAC 2: the target's own wrapper ratchet fell `257 -> 253 / 4,710` (`#741`, slice s15); bean 0713's wave 1 (10 slices)
  is in flight, so the score waits for the large increment.

### Harness signals (`holon-agentic-coder-ref-metadata@30259363d`, `HEAD`)

55 source files / 18,673 LOC; 51 test files / 11,658 LOC / 727 tests; return-typed 83.5%, no type checker; max CC 105
(`bean_progress.build_in_flight_rows`), nesting 8, 57 `noqa`; 0 cycles, 0 hubs, 0 unimported; shallow wrappers 77
(8.8%); bare/broad/silent except 0 / 11 / 6; docstrings / `# why:` / prose 0 / 41 / 0; 1 `unittest` import; 2 test files
over 900 lines; 0 unpinned actions, 0 unpinned `FROM`; reverts 0/50; hot files `.agents/invariants.yml` and bean `0412`
(7 touches each in 50 commits). Coordinator ledger 186 rows (`+3`: CF-0183 to CF-0185). `NOT_MEASURED`: budgets, ratchet
wrappers, knowledge, calibrations, pass@1, tokens, duration, tool-call failure rate, compaction loss, touch precision
(no holon-knowledge ledgers or benchmark entrypoint in the harness).

## Qualitative Review (Aspects 6, 8, 9, 10, 11, 12)

- **6 Extensibility (HAC 9.0, COH 9.4, harness 6.5; unchanged).** No seam changed in the window: `#740` adds a draft
  keyword to the existing PR-creation call rather than a new path, which is the right shape. The harness still carries
  18 duplicated git/gh/run helpers (bean `0895`).
- **8 Resilience (HAC 9.5).** Done well: `#740` keeps the flow PR a draft until Stage 5 ends, closing the `#713`-style
  merge-before-verify gap at the source. Could be better: an executor git call with a fixed 60 s timeout ends Stage 3
  under load and leaves an `index.lock` that makes the checkpoint resume fail closed on `checkout -b` (exit 128). The
  resume is idempotent for branches and ledgers but not for git's own lock files (bean `0897`).
- **9 Security & guardrails (HAC 9.6, COH 9.7, harness 8.5).** The merge queue's required checks gated `#740`/`#741`
  (one group, `merge_group` runs `01:33:03-01:41:31Z`, all green). HAC guardrail commits in window `4 -> 2`, touch
  precision 0.951 (=), 0 `--skip-review` mentions. The harness now pins every action and its watcher `FROM`.
- **10 Observability & knowledge (HAC 8.8, COH 8.0).** Every preflight sub-step is now timed (`preflight:overlap`,
  `runner-image`, `base-ci`, `worktree`, `prerequisites`, `auth-env`), so the timing table below needs no estimate for
  preflight. Pending fragments keep growing (`1,185 -> 1,197`; the latched baseline was 423, bean `0636`). Not recorded:
  why a drafted intent was not launched (`0424`'s `hac-reviewer-result-saved-early`, drafted `00:27Z`, unlaunched at
  `02:24Z`; bean `0886`), and the time a full-suite run waits for the host (bean `0898`).
- **11 Self-improvement efficacy (HAC 9.4, COH 9.5, harness 6.5).** 0 reverts in both targets; EV error median
  `11.52 -> 11.51`; held-out pass@1 unchanged (HAC `41/49`, open 8; COH `49/54`, open 5). Two harness beans from the
  last audit landed in one turn each (`0889`, `0893`), the large-increment pattern working. Repeats: CF-0183 is CF-0174
  broken again (image source commit vs live `origin/main`), now fixed by the wrapper (bean `0896`). CF-0182 to CF-0185
  were written after the "port harness learnings" rule but none names its HAC home (bean `0887` extended). No Goodhart
  sign: the wrapper count fell by inlining (`#741` 4 wrappers, approved 0/0/0), not by loosening the ratchet.
- **12 Loop economics (HAC 7.5, COH 8.4, harness 5.5).** See the timing and idle tables below. The human merge step
  shrank from 60-102 min (last audit) to under 1 min for `#740`/`#741`; queue time 9.6 min; flow verify to merge
  8.8-10.2 min. The cost moved into Stage 3: host load 47.85 / 63.45 / 57.52 at `02:24Z` with ten 0713 prototype suites
  plus 6 flows (CF-0185, bean `0898`). Main push CI re-ran all 7 workflows on `c44abf491`, the SHA the queue had just
  tested (bean `0872`).

## Per-Step Timing (window flows since `00:27:27Z`)

Source: `todo/flow-*.log` step and stage lines (8 logs, 11 launches/resumes); PR timelines from GitHub.

| Step                                | Count | Median       | Longest   | Note                                                        |
| ----------------------------------- | ----- | ------------ | --------- | ----------------------------------------------------------- |
| preflight (total)                   | 11    | 34.7 s       | 744.5 s   | longest: 0409 first launch, base-ci wait 699.5 s (CF-0183)  |
| preflight:base-ci                   | 11    | 10.6 s       | 699.5 s   | runs before runner-image since `cce159a` (bean 0896)        |
| preflight:runner-image              | 11    | 0.7 s        | 145.4 s   | one 143.3 s rebuild (0409 relaunch, main moved); 0 refusals |
| preflight:worktree                  | 11    | 5.1 s        | 71.0 s    |                                                             |
| preflight:prerequisites             | 11    | 1.7 s        | 38.6 s    | probe container exit timed out 60 s 4 times (slow exit)     |
| Stage 1 intent                      | 8     | 20.0 s       | 211.0 s   |                                                             |
| Stage 2 plan (opus 5.5)             | 7     | 203.0 s      | 642.0 s   | `stage:plan` step 933 s on s4-ci-line-at-verdict            |
| Stage 3 execute (completed)         | 2     | 1,347.0 s    | 1,549.0 s | `#740` 1,145 s, `#741` 1,549 s                              |
| Stage 3 execute (failed)            | 2     | 398 s        | 419 s     | 0409: git timeout, then stale index.lock (CF-0184)          |
| Stage 3 execute (in flight, 02:24Z) | 3     | 98 min       | 101 min   | waiting on `git status --porcelain` under load 48-63        |
| Stage 4 review                      | 2     | 1,840.1 s    | 2,103.3 s | iteration 1: 11.4 min / 20.6 min (`#740` waited PENDING_CI) |
| Stage 5 calibrate                   | 2     | 593.5 s      | 613.0 s   | `#740` excluded 123.5 s final-head CI wait                  |
| verify                              | 2     | 4.3 s        | 4.4 s     |                                                             |
| verify to queue                     | 2     | 0.3 min      | 0.6 min   | `#741` queued at `01:32:43Z`, 5 s after Stage 5 completed   |
| merge queue                         | 2     | 9.6 min      | 9.6 min   | one group, all green; was median 17.0 min                   |
| flow verify to merge                | 2     | 9.5 min      | 10.2 min  | was 60-102 min to queue entry alone                         |
| tests:slot-wait                     | -     | NOT_MEASURED | -         | no full-suite slot exists yet (bean 0898)                   |
| ready intent held, reason           | -     | NOT_MEASURED | -         | not recorded (bean 0886)                                    |

Churn: 2 finished flows, 1 pipeline run each to green, 1 review iteration each, 0 resolver passes; 0409 spent 3 launches
and 2 failed Stage 3 attempts (about 20 min of one slot) on load, not on a defect in its change.

## Aspect 12: Idle Slot-Hours (CF-0182 signal)

`00:27:27Z` to `02:23:24Z`, one-minute bins, 8 slots, LAUNCH/RESUME line to the last line or host-power release:

| Window                      | Hours | Slot-hours | Slot-hours with fewer than 8 live | Share | All 8 empty |
| --------------------------- | ----- | ---------- | --------------------------------- | ----- | ----------- |
| Since the `00:27:27Z` audit | 1.9   | 15.5       | 7.8                               | 50%   | never       |

- Hourly mean live flows: `00h 4.6`, `01h 4.0`, `02h 3.0` (flows still live at `02:24Z` whose log paused on `git status`
  are counted only to their last line, so this is an upper bound on idle; 6 wrappers were live at `02:24Z`).
- `01:33-02:11Z`: 3 live flows while the 10 wave-1 prototypes of bean 0713 ran their full suites (CF-0185); the slots
  were empty because drafting was slow, not because nothing was ready.
- Drafted, not launched: `0424` (`00:27Z`), `0747` and `0793` (`02:12-02:14Z`); the reason is not recorded (bean
  `0886`).

## Coordinator Failures Since the Last Audit

| Row     | Class             | Time cost                           | Measured signal now                         | Bean                     | HAC home                                   |
| ------- | ----------------- | ----------------------------------- | ------------------------------------------- | ------------------------ | ------------------------------------------ |
| CF-0183 | readiness-check   | one launch, about 12 min base-CI    | `preflight:base-ci` and `runner-image` time | 0896 (landed, `cce159a`) | `launcher/` preflight                      |
| CF-0184 | resume-checkpoint | about 20 min of one slot, 2 resumes | Stage 3 failed attempts (timing table)      | **0897** extended        | `entrypoint/partial_resume.py`, git runner |
| CF-0185 | verification      | about 4 full suites of 70 min       | Stage 3 in-flight time; slot wait (planned) | **0898** created         | `flow/` local test runner                  |

## Top Gaps (ranked by value)

1. Host oversubscription by concurrent full suites (CF-0185): Stage 3 at 58-101 min and a git-timeout halt (beans
   **0898**, **0897**).
2. Idle slots 50% with ready intents held for an unrecorded reason (bean **0886**).
3. Harness complexity and size: max CC 105, 15 files over 350 lines (beans **0890**, **0894**).
4. HAC pending ledger fragments 1,197 and rising, the only latched-baseline regression (bean **0636**).
5. Duplicate main-push CI after every queue merge (bean **0872**).

## Examined and Found in Order

- `#740` and `#741`: approved 0/0/0 at iteration 1, green final heads, merged through the queue after their Stage 5.
- HAC docstrings 9, prose 3, `# why:` 1,018 (+1); max CC 15, nesting 4; return typing 100% with mypy.
- HAC tokens median 245,644 (`n=125/655`, was 230,553); duration median 987.25 s (was 982.35 s); diff median 433.
- `preflight:runner-image` after base-ci (bean 0896): 0 refusals on the 4 launches/resumes after `cce159a`.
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

## 12-Aspect Signals: `holon-agentic-coder`

| Aspect                                                     | Measured Signals                                                                                                                                         | Target                        |
| ---------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=1, hubs=10, unimported=0                                                                                                                          | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=508 (75083L), >200=126, >350=17, over=0, orphaned=1, stale=6, wrappers=221, ratchet_wrappers=253/4710 (5.37%)                                  | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=15, max_nesting=4, noqa=22                                                                                                                        | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=100.0%, typecheckers=[mypy], env_reads=75, sys_exit=61                                                                                      | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=9, why=1018, other_prose=3                                                                                                                | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                                                         | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=587 (158470L, 7227 tests), unittest=0, >900L=0; flakiness=NOT_MEASURED                                                                        | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=144, silent_pass=0                                                                                                           | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=0, unpinned_docker=0, guardrail_commits=2, skip_review_mentions=0, touch_precision=0.951                                                | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | extra_stores=0, chrono_bad=0, pending=1197f/12633r, kb=617, wisdom=7                                                                                     | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/50 (0.0%), hot_files=0, cals=655, ev_err_med=11.51, bug_drag=23, pass@1=0.836735 (41/49)                                                       | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | dur_med=987.25s, tokens_med=245644.0 (125/655, 19.1%), diff_med=433.0; tool_fail_rate=0.0 (0/525 calls, 10/621 executions); compaction_loss=NOT_MEASURED | 9.5+ (advisory, not enforced) |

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

## 12-Aspect Signals: `local-llm-eval`

| Aspect                                                     | Measured Signals                                                                                                 | Target                        |
| ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1. Clean Architecture & Layer Boundaries                   | cycles=0, hubs=0, unimported=3                                                                                   | 9.5+ (advisory, not enforced) |
| 2. Modularity, Cohesion & File Sizing                      | src_files=3 (784L), >200=1, >350=1, budgets=NOT_MEASURED, wrappers=5, ratchet_wrappers=NOT_MEASURED              | 9.5+ (advisory, not enforced) |
| 3. Complexity & Control Flow                               | max_cc=16, max_nesting=4, noqa=0                                                                                 | 9.5+ (advisory, not enforced) |
| 4. Clean Code & Idiomatic Python                           | return_typed=0.0%, typecheckers=[none], env_reads=3, sys_exit=3                                                  | 9.5+ (advisory, not enforced) |
| 5. Intention-Revealing & Self-Doc Code                     | src_docstrings=0, why=0, other_prose=0                                                                           | 9.5+ (advisory, not enforced) |
| 6. Extensibility & Plug-in Seams                           | qualitative review required (Protocols/registries/unified seams)                                                 | 9.5+ (advisory, not enforced) |
| 7. Testability, Verification & Determinism                 | test_files=4 (891L, 76 tests), unittest=0, >900L=0; flakiness=NOT_MEASURED                                       | 9.5+ (advisory, not enforced) |
| 8. Error Handling, Resilience & Failure Modes              | bare_except=0, broad_except=0, silent_pass=0                                                                     | 9.5+ (advisory, not enforced) |
| 9. Security, Isolation, Blast Radius & Guardrail Integrity | unpinned_actions=8, unpinned_docker=0, guardrail_commits=5, skip_review_mentions=0, touch_precision=NOT_MEASURED | 9.5+ (advisory, not enforced) |
| 10. Observability, Provenance & Knowledge Retention        | knowledge=NOT_MEASURED                                                                                           | 9.5+ (advisory, not enforced) |
| 11. Self-Improvement Efficacy & Non-Regression             | reverts=0/13 (0.0%), hot_files=1, cals=NOT_MEASURED, pass@1=NOT_MEASURED                                         | 9.5+ (advisory, not enforced) |
| 12. Agent Loop Efficiency & Inference Economics            | tokens=NOT_MEASURED, dur=NOT_MEASURED; tool_fail_rate=NOT_MEASURED; compaction_loss=NOT_MEASURED                 | 9.5+ (advisory, not enforced) |

### Explicit `NOT_MEASURED` Gaps

- `context_compaction_loss`: NOT_MEASURED: session context compaction logs live outside target git history
- `held_out_pass_at_1`: NOT_MEASURED: no benchmark entrypoint (src/<pkg>/benchmark/**main**.py in a pyproject project)
- `patch_to_verdict_latency_seconds`: NOT_MEASURED: CI check timestamps require GitHub API logs outside local git
- `target_shallow_wrapper_ratchet`: NOT_MEASURED: scripts/check_shallow_wrappers.py not present in repository
- `test_flakiness_rate`: NOT_MEASURED: read-only audit does not execute multi-seed test suites
- `tokens_per_verified_merge`: NOT_MEASURED: calibration/execution rows contain tokens=null or no holon-knowledge
  ledgers
- `tool_call_failure_rate`: NOT_MEASURED: per-turn tool telemetry not present in checked-in repo ledgers (0/0 execution
  summary rows carry tool_call_count)

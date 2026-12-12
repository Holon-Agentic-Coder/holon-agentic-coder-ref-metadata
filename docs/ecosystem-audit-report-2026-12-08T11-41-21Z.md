# Holon Ecosystem Architecture & Source-Code Audit (2026-12-08T11-41-21Z)

**Trigger:** fifth-merge self-improvement audit. `6` merges since the `2026-12-08T10:16:16Z` entry
([ecosystem-audit-report-2026-12-08T10-08-58Z.md](ecosystem-audit-report-2026-12-08T10-08-58Z.md)): `HAC #682`
(`dc6692f90`, bean `0816` v2), `HAC #686` (`f9446c093`, bean `0424` slice), `HAC #687` (`438fa532e`, bean `0814` v2),
`COH #154` (`df6a9c7c9`, bean `0790`), `COH #155` (`0f9b3b332`, bean `0822`) and `COH #156` (`a105ef4f2`, bean `0823`),
merged `10:48:29Z-11:35:14Z`.\
**Method:** `ecosystem_audit.py --out-dir docs --history-dir docs --baseline todo/ecosystem-baseline-hac.json` in
script-managed throwaway detached worktrees at `origin/main` (never `apps/*/main`; no `uv --project` against a `main`
worktree, `CF-0153`), JSON snapshot at `todo/ecosystem-audit-report-2026-12-08T11-41-21Z.json` (a second run, see
`0830`), diffed against `todo/ecosystem-audit-report-2026-12-08T10-08-58Z.json`. Flow timing from the `12` window logs
in `todo/flow-*.log` (lines from `10:16:16Z`); GitHub workflow runs created since `10:16:16Z` (`HAC` `257`, `COH` `66`)
and the jobs of run `48043869920`; `.agents/ledger/batch-readiness.jsonl` (`37` rows) and `coordinator-failures.jsonl`
(`162` rows, `CF-0156`..`CF-0161` new). Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **Both `main` branches are green:** `HAC main@438fa532e` `7/7` workflows (also `7/7` on `dc6692f90` and `f9446c093`);
  `COH main@a105ef4f2` `6/6` (also `6/6` on `df6a9c7c9` and `0f9b3b332`). `0` failed, cancelled or `startup_failure`
  runs among `323` workflow runs.
- **Every flow that reached review was approved in one iteration:** `10` Stage 4 approvals (`7` HAC, `3` COH), each
  `3/3 APPROVED (0/0/0)` at iteration `1` with `1` pipeline run, `0` reruns, `0` target merges and `0` CI-noise events.
  Approval to merge fell from `228.7 min` median to `3.7 min` (longest `16.4 min`).
- **`110.0 min` of flow run time produced nothing, in three runs, none on a defect in the change itself:**
  1. **`0810` v2 (`CF-0161`): `73.9 min`.** Three green executions (`22.4`, `19.6`, `18.3 min`; `13,984`-`14,015` tests
     passed) and two re-plans (`257.8 s`, `297.7 s`) were discarded because the planner left one in-scope file
     (`flow/review/records.py`) out of the touch set three times, although the re-plan feedback named it (`0418`,
     extended by the coordinator).
  2. **`0814` resume on `#681` (`CF-0159`): `33.5 min`.** Three more `3/3 APPROVED` ensemble reviews with green CI ended
     in a no-convergence halt, because a hand-committed resolver fix can never get a recorded outcome (`0825`). `#681`
     was closed and the bean re-cut as `#687` (a further `38.8 min` flow).
  3. **`0823` (`CF-0160`): `2.7 min` run, then parked `23.5 min`.** Stage 3 admission refused the second concurrent
     coherence flow because coherence `whole_tree_ratchets.json` has `ratchet_files` where the engine reads
     `ratchet_paths` (`0826` open; `0827` fixed the readiness script).
- **Three more driver sessions were spent on picks that could not launch** (`CF-0157`: `0747` s5b on a whole-tree
  ratchet path; `CF-0158`: `0637`, a repeat of `CF-0137`; and the `0823` driver). `overlap-scheduling` is now `24` and
  `readiness-check` `16` of `162` ledger rows: a recorded rule broken again, so `0545` is ranked high.
- **CI queueing is now the largest wait inside a successful HAC flow (`0829`, new, high):** with `8` flows in flight a
  macOS unit shard queued `13.2 min`; the Stage 4 CI wait reached `814.6 s` and `4` of `6` finished HAC flows paid a
  second, merged-head wait of `687 s`-`838 s` in Stage 5 because `main` had moved (`0383`, extended).
- **Post-merge cleanup needs a hand workaround (`0828`, new, high):** all `3` post-merge runs narrowed
  `post_merge_prune.py` with a scratch `--harness-root` because it has no flag to limit its `todo/` and `.subagent/`
  sweep; the merged flows' own logs were left behind.
- **Coherence held-out pass@1 moved for the first time: `1.0 (35/35)` -> `0.97561 (40/41)`** (`0790` via `#154`), and is
  one fix from saturating again (`0831`, new).

---

## 1. Metrics (current vs `2026-12-08T10-08-58Z`)

| Metric                               | `holon-agentic-coder@438fa532e`                              | `holon-coherence@a105ef4f2`                          |
| ------------------------------------ | ------------------------------------------------------------ | ---------------------------------------------------- |
| Non-test files / LOC                 | 493 / 73,067 (+1 / +300)                                     | 116 / 14,282 (= / +73)                               |
| Test files / LOC / tests             | 543 / 147,219 / 6,734 (+2 / +867 / +28)                      | 108 / 28,366 / 1,462 (= / +142 / +8)                 |
| Return-typed / typechecker           | 100.0% / mypy (4,506/4,506, +17)                             | 100.0% / mypy (853/853, +6)                          |
| Files >200 / >350 / >400 / >900      | 119 / 17 / 15 / 0 (+1 / = / = / =)                           | 14 / 3 / 0 / 0 (=)                                   |
| Max CC / max nesting / noqa          | 15 / 5 / 22 (=)                                              | 14 / 4 / 5 (=)                                       |
| Shallow wrappers (audit)             | 217 (4.8%, =)                                                | 49 (5.7%, =)                                         |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (=)                                                | 0 / 0 / 5 (=)                                        |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                              | 0 / 5 / 0 (=)                                        |
| Docstrings / `# why:` / other prose  | 9 / 970 / 3 (= / +1 / =)                                     | 0 / 41 / 0 (= / +1 / =)                              |
| `sys.exit` / direct env reads        | 61 / 75 (=)                                                  | 11 / 5 (=)                                           |
| Import SCCs / unimported             | 1 / 0 (=)                                                    | 0 / 0 (=)                                            |
| Unpinned Actions / Docker FROM       | 0 / 0                                                        | 0 / 0                                                |
| Pending fragments files/rows; chrono | 1,029 / 11,427 (+9f / +45r); 0                               | 273 / 2,570 (+9f / +43r); 16                         |
| Reverts / guardrail touches (w=50)   | 0 / 0 (=)                                                    | 0 / 5 (=)                                            |
| Touch-set precision                  | 0.947 (=)                                                    | 0.990 (=)                                            |
| EV error median / bug drag           | **12.12** / 23 (`12.20 -> 12.12`)                            | 0.58 / 0 (`0.56 -> 0.58`)                            |
| Diff lines median                    | **479.0** (`481.0 -> 479.0`)                                 | **335.0** (`346.0 -> 335.0`)                         |
| Held-out pass@1                      | 0.836735 (41/49) (=)                                         | **0.97561 (40/41)** (`1.0 (35/35)` ->; **0831**)     |
| Duration median / tokens             | 960.8 s / 138,359.0 (`n=67/597` = `11.2%`, `3/3` new)        | 241.9 s / 72,944.5 (`n=14/114` = `12.3%`, `3/3` new) |
| Tool-call failure rate               | `NOT_MEASURED` by the script (-> **0821**; `0820` in `#683`) | `NOT_MEASURED`                                       |
| Coordinator failures / repeat rate   | 162 / 93.2% (`intent-scope` 59, `overlap-scheduling` 24)     | (shared harness ledger)                              |
| `main` CI                            | **green** (`438fa532e` 7/7)                                  | **green** (`a105ef4f2` 6/6)                          |

_(The script's auto-discovery also scanned `apps/local-llm-eval@11b72c782`: unchanged, out of scope for beans.)_

**Baseline latch (`todo/ecosystem-baseline-hac.json`):** 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files`
`423 -> 1,029`, `0636`), 1 skipped. Explicit `NOT_MEASURED`: `context_compaction_loss`, `test_flakiness_rate` (`0759`),
`patch_to_verdict_latency_seconds` (`0759`; the macOS queue share was read by hand, `0829`), `tool_call_failure_rate`
(`0821`).

**Done well vs could be better:**

- **Done well:** `10/10` reviews approved at iteration `1`; `0` CI failures in `323` runs; approval to merge `3.7 min`
  median; three resilience fixes merged (`#682` hold clear, `#686` push backoff, `#687` `startup_failure` detection);
  coherence fixed two real defects found by its own benchmark within `47 min` of adding the tasks; `100%` of new
  calibration rows carry tokens; `0` reverts, `0` guardrail touches, `0` `--skip-review`, `100.0%` return-typed.
- **Could be better:** a touch-set re-plan that ignores its own feedback (`0418`); a resume that cannot converge after a
  salvage commit (`0825`); a config key that blocks concurrent coherence flows (`0826`); picks that are checked only
  after a driver is spawned (`0545`); macOS queueing and the double CI wait (`0829`, `0383`); a prune script that needs
  a scratch root (`0828`); an audit run that needs two passes and plots one history row (`0830`); no batch-readiness row
  for any of the `6` merges (`0791`).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)      | gap | Bean that closes the gap                                                                                     |
| --- | ----------------------------- | ---------------- | --- | ---------------- | --- | ------------------------------------------------------------------------------------------------------------ |
| 1   | Architecture & boundaries     | 9.0 (=)          | 0.5 | **9.6** (=)      | —   | HAC: **0531** (1 SCC), **0685**. COH at bar.                                                                 |
| 2   | Modularity & sizing           | 8.7 (=)          | 0.8 | 9.3 (=)          | 0.2 | HAC: **0713** (s14 in `#688`), **0812**, **0746**, **0537**. COH: **0637** (waits on the maintainer).        |
| 3   | Complexity & control flow     | 9.4 (=)          | 0.1 | **9.5** (=)      | —   | HAC: **0747** (s5b is a solo sweep, `CF-0157`). COH at bar.                                                  |
| 4   | Clean code & idiomatic Python | 8.9 (=)          | 0.6 | 9.4 (=)          | 0.1 | HAC: **0533**, **0223** (`61` `sys.exit`, `75` env reads). COH: `11` `sys.exit`.                             |
| 5   | Self-documenting code         | **9.8** (=)      | —   | **9.6** (=)      | —   | Both at bar (`970` / `41` `# why:`).                                                                         |
| 6   | Extensibility & seams         | 9.0 (=)          | 0.5 | 9.4 (=)          | 0.1 | HAC: **0270**, **0794**.                                                                                     |
| 7   | Verification & determinism    | 9.4 (=)          | 0.1 | **9.5** (=)      | —   | HAC: **0759**, **0817** (`#685` approved, open), **0819** (`#684` approved, open).                           |
| 8   | Resilience & failure modes    | **9.7** (+0.1)   | —   | **9.5** (=)      | —   | HAC: `#682`, `#686`, `#687` merged; open: **0825**, **0418**. COH: **0826** (ratchets config key).           |
| 9   | Security & guardrails         | **9.5** (=)      | —   | **9.7** (+0.1)   | —   | COH: four more secret shapes scrubbed (`#155`). Both at bar.                                                 |
| 10  | Observability & knowledge     | 8.4 (=)          | 1.1 | 7.8 (=)          | 1.7 | **0821**, **0820** (`#683` open), **0636** (`1,029` / `273` pending), **0412**, **0829**, **0830**.          |
| 11  | Self-improvement efficacy     | 9.4 (=)          | 0.1 | 9.3 (+0.2)       | 0.2 | HAC: **0791**, **0545**. COH: pass@1 `40/41` now measures; **0831** keeps it measuring.                      |
| 12  | Loop efficiency & economics   | 8.2 (+0.1)       | 1.3 | 8.8 (+0.1)       | 0.7 | HAC: **0418** (`73.9 min`), **0825** (`33.5 min`), **0829**, **0383**, **0403**, **0545**. COH: **0826**.    |
|     | **Mean (12 aspects)**         | **9.12** (+0.02) |     | **9.28** (+0.03) |     | At or above 9.5: HAC Self-doc, Resilience, Security; COH Arch, Complexity, Self-doc, Verif, Resil, Security. |

Scores for aspects 6, 8, 9, 10, 11 and 12 are the auditor's qualitative reading of the measured signals; the script
emits signals only. Reasons for the deltas: HAC 8 (+0.1) three failure-mode fixes merged and no flow parked on the
environment; HAC 12 (+0.1) `10/10` one-iteration approvals, `0` CI failures and approval-to-merge in minutes, held back
by `110 min` of discarded runs; COH 9 (+0.1) `#155`; COH 11 (+0.2) the benchmark is no longer saturated and two defects
it exposed are fixed; COH 12 (+0.1) three flows of `13.6`-`18.6 min` each, tokens median `84,217 -> 72,944.5`.

---

## 3. Per-step timing (`12` window flow logs)

Format: `count / median / longest`. Launched in the window: HAC `0820` (`#683`), `0424` slice (`#686`), `0810` v2 (no
PR), `0817` (`#685`), `0819` (`#684`), `0814` v2 (`#687`), `0713` s14 (`#688`, in Stage 5 at the time of writing); COH
`0790` (`#154`), `0822` (`#155`), `0823` (`#156`, one refusal and one resume). Running across the window start: `0816`
v2 (`#682`) and the `0814` resume on `#681`. Durations are the wrapper's `step end` values.

| Step                                   | Window flows                                                                                                        | Class                   |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------- | ----------------------- |
| Pre-flight (ok; 10 launches, 1 resume) | 11 / 8.9 s / 176.7 s (`0822`: `base-ci` waited `172.5 s` for coherence `main` CI after `#154`; others `4.1-15.2 s`) | working / wait on CI    |
| Pre-flight (stopped)                   | 0                                                                                                                   | —                       |
| Stage 1 intent                         | 10 / 16.8 s / 18.9 s (min `15.4 s`)                                                                                 | working                 |
| Stage 2 plan (first)                   | 10 / 192.3 s (3.2 m) / 277.1 s (4.6 m); HAC `167.2-277.1 s`, COH `117.7-139.7 s`; `0` stall kills                   | working                 |
| Stage 2 re-plan (touch set)            | 2 / 277.8 s / 297.7 s (`0810` v2; neither added the named file)                                                     | churn (`0418`)          |
| Stage 3 admission                      | 13 passed / 0 s wait; 1 refusal after `12.8 s` (`0823`, config key)                                                 | churn (`0826`)          |
| Stage 3 execute (success)              | 10 / 821.6 s (13.7 m) / 1266.2 s (21.1 m); HAC `7 / 1006.2 s`, COH `3 / 269.6 s`                                    | working                 |
| Stage 3 execute (failed, touch set)    | 3 / 1173.0 s / 1344.1 s (`0810` v2: `3,614.7 s` together, all tests green)                                          | churn (`0418`)          |
| Stage 4 review (approved)              | 10 / 668.6 s (11.1 m) / 1325.1 s (22.1 m); `1` iteration each; COH `256.3-324.7 s`                                  | working + CI            |
| Stage 4 review (failed)                | 1 / 1991.3 s (33.2 m) (`0814` resume: iterations `2-4`, `4.5-4.8 min` each, all `3/3 APPROVED`)                     | churn (`0825`)          |
| Reviewer ensemble turn                 | 13 / 7.8-10.0 min on HAC, 3.8-4.7 min on COH (per-reviewer times not logged)                                        | working                 |
| Stage 4 CI wait after reviewers        | 7 / 294.3 s / 814.6 s (`#686`; then `571.1 s` `#682`, `392.7 s` `#685`); `3` approvals had no settle line           | waiting on CI (`0829`)  |
| macOS unit shard queue                 | 1 run read by hand: `3.9 min` and `13.2 min` queued for `8.4 min` of running; otherwise **not measured**            | waiting on CI (`0829`)  |
| Stage 5 calibrate (no `main` merge)    | 5 / 135.3 s / 250.4 s (COH `101.5-135.3 s`; HAC `146.5 s`, `250.4 s`)                                               | working + CI            |
| Stage 5 calibrate (`main` moved)       | 4 / 946.1 s (15.8 m) / 1026.8 s (17.1 m) (`#683`, `#684`, `#685`, `#686`)                                           | waiting on CI (`0383`)  |
| Stage 5 merged-head CI wait            | 4 / 762.5 s / 838 s (`687`, `689`, `836`, `838 s`; `3,050 s` together); a fifth (`#688`) in progress                | waiting on CI (`0383`)  |
| Stage 5 final-head CI settle           | 9 / 82.2 s / 180.8 s                                                                                                | waiting on CI           |
| Wrapper `verify`                       | 9 / 3.8 s / 4.2 s                                                                                                   | working                 |
| `holon-run` total (success)            | HAC 6 / 2840.6 s (47.3 m) / 3729.4 s (62.2 m); COH 2 full / 863.9 s, 1116.1 s; 1 resume 654.9 s                     | working + CI            |
| `holon-run` total (failed)             | 3: `159.3 s` (`0823`), `2011.5 s` (`0814` resume), `4431.8 s` (`0810` v2) = `6,602.6 s` (`110.0 min`)               | churn                   |
| Idle between stop and resume           | 1 / 23.5 m (`0823`: `10:59:56Z -> 11:23:26Z`, waiting for `#155` to merge)                                          | waiting on another flow |
| Approval -> merge                      | 6 / 3.7 m / 16.4 m (`#156` `2.8`, `#154` `3.2`, `#687` `3.6`, `#155` `3.7`, `#682` `5.1`, `#686` `16.4`)            | waiting on a human      |
| PR open -> merge                       | 6 / 13.3 m / 38.3 m (COH `6.8-8.9 m`; HAC `17.7 m`, `24.8 m`, `38.3 m`)                                             | mixed                   |

**Not measured in these logs (`0412`, `0829`):** individual reviewer turn times, the Stage 3 split between the agent and
`pytest`, individual push durations, Stage 1 pre-dispatch, CI queue time per check, and the time a post-merge run spends
(the three runs left no log).

---

## 4. Churn against the two gates (pipeline passes, consensus passes)

| Flow                   | Pipeline heads | Review iterations | Made necessary by churn                                                           |
| ---------------------- | -------------- | ----------------- | --------------------------------------------------------------------------------- |
| `0816` v2 `#682`       | 2              | 1                 | 1 Stage 5 head; `571.1 s` CI wait                                                 |
| `0424` `#686`          | 3              | 1                 | 2 Stage 5 heads (merge of `main`, calibration); `814.6 s` + `687 s` CI waits      |
| `0814` v2 `#687`       | 2              | 1                 | 1 Stage 5 head; the whole flow is a re-cut of `#681`                              |
| `0820` `#683` (open)   | 3              | 1                 | 2 Stage 5 heads; `838 s` merged-head wait                                         |
| `0819` `#684` (open)   | 3              | 1                 | 2 Stage 5 heads; `836 s` merged-head wait                                         |
| `0817` `#685` (open)   | 3              | 1                 | 2 Stage 5 heads; `689 s` merged-head wait                                         |
| `0713` s14 `#688`      | 2 so far       | 1                 | merged-head wait in progress                                                      |
| `0814` `#681` (closed) | 3 in window    | 3 (halted)        | all `3` iterations and `3` resolver passes (`33.2 min`): nothing to push (`0825`) |
| `0810` v2              | 0              | 0                 | `3` executions and `2` re-plans (`73.9 min`) discarded on one in-scope file       |
| `0790` `#154`          | 2              | 1                 | 1 Stage 5 head                                                                    |
| `0822` `#155`          | 2              | 1                 | 1 Stage 5 head; `172.5 s` pre-flight wait on `main` CI                            |
| `0823` `#156`          | 2              | 1                 | Stages 1-2 run `159.3 s` then refused; parked `23.5 min` (`0826`)                 |

`HAC`: `257` workflow runs (`209` pull-request, `18` push, `29` CodeQL, `1` in progress), `0` failures, `21` PR heads
across `8` PRs. `COH`: `66` runs, `0` failures, `6` heads across `3` PRs. The `6` merged PRs ran CI on `13` heads for
`6` code changes (`0403`). No readiness row was written for any of the `6` merges (`0791`).

**Coordinator failures in the window and what they cost:**

| Row       | Category           | Cost                                                                                                                | Bean           |
| --------- | ------------------ | ------------------------------------------------------------------------------------------------------------------- | -------------- |
| `CF-0156` | resume-checkpoint  | `~2 min` delay; the maintainer had to ask for the `0814` resume                                                     | **0523**       |
| `CF-0157` | overlap-scheduling | one driver session (measurement and intent drafting), no flow launched, slot unused                                 | **0545**       |
| `CF-0158` | readiness-check    | one driver run (`~3 min`), slot unused; repeats `CF-0137`                                                           | **0545**       |
| `CF-0159` | conflict-handling  | `27 s` refused resume + `33.5 min` resume (3 ensemble reviews, 3 resolver passes); `#681` closed, re-cut `38.8 min` | **0825**       |
| `CF-0160` | overlap-scheduling | Stages 1-2 `159.3 s`, parked `23.5 min`, slot unused                                                                | **0826**, 0827 |
| `CF-0161` | intent-scope       | `73.9 min`: 3 green executions and 2 re-plans discarded                                                             | **0418**       |

Together: `110.0 min` of failed `holon-run` time, `3` driver sessions with no flow, and one PR closed and re-cut.

---

## 5. Remediation matrix

| Bean     | Status   | Aspect / area        | Evidence in this window                                                                                    |
| -------- | -------- | -------------------- | ---------------------------------------------------------------------------------------------------------- |
| **0828** | new      | harness / post-merge | `3/3` post-merge runs used a scratch `--harness-root`; no flag limits the sweep; `6` merged flow logs left |
| **0829** | new      | 12, 10 / pipeline    | macOS shard queued `13.2 min`; Stage 4 CI wait `294.3 s` median, `814.6 s` longest; queue not recorded     |
| **0830** | new      | 10 / audit script    | `--out-dir` wrote only `.md`; second run for the JSON; pass@1 history table had only the current rows      |
| **0831** | new      | 11 / COH benchmark   | `35/35 -> 35/41 -> 40/41` in `47 min`; one fix from `41/41`                                                |
| **0545** | extended | 11, 12 / backfill    | `CF-0157`, `CF-0158`, `CF-0160`: `3` picks checked only after a driver was spawned; ranked high            |
| **0383** | extended | 12 / Stage 5         | `4` flows waited `687-838 s` (`3,050 s`) for merged-head CI on a head that is stale again at merge         |
| **0523** | extended | harness / parked     | `CF-0156`: one of three flows parked on the same cleared blocker was not resumed                           |
| **0791** | extended | 11 / readiness       | `6` merges, `0` new `batch-readiness.jsonl` rows (still `37`)                                              |
| **0403** | extended | 12 / pipeline        | `13` CI heads for `6` merged code changes                                                                  |
| **0418** | extended | 12 / Stage 2-3       | by the coordinator (`CF-0161`): `73.9 min`, the re-plan ignores the file its feedback names                |
| **0825** | open     | 8 / Stage 4          | `CF-0159`: `33.5 min` resume halted; `#681` closed                                                         |
| **0826** | open     | 8 / COH config       | `CF-0160`: coherence flows run one at a time until the key is renamed                                      |
| **0821** | open     | 10 / audit script    | `tool_call_failure_rate` still `NOT_MEASURED` in this run                                                  |

_(Approved, calibrated and waiting for the maintainer: `#683` (`0820`), `#684` (`0819` slice 1), `#685` (`0817`); in
Stage 5: `#688` (`0713` s14). Halted with no PR: `0810` v2. Completed in window: `0816` via `#682`, `0814` via `#687`,
`0790` via `#154`, `0822` via `#155`, `0823` via `#156`; `0424` slice via `#686`.)_

---

## 6. Examined and Found in Order

- Both target `main` branches green at every merge commit; `0` failed, cancelled or `startup_failure` runs in `323`
  workflow runs; `0` macOS capacity cancels.
- `10/10` Stage 4 approvals at iteration `1` with `0` reruns and `0` non-defect churn inside the review loop.
- Pre-flight `4.1 s`-`15.2 s` on `10` of `11` launches, `0` stops; `0` Stage 2 stall kills; Stage 1 `15.4 s`-`18.9 s`.
- No flow stopped on the environment: no stage failed on Prettier TLS, a host sleep gap or a DNS push loss.
- Tokens recorded on all `6` new calibration rows (`HAC` `67/597`, `COH` `14/114`).
- `0` reverts, `0` HAC guardrail touches, `0` `--skip-review` mentions, `0` bare `except`, `0` unpinned Actions or
  Docker `FROM`, `100.0%` return-typed, `0` test files over 900 lines, `0` docstring growth, `0` new shallow wrappers.
- `0827` (readiness script fails closed on an unparsable ratchets config) landed in the harness `4 min` after `CF-0160`.

---

## 7. Held-Out pass@1 History (Latest Snapshots)

| Generated at           | Repo                  | Commit      | Pass@1      | Passed / Total |
| ---------------------- | --------------------- | ----------- | ----------- | -------------- |
| `2026-12-07T20:51:56Z` | `holon-agentic-coder` | `38b54c436` | 0.836735    | 41 / 49        |
| `2026-12-07T20:51:56Z` | `holon-coherence`     | `d64ba5740` | 1.0         | 35 / 35        |
| `2026-12-08T10:08:58Z` | `holon-agentic-coder` | `f238db021` | 0.836735    | 41 / 49        |
| `2026-12-08T10:08:58Z` | `holon-coherence`     | `d64ba5740` | 1.0         | 35 / 35        |
| `2026-12-08T11:41:21Z` | `holon-agentic-coder` | `438fa532e` | 0.836735    | 41 / 49        |
| `2026-12-08T11:41:21Z` | `holon-coherence`     | `a105ef4f2` | **0.97561** | **40 / 41**    |

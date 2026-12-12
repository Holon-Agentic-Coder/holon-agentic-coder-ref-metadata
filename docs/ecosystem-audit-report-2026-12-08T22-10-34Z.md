# Holon Ecosystem Architecture & Source-Code Audit (2026-12-08T22-10-34Z)

**Trigger:** fifth-merge self-improvement audit. `6` merges since the `2026-12-08T12:47:30Z` entry
([ecosystem-audit-report-2026-12-08T12-40-36Z.md](ecosystem-audit-report-2026-12-08T12-40-36Z.md)): `HAC #689`
(`e400dc519`, bean `0810` v3), `HAC #690` (`0f83e58a1`, bean `0832`), `HAC #691` (`4fc6925aa`, bean `0819` slice 2),
`HAC #692` (`b9650fe81`, bean `0825`), `HAC #693` (`bc9eec7d9`, bean `0383` slice 1) and `COH #159` (`c58132cf8`, bean
`0831`), merged `12:53:12Z-22:08:57Z`.\
**Method:** one run of
`ecosystem_audit.py --json --out-dir todo --history-dir docs --baseline todo/ecosystem-baseline-hac.json` in
script-managed throwaway detached worktrees at `origin/main` (never `apps/*/main`, `CF-0153`, `CF-0163`), JSON snapshot
at `todo/ecosystem-audit-report-2026-12-08T22-10-34Z.json`, diffed against
`todo/ecosystem-audit-report-2026-12-08T12-40-36Z.json`; this report is written by hand at the same timestamp, so no
second run was needed (`0830`). Target code was read only with `git show` and `git grep` on `origin/main`. Flow timing
from the `7` window logs in `todo/flow-*.log` (`coh-heldout-open-task-floor`, `hac-testing-preexisting-mark`,
`hac-devhost-prettier-pin`, `hac-s4-settle-applied-green-ci`, `hac-s5-sync-defers-ci-wait`,
`coh-host-addr-mapped-v4-reject`, `coh-scrub-secret-camel-keys`); GitHub pull requests `#689-#693`, `COH #159-#161` and
the workflow runs created since `12:47:30Z` (`HAC` `190`, `COH` `63`); `.agents/ledger/batch-readiness.jsonl` (`40`
rows) and `coordinator-failures.jsonl` (`167` rows; `CF-0164`, `CF-0165`, `CF-0166` new, `CF-0156`-`CF-0166` reviewed).
Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **`COH main@c58132cf8` is green (`7/7` runs). `HAC main@bc9eec7d9` was not settled when this was written:** read at
  `2026-12-08T22:17:38Z`, `5/7` workflows were green, `Test - Stress` was running and `Test - Unit` was still queued for
  a macOS runner, nine minutes after the merge. The previous HAC head `e400dc519` is green after a hand rerun of its
  capacity-cancelled `build (macos-latest)` job.
- **All `7` flows of the window finished their five stages, but `3` of them needed a second wrapper run.** Two parked on
  an account-wide `antigravity-agent` quota error (`CF-0164`, `CF-0165`; reset `2026-12-13T10:28Z`) and one was refused
  at Stage 3 on a base job that GitHub had cancelled for runner capacity (`CF-0166`). All three resumed from their
  checkpoint on `claude-agent / claude-fable-5-2` with no rework.
- **macOS runner capacity is the main source of churn in this window.** All `4` failed HAC workflow runs (of `190`) are
  `Test - Unit` runs with cancelled macOS shards; none is a code failure on an approved head. It cost `#693` `41.5 min`
  after its reviewers had approved (new bean **0843**), `#690` one wrapper run and `13.4 min` in the Stage 3 base gate,
  and `#691` a `964.3 s` pre-flight wait (new bean **0842**, high).
- **Three more `readiness-check` rows (`17 -> 20`), two for the same missing quota check.** New bean **0844** (high)
  puts the probe and an account-wide quota marker into the wrapper's pre-flight, so the rule no longer depends on the
  coordinator remembering it.
- **The `CF-0162` rule held.** Batch readiness rows were written before both sweeps were reported (`COH #160 #161` at
  `14:24:48Z`; `HAC #690 #691 #692` at `14:52:07Z`, then with `#693` at `16:37:30Z`), and the four HAC PRs merged on the
  base those rows name (`e400dc51`).
- **Stage 4 on HAC took `2-4` iterations per flow (median `59.9 min`) against `1` iteration in the previous window.**
  The window ran on `claude-fable-5-2` reviewers; iteration `1` returned `CHANGES_REQUESTED` on `4/4` HAC flows, with
  real findings (a deferred record left in the checkpoint on `#693`, an id-only match that approved an unanswered
  finding on `#692`, a git timeout that escaped a guard on `#691`). This is review depth, not churn; the cost is that a
  resolver pass takes `9.9-24.5 min` (median `14.6 min`) and its parts are not timed (`0412`, extended).
- **Approval to merge on HAC was `5.6-7.6 h` (waiting on a human)**; `COH #160` and `#161` have been approved,
  calibrated and batch-ready since `14:24:48Z` and were still open `7.9 h` later.
- **No Stage 5 merged-head wait in this window** (`main` did not move under any flow): HAC Stage 5 took `163.2-208.8 s`
  against `909.8 s` median in the previous window. `#693` (the fix for the double wait, `0383` slice 1) merged at
  `22:08:57Z`; its effect can first be measured in the next window.
- **Coherence held-out pass@1 is no longer saturated: `1.0 (41/41)` -> `0.836735 (41/49)`, `open_tasks 8`** (`#159`,
  floor `5`). The floor file still cites the closed bean `0831` and the floor is unconfirmed (new bean **0847**).
- **Three documented drifts confirmed and logged:** the skill's `600 s` base-CI wait against `1200 s` in the code
  (**0845**), a bare `npx prettier` fallback with a stale `# why:` comment in `review_markdown_gate.py` (**0846**), and
  the floor file (**0847**).

---

## 1. Metrics (current vs `2026-12-08T12-40-36Z`)

| Metric                               | `holon-agentic-coder@bc9eec7d9`                                    | `holon-coherence@c58132cf8`                            |
| ------------------------------------ | ------------------------------------------------------------------ | ------------------------------------------------------ |
| Non-test files / LOC                 | 495 / 73,513 (+2 / +366)                                           | 116 / 14,373 (= / +91)                                 |
| Test files / LOC / tests             | 551 / 151,096 / 6,876 (+6 / +3,187 / +119)                         | 108 / 28,474 / 1,466 (= / +25 / +1)                    |
| Return-typed / typechecker           | 100.0% / mypy (4,535/4,535, +27)                                   | 100.0% / mypy (861/861, +8)                            |
| Files >200 / >350 / >400 / >900      | **122** / 17 / 15 / 0 (`119 -> 122`)                               | 14 / 3 / 0 / 0 (=)                                     |
| Max CC / max nesting / noqa          | 15 / 5 / 22 (=)                                                    | 14 / 4 / 5 (=)                                         |
| Shallow wrappers (audit AST metric)  | **217** (4.8%, `215 -> 217`); target's own script: not re-measured | 49 (5.7%, =)                                           |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (=)                                                      | 0 / 0 / 5 (=)                                          |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                                    | 0 / 5 / 0 (=)                                          |
| Docstrings / `# why:` / other prose  | 9 / 978 / 3 (= / +6 / =)                                           | 0 / 41 / 0 (=)                                         |
| `sys.exit` / direct env reads        | 61 / 75 (=)                                                        | 11 / 5 (=)                                             |
| Import SCCs / unimported             | 1 / 0 (=)                                                          | 0 / 0 (=)                                              |
| Unpinned Actions / Docker FROM       | 0 / 0                                                              | 0 / 0                                                  |
| Pending fragments files/rows; chrono | 1,056 / 11,643 (+15f / +151r); 0                                   | 282 / 2,618 (+3f / +20r); 16                           |
| Reverts / guardrail touches (w=50)   | 0 / 2 (`#685`, `#690`: both pin Prettier in the hygiene workflow)  | 0 / 3 (`4 -> 3`)                                       |
| Hot files (w=50)                     | `flow/lazy_exports.json` (5 touches; generated)                    | `providers/_common.py` and six test files (5 each)     |
| Touch-set precision / recall         | 0.946 / 0.911 (-0.001 / +0.001)                                    | 0.990 / 0.992 (=)                                      |
| EV error median / bug drag           | **12.07** / 23 (`12.095 -> 12.07`)                                 | 0.59 / 0 (`0.58 -> 0.59`)                              |
| Diff lines median                    | 482.0 (`474.5 -> 482.0`)                                           | 324.0 (`326.0 -> 324.0`)                               |
| Held-out pass@1 / open tasks         | 0.836735 (41/49) / 8 (=)                                           | **0.836735 (41/49) / 8** (`1.0 (41/41)` ->; floor `5`) |
| Duration median / tokens             | 959.7 s / 147,191.5 (`n=76/606` = `12.5%`, `5/5` new)              | 241.3 s / 66,009.0 (`n=17/117` = `14.5%`, `1/1` new)   |
| Tool-call failure rate               | `NOT_MEASURED` (-> **0821**)                                       | `NOT_MEASURED`                                         |
| Coordinator failures / repeat rate   | 167 / 93.4% (`intent-scope` 59, `brief` 34, `readiness-check` 20)  | (shared harness ledger)                                |
| `main` CI                            | **pending** (`bc9eec7d9` 5/7 green, 2 not finished)                | **green** (`c58132cf8` 7/7)                            |

_(The script's auto-discovery also scanned `apps/local-llm-eval@11b72c782`: unchanged, out of scope for beans.)_

**Baseline latch (`todo/ecosystem-baseline-hac.json`):** 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files`
`423 -> 1,056`, `0636`), 1 skipped. Explicit `NOT_MEASURED`: `context_compaction_loss`, `test_flakiness_rate` (`0759`),
`patch_to_verdict_latency_seconds` (`0759`, `0829`), `tool_call_failure_rate` (`0821`).

**Done well vs could be better:**

- **Done well:** `7/7` flows finished all five stages; every park or halt resumed from its checkpoint with no rework;
  batch readiness rows exist for both sweeps; `0` CI failures on coherence in `63` runs; tokens on all `6` new
  calibration rows; `0` reverts, `0` `--skip-review`, `100.0%` return-typed; the coherence benchmark has open tasks
  again; Prettier is pinned in the role images and on the developer host (`#690`).
- **Could be better:** capacity cancels are still treated as red by the base gate and reach the resolver in Stage 4
  (`0842`, `0843`); two launches on a runner with no quota left (`0844`); a planner turn of `14.8 min` and resolver
  passes of `10-25 min` with no internal timing (`0412`); HAC pull requests waiting `5.6-7.6 h` for the merge; two more
  shallow wrappers and three more files over `200` lines (`0713`, `0812`); pre-flight waits of `3.4-4.5 min` ahead of
  stages that do not need a green base (`0394`).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)      | gap | Bean that closes the gap                                                                                                        |
| --- | ----------------------------- | ---------------- | --- | ---------------- | --- | ------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 9.0 (=)          | 0.5 | **9.6** (=)      | —   | HAC: **0531** (1 SCC), **0685**. COH at bar.                                                                                    |
| 2   | Modularity & sizing           | 8.6 (-0.1)       | 0.9 | 9.3 (=)          | 0.2 | HAC: **0713** (`215 -> 217`), **0812**, **0746**, **0537**. COH: **0637** (waits on the maintainer).                            |
| 3   | Complexity & control flow     | 9.4 (=)          | 0.1 | **9.5** (=)      | —   | HAC: **0747** (s5b is a solo sweep). COH at bar.                                                                                |
| 4   | Clean code & idiomatic Python | 8.9 (=)          | 0.6 | 9.4 (=)          | 0.1 | HAC: **0533**, **0223** (`61` `sys.exit`, `75` env reads), **0846**. COH: `11` `sys.exit`.                                      |
| 5   | Self-documenting code         | **9.8** (=)      | —   | **9.6** (=)      | —   | Both at bar (`978` / `41` `# why:`); one stale `# why:` in HAC (**0846**).                                                      |
| 6   | Extensibility & seams         | 9.0 (=)          | 0.5 | 9.4 (=)          | 0.1 | HAC: **0270**, **0794**.                                                                                                        |
| 7   | Verification & determinism    | **9.5** (=)      | —   | **9.5** (=)      | —   | HAC: `#691` merged; flakiness still `NOT_MEASURED` (**0759**).                                                                  |
| 8   | Resilience & failure modes    | **9.7** (=)      | —   | **9.6** (=)      | —   | HAC: `#691`, `#692` merged; open: **0842**, **0843**, **0813**, **0418**. COH open defects: **0833**-**0837**.                  |
| 9   | Security & guardrails         | **9.6** (+0.1)   | —   | **9.7** (=)      | —   | Both at bar. Process guard gap: **0839**.                                                                                       |
| 10  | Observability & knowledge     | 8.5 (=)          | 1.0 | 7.8 (=)          | 1.7 | **0821**, **0636** (`1,056` / `282` pending), **0412**, **0829**, **0830**, **0840**, **0845**.                                 |
| 11  | Self-improvement efficacy     | 9.4 (=)          | 0.1 | **9.5** (+0.2)   | —   | HAC: **0844**, **0838**, **0791**, **0545**. COH at bar while the benchmark keeps open tasks (**0847**).                        |
| 12  | Loop efficiency & economics   | 8.1 (-0.2)       | 1.4 | 8.8 (-0.1)       | 0.7 | HAC: **0842**, **0843**, **0844**, **0383**, **0829**, **0403**, **0412**. COH: **0844**, **0394**.                             |
|     | **Mean (12 aspects)**         | **9.13** (-0.01) |     | **9.31** (+0.01) |     | At or above 9.5: HAC Self-doc, Verification, Resilience, Security; COH Arch, Complexity, Self-doc, Verif, Resil, Security, S-I. |

Scores for aspects 6, 8, 9, 10, 11 and 12 are the auditor's qualitative reading of the measured signals; the script
emits signals only. Reasons for the deltas: HAC 2 (-0.1) two more shallow wrappers and three more files over `200` lines
from `+27` functions, with no inlining slice in the window; HAC 9 (+0.1) Prettier is pinned in the role images, the
hygiene workflow and the developer-host tasks (`#690`), leaving one unpinned fallback (`0846`); HAC 12 (-0.2) two of
four launches needed a second wrapper run, Stage 4 median rose from `19.1 min` (one flow) to `59.9 min`, and `41.5 min`
of `#693` went to runner capacity; COH 11 (+0.2) the benchmark has `8` open tasks and the audit can now say when it
saturates (`#159`); COH 12 (-0.1) one quota park and pre-flight waits of `3.4-4.5 min`. HAC 8 is held at `9.7`: `#691`
and `#692` close two failure modes and the window exposed two new ones (`0842`, `0843`). The HAC mean is
`109.5 / 12 = 9.125` against `109.7 / 12 = 9.142`.

---

## 3. Per-step timing (`7` window flow logs)

Format: `count / median / longest`. Flows: COH `0831` (`#159`), `0837` (`#160`), `0833` (`#161`); HAC `0819` slice 2
(`#691`), `0832` (`#690`), `0825` (`#692`), `0383` slice 1 (`#693`). Durations are the wrapper's `step end` values; gaps
are read from log timestamps. Runner: the first three launches started on `antigravity-agent / gemini-4-neon`;
everything after `12:59Z` ran on `claude-agent / claude-fable-5-2`.

| Step                                | Window flows                                                                                         | Class                  |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------- | ---------------------- |
| Pre-flight (launch, base green)     | 5 / 10.2 s / 11.9 s (`4.6-11.9 s`)                                                                   | working                |
| Pre-flight (launch, base pending)   | 2 / 242.5 s / 277.3 s (`COH` at `13:52Z`: `preflight:base-ci` `272.9 s`, about `203 s`)              | waiting on CI (`0394`) |
| Pre-flight (resume)                 | 3 / 6.0 s / 964.5 s (`4.1`, `6.0`; `#691` `964.3 s` on the cancelled base job)                       | waiting on CI (`0842`) |
| Stage 1 intent                      | 7 / 16.3 s / 17.9 s                                                                                  | working                |
| Stage 2 plan (`gemini-4-neon`)      | 3 / 226.9 s / 236.8 s (`157.3`, `226.9`, `236.8`)                                                    | working                |
| Stage 2 plan (`claude-fable-5-2`)   | 4 / 586.6 s / 910.2 s (COH `281.5`, `282.3`; HAC `890.8`, `910.2`; planner turn `14.8 min`)          | working                |
| Stage 3 admission                   | 7 passed / 0 s wait; `0` overlap refusals                                                            | —                      |
| Stage 3 execute (success)           | 7 / 1161.7 s / 1471.8 s (COH `348.7`, `383.3`, `390.0`; HAC `1161.7`, `1256.6`, `1280.5`, `1471.8`)  | working                |
| Stage 3 execute (failed)            | 2: `145.8 s` (quota park, `CF-0164`); `803.9 s` (base gate on a cancelled job, `CF-0166`)            | idle / waiting on CI   |
| Stage 4 review (failed)             | 1 / 160.3 s (all three reviewers `429`, `CF-0165`)                                                   | idle (`0844`)          |
| Stage 4 review (approved)           | 7 / 2634.1 s / 8214.2 s (COH `247.3`, `311.1`, `636.4`; HAC `2634.1`, `3157.3`, `4038.3`, `8214.2`)  | working + CI           |
| Review iterations to approval       | COH `1`, `1`, `2` (one lost to quota); HAC `2`, `2`, `3`, `4` (one CI-only)                          | —                      |
| Full review (iteration 1) turn      | COH 3 / 4.9 min / 5.7 min; HAC 4 / 17.9 min / 25.3 min (`12.4`, `17.4`, `18.3`, `25.3`)              | working                |
| Scoped re-review turn               | 6 / 12.7 min / 20.4 min (`8.3`, `9.6`, `11.2`, `14.2`, `14.5`, `20.4`)                               | working + CI           |
| Resolver pass (real findings)       | 6 / 14.6 min / 24.5 min (`9.9`, `11.6`, `13.4`, `15.7`, `21.4`, `24.5`)                              | working (`0412`)       |
| Resolver pass (capacity cancel)     | 1 / 5.4 min (`#693` iteration `3`), then a `12.4 min` CI wait on the ledger-only head                | churn (`0843`)         |
| Stage 4 CI wait after approval      | `#693`: `263.6 s`, then `906.0 s` on the rerun (both ended in a cancel); `#161` about `264 s`        | waiting on CI (`0843`) |
| Stage 5 calibrate (no `main` merge) | 7 / 171.8 s / 561.0 s (COH `119.0`, `124.0`, `561.0`; HAC `163.2`, `171.8`, `187.6`, `208.8`)        | working + CI           |
| Stage 5 calibrate (`main` moved)    | 0                                                                                                    | —                      |
| Stage 5 final-head CI settle        | 7 / 100 s / 505 s (`65`, `65`, `82`, `100`, `115`, `131`, `505 s`; `#159` waited `505 s`)            | waiting on CI          |
| Wrapper `verify`                    | 7 / 4.3 s / 5.1 s                                                                                    | working                |
| `holon-run` total (success)         | COH `885.6`, `1055.9`, `1454.8 s`; HAC `4656.8`, `4898.4`, `5470.4`, `10795.0 s` (`77.6-179.9 min`)  | working + CI           |
| `holon-run` total (failed)          | 3: `399.0 s` (`#691`), `698.0 s` (`#159`), `1067.2 s` (`#690`)                                       | idle                   |
| `limit-wait`                        | 1 / 183 s (stopped by hand; the wrapper had announced a resume for a reset `117 h` away)             | idle (`0844`)          |
| Idle between stop and resume        | 3 / 235 s / 380 s (`183 s` in `limit-wait`, `235 s`, `380 s`)                                        | waiting on a human     |
| Approval -> merge                   | 6 / 389.7 m / 455.6 m (`#689` about `16`; COH `#159` `34.1`; HAC `337.3`, `442.1`, `443.3`, `455.6`) | waiting on a human     |
| PR open -> merge                    | 6 / 483.5 m / 511.9 m (`#689` `46.7`; `#159` `54.3`; HAC `476.8`, `490.1`, `511.5`, `511.9`)         | mixed                  |

Split of the longest flow (`#693`, second and only wrapper run, `10,795 s`): Stages 1-3 `2,398 s` working; Stage 4
`8,214 s`, of which reviewer turns about `3,400 s`, resolver passes with real findings `2,274 s`, and capacity churn
`2,487 s` (`15:47:11Z -> 16:28:38Z`: two CI waits ending in a cancel, one resolver pass on a clean head, one CI wait on
the ledger-only head); Stage 5 `172 s`. `23%` of the run was runner capacity.

**Not measured in these logs (`0412`, `0829`):** the parts of a resolver pass (agent turn, pre-push test run, Markdown
gate, push), the parts of the planner turn, individual reviewer turn times, CI queue time per check (the macOS queue is
visible only as cancelled jobs), and the time of the post-merge runs.

---

## 4. Churn against the two gates (pipeline passes, consensus passes)

| Flow              | Pipeline heads | Review iterations | Made necessary by churn                                                                                   |
| ----------------- | -------------- | ----------------- | --------------------------------------------------------------------------------------------------------- |
| `0831` `COH #159` | 3              | 2                 | 1 iteration and 1 ledger-only head lost to the quota error; 1 Stage 5 head                                |
| `0837` `COH #160` | 2              | 1                 | 1 Stage 5 head; `272.9 s` pre-flight wait on a pending base                                               |
| `0833` `COH #161` | 2              | 1                 | 1 Stage 5 head; about `203 s` pre-flight wait                                                             |
| `0819` s2 `#691`  | 3              | 2                 | 1 Stage 5 head; 1 wrapper run lost to quota; `964.3 s` pre-flight wait on the cancelled base job          |
| `0825` `#692`     | 3              | 2                 | 1 Stage 5 head                                                                                            |
| `0832` `#690`     | 4              | 3                 | 1 Stage 5 head; 1 wrapper run and `803.9 s` lost in the Stage 3 base gate; 1 cancelled `Test - Unit` run  |
| `0383` s1 `#693`  | 5              | 4                 | 1 CI-only iteration, 1 resolver pass and 1 ledger-only head from capacity cancels (`41.5 min`); 1 Stage 5 |

`HAC`: `190` workflow runs (`150` pull-request on `15` heads, `18` push, `18` dynamic, `4` scheduled); `4` failed, all
`Test - Unit` with cancelled macOS shards (`3` on `#693`, `1` on `#690`); `8` still running on the two newest `main`
heads when counted. `COH`: `63` runs (`56` pull-request on `7` heads, `6` push, `1` scheduled), `0` failures. The `7`
flows ran CI on `22` heads for `13` code changes (`7` executions, `6` resolver pushes); `9` heads carry only ledger or
calibration commits (`0403`).

**Coordinator failures `CF-0156`-`CF-0166` and what they show:**

| Row       | Category           | Cost                                                      | Rule held since? / bean                                                      |
| --------- | ------------------ | --------------------------------------------------------- | ---------------------------------------------------------------------------- |
| `CF-0156` | resume-checkpoint  | `2 min`; one parked flow missed when its blocker cleared  | not tested in this window; `0523`                                            |
| `CF-0157` | overlap-scheduling | one driver session, no flow run                           | held (`0` overlap refusals); `0747` s5b still waits for a solo slot          |
| `CF-0158` | readiness-check    | one driver run on a bean blocked on the maintainer        | held; `0637` still waits                                                     |
| `CF-0159` | conflict-handling  | `35 min` resume ending halted                             | fixed in the engine by `#692` (`0825`)                                       |
| `CF-0160` | overlap-scheduling | one Stage 1-2 run parked                                  | fixed by `COH #157`; two coherence flows ran side by side at `13:52Z`        |
| `CF-0161` | intent-scope       | `73.9 min` run halted                                     | held: all `4` HAC intents name every required file; `0` touch-set violations |
| `CF-0162` | readiness-check    | two sweeps with no row                                    | held: `3` rows before the sweeps; **0838** still open for the mechanism      |
| `CF-0163` | brief              | none                                                      | held in this audit (no measurement in a `main` worktree); **0839**, **0840** |
| `CF-0164` | readiness-check    | `6.6 min` run parked on quota                             | new; **0844**                                                                |
| `CF-0165` | readiness-check    | one review iteration and `3 min` of `limit-wait`          | new, same cause as `CF-0164` seven minutes apart; **0844**                   |
| `CF-0166` | readiness-check    | `17.8 min` wrapper run, `13.4 min` of it in the base gate | new; **0842** (the engine re-runs the cancelled job itself)                  |

`readiness-check` now has `20` rows and `5` of the `11` rows reviewed here. `CF-0164` and `CF-0165` are the same failure
twice, so they get a mechanism (`0844`) and not another rule; `CF-0166` asks the coordinator to do by hand what Stage 4
already does for pull-request heads, so the gate gets it too (`0842`).

---

## 5. Remediation matrix

| Bean     | Status   | Aspect / area        | Evidence in this window                                                                                         |
| -------- | -------- | -------------------- | --------------------------------------------------------------------------------------------------------------- |
| **0842** | new      | 12, 8 / base CI gate | `CF-0166`: `803.9 s` then a refusal on `build (macos-latest)` cancelled for capacity; `964.3 s` on `#691`       |
| **0843** | new      | 12, 8 / Stage 4      | `#693`: `CI noise rerun ... could not be dispatched; resolving`; `41.5 min` after a `3/3` approval              |
| **0844** | new      | 11, 12 / pre-flight  | `CF-0164`, `CF-0165`: two launches on a runner out of quota until `2026-12-13T10:28Z`; `limit-wait` for `117 h` |
| **0845** | new      | 10 / harness docs    | skill line `353` says `600 s`; `flow_base_ci.py` and `base_ci_gate.py` use `1200 s`; a `964.3 s` wait passed    |
| **0846** | new      | 4, 5, 9 / HAC        | `review_markdown_gate.py`: `PRETTIER_COMMAND = ["npx", "prettier"]` fallback and a stale `# why:` after `#690`  |
| **0847** | new      | 11 / benchmark floor | floor file cites completed `0831`; floor `5` unconfirmed; `8` open tasks, `5` fix beans in progress or queued   |
| **0394** | extended | 12 / pre-flight      | `272.9 s` and about `203 s` waits on a pending base ahead of Stages 1-2 (`299 s`, `298 s`)                      |
| **0412** | extended | 10 / timing          | resolver passes `9.9-24.5 min` and the `14.8 min` planner turn have no internal split                           |
| **0713** | extended | 2 / wrappers         | audit AST count `215 -> 217`                                                                                    |
| **0383** | open     | 12 / Stage 5         | slice 1 merged as `#693`; no `main`-moved case in this window, so not yet measurable (bean not edited here)     |
| **0813** | open     | 8 / capacity         | residue (acceptance item 1) now has two concrete slices: **0842**, **0843**                                     |
| **0838** | open     | 11 / readiness       | rows were written by hand for both sweeps; the driver still does not write them                                 |
| **0821** | open     | 10 / audit script    | `tool_call_failure_rate` still `NOT_MEASURED`                                                                   |
| **0830** | open     | 10 / audit script    | one `--json --out-dir todo` run plus a hand-written report avoids the second run                                |

_(Completed in window: `0831` via `COH #159`. Merged at `22:08Z`, post-merge bookkeeping in progress by another agent:
`0810` v3 via `#689`, `0832` via `#690`, `0819` slice 2 via `#691`, `0825` via `#692`, `0383` slice 1 via `#693`. Beans
`0383`, `0819`, `0825`, `0832` and `0841` were not edited by this audit.)_

---

## 6. Examined and Found in Order

- `0` overlap refusals, `0` admission refusals, `0` re-plans, `0` touch-set violations, `0` stall kills in `7` flows;
  the `CF-0161` wording rule (every required file named in the goal) is visible in all `4` HAC intents.
- Every park and halt resumed from its checkpoint without redoing a finished stage; the runner switch mid-flow (`#159`
  at Stage 4, `#690` and `#691` at Stage 3) cost no rework.
- Batch readiness rows precede both sweeps, and the HAC sweep merged on the base the row names.
- `0` CI failures on coherence; no HAC run failed on a code defect of an approved head.
- Scoped re-reviews worked as designed: deltas of `10-301` lines, `DiffGate holds` on the ledger-only head of `#693`.
- The reviewers' iteration-1 findings on `#691`, `#692` and `#693` are real defects in the change under review, each
  fixed in one resolver pass; the wording defect they found in `withdraw_consensus` is already bean `0841`.
- The one HAC guardrail touch in the window (`0f83e58a1`, `#690`) installs a pinned Prettier in the hygiene workflow; it
  tightens the check and was the bean's stated scope.
- Coherence `41/49` with `open_tasks 8` matches the figure the `#159` flow reported on its own head; the equal HAC
  figure (`41/49`, `8` open) is a coincidence of two separate task sets, checked against both entrypoints.
- `0` reverts, `0` `--skip-review` mentions, `0` bare `except`, `0` unpinned Actions or Docker `FROM`, `100.0%`
  return-typed, `0` test files over 900 lines, `0` docstring growth.
- The duplicate `CF-0028` id in the failure ledger is the known pre-check row (`check_failure_ledger.py`, bean `0606`).
- `flow/lazy_exports.json` is the one HAC hot file (`5` touches in `50` commits); it is generated, merged cleanly in the
  four-PR sweep and caused no refusal in this window, so no bean.

---

## 7. Held-Out pass@1 History (Latest Snapshots)

| Generated at           | Repo                  | Commit      | Pass@1       | Passed / Total | Open tasks |
| ---------------------- | --------------------- | ----------- | ------------ | -------------- | ---------- |
| `2026-12-08T11:41:21Z` | `holon-agentic-coder` | `438fa532e` | 0.836735     | 41 / 49        | —          |
| `2026-12-08T11:41:21Z` | `holon-coherence`     | `a105ef4f2` | 0.97561      | 40 / 41        | —          |
| `2026-12-08T12:40:36Z` | `holon-agentic-coder` | `4aa9dc527` | 0.836735     | 41 / 49        | —          |
| `2026-12-08T12:40:36Z` | `holon-coherence`     | `3d050163d` | 1.0          | 41 / 41        | —          |
| `2026-12-08T22:10:34Z` | `holon-agentic-coder` | `bc9eec7d9` | 0.836735     | 41 / 49        | 8          |
| `2026-12-08T22:10:34Z` | `holon-coherence`     | `c58132cf8` | **0.836735** | **41 / 49**    | **8**      |

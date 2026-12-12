# Holon Ecosystem Architecture & Source-Code Audit (2026-12-08T12-40-36Z)

**Trigger:** fifth-merge self-improvement audit. `6` merges since the `2026-12-08T11:48:43Z` entry
([ecosystem-audit-report-2026-12-08T11-41-21Z.md](ecosystem-audit-report-2026-12-08T11-41-21Z.md)): `HAC #683`
(`9f071fa54`, bean `0820`), `HAC #684` (`5ef90b913`, bean `0819` slice 1), `HAC #685` (`3f7b22ee3`, bean `0817`),
`HAC #688` (`4aa9dc527`, bean `0713` s14), `COH #157` (`d14692ccb`, bean `0826` coherence slice) and `COH #158`
(`3d050163d`, bean `0824`), merged `12:05:19Z-12:27:07Z`.\
**Method:** `ecosystem_audit.py --out-dir docs --history-dir docs --baseline todo/ecosystem-baseline-hac.json` in
script-managed throwaway detached worktrees at `origin/main` (never `apps/*/main`, `CF-0153`, `CF-0163`), JSON snapshot
at `todo/ecosystem-audit-report-2026-12-08T12-40-36Z.json` (a second run, `0830`), diffed against
`todo/ecosystem-audit-report-2026-12-08T11-41-21Z.json`. Flow timing from the `4` window logs in `todo/flow-*.log`
(`hac-inline-shallow-wrappers-s14` from `11:48:43Z`, `coh-ratchet-paths-key`, `coh-safe-int-infinite-count`,
`hac-s4-diffgate-reuse-v3`); GitHub pull requests `#683-#685`, `#688`, `#689`, `COH #157`, `#158` and the workflow runs
created since `11:48:43Z` (`HAC` `55`, `COH` `44`); `.agents/ledger/batch-readiness.jsonl` (`37` rows) and
`coordinator-failures.jsonl` (`164` rows, `CF-0162` and `CF-0163` new). Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **Both `main` branches are green:** `HAC main@4aa9dc527` `7/7` workflows (also `7/7` on `9f071fa54` and `5ef90b913`;
  no run is listed for `3f7b22ee3`, whose content the green tip covers); `COH main@3d050163d` `6/6` (also `6/6` on
  `d14692ccb`). `0` failed or cancelled runs among `99` workflow runs.
- **No flow run was wasted in this window.** All `3` flows launched (`0826` coherence slice, `0824`, `0810` v3) and the
  tail of `0713` s14 finished all five stages; each review was `3/3 APPROVED (0/0/0)` at iteration `1`. `0810` v3
  (`#689`, open) passed in `53.9 min` after v2 lost `73.9 min`: the `CF-0161` rule (name every required file in the
  goal) held.
- **Two ledger rows, both repeats of a recorded rule:**
  1. **`CF-0162` (`readiness-check`, now `17` rows):** two HAC merge sweeps (`#686 #687`, then `#683 #684 #685 #688`)
     with no `BATCH READY` row. This is the tenth audit since `2026-12-07` to record merges without a row (`0791`).
     `#683`, `#684` and `#685` merged on top of two `main` commits their CI never saw. New bean **0838** (high) makes
     the flow driver write the row itself.
  2. **`CF-0163` (`brief`, now `34` rows):** a post-merge subagent ran `check_shallow_wrappers.py` inside the HAC `main`
     worktree, the same breach as `CF-0153` and `CF-0120`, with the rule in its brief. A read-only run leaves nothing
     for `check_main_worktrees.py` to see. New beans **0839** (high: the command guard refuses it) and **0840** (normal:
     the audit reports that number, so nobody fetches it by hand).
- **The Stage 5 merged-head wait bought nothing (`0383`, extended):** `#688` waited `776 s` and `#689` `696 s`; Stage 5
  took `949.8 s` and `869.8 s` on HAC against `118.9 s` and `134.8 s` on coherence. The three PRs that paid this wait in
  the previous window were merged more than an hour later on a newer `main`.
- **HAC approval to merge was `51.1-88.4 min` (waiting on a human); coherence `3.2 min` and `3.3 min`.**
- **Coherence held-out pass@1 is saturated again: `0.97561 (40/41)` -> `1.0 (41/41)`** after `#158` (`0831`; its flow
  was being prepared by another agent at the time of writing, with defect beans `0833`-`0837`).
- **Shallow-wrapper inlining has reached its end (`0713`, extended):** slice 14 spent a `39.6 min` flow on `4` of `249`
  wrappers; the single-call pool is nearly empty and the `<3%` target needs about `108` more removals.

---

## 1. Metrics (current vs `2026-12-08T11-41-21Z`)

| Metric                               | `holon-agentic-coder@4aa9dc527`                           | `holon-coherence@3d050163d`                          |
| ------------------------------------ | --------------------------------------------------------- | ---------------------------------------------------- |
| Non-test files / LOC                 | 493 / 73,147 (= / +80)                                    | 116 / 14,282 (=)                                     |
| Test files / LOC / tests             | 545 / 147,909 / 6,757 (+2 / +690 / +23)                   | 108 / 28,449 / 1,465 (= / +83 / +3)                  |
| Return-typed / typechecker           | 100.0% / mypy (4,508/4,508, +2)                           | 100.0% / mypy (853/853, =)                           |
| Files >200 / >350 / >400 / >900      | 119 / 17 / 15 / 0 (=)                                     | 14 / 3 / 0 / 0 (=)                                   |
| Max CC / max nesting / noqa          | 15 / 5 / 22 (=)                                           | 14 / 4 / 5 (=)                                       |
| Shallow wrappers (audit AST metric)  | **215** (4.8%, `217 -> 215`); target's own script: `245`  | 49 (5.7%, =)                                         |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (=)                                             | 0 / 0 / 5 (=)                                        |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                           | 0 / 5 / 0 (=)                                        |
| Docstrings / `# why:` / other prose  | 9 / 972 / 3 (= / +2 / =)                                  | 0 / 41 / 0 (=)                                       |
| `sys.exit` / direct env reads        | 61 / 75 (=)                                               | 11 / 5 (=)                                           |
| Import SCCs / unimported             | 1 / 0 (=)                                                 | 0 / 0 (=)                                            |
| Unpinned Actions / Docker FROM       | 0 / 0                                                     | 0 / 0                                                |
| Pending fragments files/rows; chrono | 1,041 / 11,492 (+12f / +65r); 0                           | 279 / 2,598 (+6f / +28r); 16                         |
| Reverts / guardrail touches (w=50)   | 0 / 1 (`#685`: Prettier pinned in the hygiene workflow)   | 0 / 4 (`5 -> 4`)                                     |
| Touch-set precision / recall         | 0.947 / 0.910 (= / +0.001)                                | 0.990 (=)                                            |
| EV error median / bug drag           | **12.095** / 23 (`12.12 -> 12.095`)                       | 0.58 / 0 (=)                                         |
| Diff lines median                    | **474.5** (`479.0 -> 474.5`)                              | **326.0** (`335.0 -> 326.0`)                         |
| Held-out pass@1                      | 0.836735 (41/49) (=)                                      | **1.0 (41/41)** (`0.97561 (40/41)` ->; **0831**)     |
| Duration median / tokens             | 958.4 s / 142,099.0 (`n=71/601` = `11.8%`, `4/4` new)     | 240.7 s / 63,482.0 (`n=16/116` = `13.8%`, `2/2` new) |
| Tool-call failure rate               | `NOT_MEASURED` by the script (`#683` merged; -> **0821**) | `NOT_MEASURED`                                       |
| Coordinator failures / repeat rate   | 164 / 93.3% (`brief` 34, `readiness-check` 17)            | (shared harness ledger)                              |
| `main` CI                            | **green** (`4aa9dc527` 7/7)                               | **green** (`3d050163d` 6/6)                          |

_(The script's auto-discovery also scanned `apps/local-llm-eval@11b72c782`: unchanged, out of scope for beans.)_

**Baseline latch (`todo/ecosystem-baseline-hac.json`):** 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files`
`423 -> 1,041`, `0636`), 1 skipped. Explicit `NOT_MEASURED`: `context_compaction_loss`, `test_flakiness_rate` (`0759`),
`patch_to_verdict_latency_seconds` (`0759`, `0829`), `tool_call_failure_rate` (`0821`).

**Done well vs could be better:**

- **Done well:** `4/4` reviews approved at iteration `1`; `0` failed flow runs; `0` CI failures in `99` runs; the re-cut
  of `0810` passed first time once the goal named every required file; coherence unblocked for concurrent flows (`#157`)
  `65 min` after the refusal; tokens on all `6` new calibration rows; `0` reverts, `0` `--skip-review`, `100.0%`
  return-typed, the only guardrail touch is a pin that tightens the workflow.
- **Could be better:** no batch readiness verdict for any merge today (`0838`, `0791`); a third measurement in a `main`
  worktree (`0839`, `0840`); a Stage 5 wait of `12-13 min` on a head that is stale again at merge (`0383`); HAC pull
  requests waiting `51-88 min` for the merge; a benchmark that saturates within the hour (`0831`); wrapper slices that
  cost a full flow for four functions (`0713`); an audit run that still needs two passes (`0830`).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)      | gap | Bean that closes the gap                                                                                                   |
| --- | ----------------------------- | ---------------- | --- | ---------------- | --- | -------------------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 9.0 (=)          | 0.5 | **9.6** (=)      | —   | HAC: **0531** (1 SCC), **0685**. COH at bar.                                                                               |
| 2   | Modularity & sizing           | 8.7 (=)          | 0.8 | 9.3 (=)          | 0.2 | HAC: **0713** (needs the seam decision), **0812**, **0746**, **0537**. COH: **0637** (waits on the maintainer).            |
| 3   | Complexity & control flow     | 9.4 (=)          | 0.1 | **9.5** (=)      | —   | HAC: **0747** (s5b is a solo sweep). COH at bar.                                                                           |
| 4   | Clean code & idiomatic Python | 8.9 (=)          | 0.6 | 9.4 (=)          | 0.1 | HAC: **0533**, **0223** (`61` `sys.exit`, `75` env reads). COH: `11` `sys.exit`.                                           |
| 5   | Self-documenting code         | **9.8** (=)      | —   | **9.6** (=)      | —   | Both at bar (`972` / `41` `# why:`).                                                                                       |
| 6   | Extensibility & seams         | 9.0 (=)          | 0.5 | 9.4 (=)          | 0.1 | HAC: **0270**, **0794**.                                                                                                   |
| 7   | Verification & determinism    | **9.5** (+0.1)   | —   | **9.5** (=)      | —   | HAC: `#684` and `#685` merged; flakiness still `NOT_MEASURED` (**0759**), **0832**.                                        |
| 8   | Resilience & failure modes    | **9.7** (=)      | —   | **9.6** (+0.1)   | —   | HAC open: **0825**, **0418**, **0819** (later slices). COH: `#157`, `#158` merged.                                         |
| 9   | Security & guardrails         | **9.5** (=)      | —   | **9.7** (=)      | —   | Both at bar. Process guard gaps: **0839**.                                                                                 |
| 10  | Observability & knowledge     | 8.5 (+0.1)       | 1.0 | 7.8 (=)          | 1.7 | **0821**, **0636** (`1,041` / `279` pending), **0412**, **0829**, **0830**, **0840**.                                      |
| 11  | Self-improvement efficacy     | 9.4 (=)          | 0.1 | 9.3 (=)          | 0.2 | HAC: **0838**, **0791**, **0545**. COH: **0831** (saturated again).                                                        |
| 12  | Loop efficiency & economics   | 8.3 (+0.1)       | 1.2 | 8.9 (+0.1)       | 0.6 | HAC: **0383**, **0829**, **0403**, **0418**, **0825**, **0810** (`#689` open). COH: none open in this window.              |
|     | **Mean (12 aspects)**         | **9.14** (+0.02) |     | **9.30** (+0.02) |     | At or above 9.5: HAC Self-doc, Verification, Resilience, Security; COH Arch, Complexity, Self-doc, Verif, Resil, Security. |

Scores for aspects 6, 8, 9, 10, 11 and 12 are the auditor's qualitative reading of the measured signals; the script
emits signals only. Reasons for the deltas: HAC 7 (+0.1) the resolver pre-push gate no longer halts on a failure the
engine classed as pre-existing (`#684`) and the formatting test no longer depends on the network (`#685`); HAC 10 (+0.1)
execution summary rows now carry tool telemetry (`#683`), not yet read by the audit; HAC 12 (+0.1) no discarded run in
the window and a first-time pass of the `0810` re-cut, held back by the merged-head waits; COH 8 (+0.1) the ratchets
config key (`#157`) and the `OverflowError` path (`#158`); COH 12 (+0.1) two flows of `14.5 min` and `12.5 min`, tokens
median `72,944.5 -> 63,482.0`. COH 11 is held at `9.3`: every defect the benchmark exposed is fixed, and the benchmark
is saturated again.

---

## 3. Per-step timing (`4` window flow logs)

Format: `count / median / longest`. Full flows in the window: COH `0826` slice (`#157`), COH `0824` (`#158`), HAC `0810`
v3 (`#689`, launched `11:45:50Z`). Tail only: HAC `0713` s14 (`#688`; Stage 5 ended `11:49:09Z`, its earlier steps were
counted in the previous audit). Durations are the wrapper's `step end` values.

| Step                                | Window flows                                                                                           | Class                  |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------ | ---------------------- |
| Pre-flight (ok)                     | 3 / 8.4 s / 11.3 s (overlap `1.2-6.1 s`, `base-ci` `4.3-4.6 s`, worktree `0.0-2.6 s`)                  | working                |
| Pre-flight (stopped)                | 0                                                                                                      | —                      |
| Stage 1 intent                      | 3 / 15.9 s / 16.3 s                                                                                    | working                |
| Stage 2 plan (first)                | 3 / 125.4 s / 210.7 s (COH `116.4 s`, `125.4 s`; HAC `210.7 s`); `0` re-plans, `0` stall kills         | working                |
| Stage 3 admission                   | 3 passed / 0 s wait; `0` refusals                                                                      | —                      |
| Stage 3 execute (success)           | 3 / 268.0 s / 979.9 s (COH `232.3 s`, `268.0 s`; HAC `16.3 min`)                                       | working                |
| Stage 3 execute (failed)            | 0                                                                                                      | —                      |
| Stage 4 review (approved)           | 3 / 333.6 s / 1144.9 s (`1` iteration each)                                                            | working + CI           |
| Reviewer ensemble turn              | 3 / 5.0 min / 9.9 min (COH `2.8`, `5.0`; HAC `9.9`; per-reviewer times not logged)                     | working                |
| Stage 4 CI wait after reviewers     | 3 / 32.7 s / 506.5 s (COH `~0 s`, `32.7 s`; HAC `#689` `506.5 s`)                                      | waiting on CI (`0829`) |
| Stage 5 calibrate (no `main` merge) | 2 / 126.9 s / 134.8 s (COH)                                                                            | working + CI           |
| Stage 5 calibrate (`main` moved)    | 2 / 909.8 s (15.2 m) / 949.8 s (`#688`, `#689`); both over the `10 min` budget warning                 | waiting on CI (`0383`) |
| Stage 5 merged-head CI wait         | 2 / 736 s / 776 s (`#688` `11:33:33Z -> 11:46:29Z`, `#689` `12:25:38Z -> 12:37:14Z`)                   | waiting on CI (`0383`) |
| Stage 5 final-head CI settle        | 4 / 89.5 s / 99.3 s (`65.0`, `81.2`, `97.9`, `99.3 s`)                                                 | waiting on CI          |
| Wrapper `verify`                    | 4 / 3.75 s / 4.0 s                                                                                     | working                |
| `holon-run` total (success)         | COH 2 / 747.5 s, 872.8 s; HAC `#689` 3234.0 s (53.9 m); (`#688` 2374.1 s, mostly previous window)      | working + CI           |
| `holon-run` total (failed)          | 0                                                                                                      | —                      |
| Idle between stop and resume        | 0                                                                                                      | —                      |
| Approval -> merge                   | 6 / 65.6 m / 88.4 m (COH `3.2`, `3.3`; HAC `#688` `51.1`, `#685` `80.1`, `#684` `86.1`, `#683` `88.4`) | waiting on a human     |
| PR open -> merge                    | 6 / 78.2 m / 100.5 m (COH `6.9`, `8.5`; HAC `60.5`, `95.8`, `95.9`, `100.5`)                           | mixed                  |

Split of the one full HAC flow (`#689`, `3,234.0 s`): working `1,932 s` (pre-dispatch and stages 1-3 `1,207 s`,
reviewers and ledger commit `638 s`, calibration work `76 s`, verify aside), waiting on CI `1,300 s` (`506.5 s` in Stage
4, `696 s` merged-head, `97.9 s` final-head): `40%` of the run is CI wait, and `696 s` of it is the second wait.

**Not measured in these logs (`0412`, `0829`):** individual reviewer turn times, the Stage 3 split between the agent and
`pytest`, individual push durations, CI queue time per check, the time a post-merge run spends and whether the three
post-merge runs in the window again narrowed `post_merge_prune.py` by hand (`0828`; they left no log).

---

## 4. Churn against the two gates (pipeline passes, consensus passes)

| Flow                   | Pipeline heads           | Review iterations | Made necessary by churn                                                  |
| ---------------------- | ------------------------ | ----------------- | ------------------------------------------------------------------------ |
| `0826` `COH #157`      | 2                        | 1                 | 1 Stage 5 head (ledger rows ride with the calibration push)              |
| `0824` `COH #158`      | 2                        | 1                 | 1 Stage 5 head                                                           |
| `0810` v3 `#689`       | 3                        | 1                 | 2 Stage 5 heads (merge of `main`, calibration); `696 s` merged-head wait |
| `0713` s14 `#688`      | 3                        | 1                 | 2 Stage 5 heads; `776 s` merged-head wait                                |
| `#683`, `#684`, `#685` | 3 each (previous window) | 1 each            | merged `68-74 min` after their merged-head CI, on a newer `main`         |

`HAC`: `55` workflow runs (`30` pull-request on `3` heads of `#689`, `18` push, `7` dynamic), `0` failures. `COH`: `44`
runs (`32` pull-request on `4` heads, `12` push), `0` failures. The `3` flows of the window ran CI on `7` heads for `3`
code changes (`0403`). No readiness row was written for any of the `6` merges (`0791`, `0838`).

**Coordinator failures in the window and what they cost:**

| Row       | Category        | Cost                                                                                 | Bean               |
| --------- | --------------- | ------------------------------------------------------------------------------------ | ------------------ |
| `CF-0162` | readiness-check | two merge sweeps (six PRs) with no auditable combined check; `main` green both times | **0838**, 0791     |
| `CF-0163` | brief           | no damage; third recorded measurement in a `main` worktree (`CF-0120`, `CF-0153`)    | **0839**, **0840** |

Both rows repeat a rule that was already written down (`.agents/pr-merging.md` and the standing git-safety preamble), so
both get a mechanism and not another rule.

---

## 5. Remediation matrix

| Bean     | Status   | Aspect / area        | Evidence in this window                                                                                 |
| -------- | -------- | -------------------- | ------------------------------------------------------------------------------------------------------- |
| **0838** | new      | 11 / readiness       | `CF-0162`: `6` merges, `0` rows; `#683-#685` merged on two unseen `main` commits; driver writes the row |
| **0839** | new      | harness / guard      | `CF-0163` repeats `CF-0153` and `CF-0120`; a read-only run is invisible to `check_main_worktrees.py`    |
| **0840** | new      | 10 / audit script    | audit reads `215`, the target's ratchet script `245`; both breaches fetched the second number by hand   |
| **0791** | extended | 11 / readiness       | still `37` rows; last row is the `not-ready` row of `2026-12-07T23:51:41Z`                              |
| **0383** | extended | 12 / Stage 5         | `776 s` and `696 s` merged-head waits; Stage 5 `909.8 s` median on HAC against `126.9 s` on coherence   |
| **0713** | extended | 2 / wrappers         | `39.6 min` flow for `4` of `249`; pool nearly empty; about `108` removals short of `<3%`                |
| **0821** | extended | 10 / audit script    | `#683` merged, `tool_call_failure_rate` still `NOT_MEASURED`                                            |
| **0829** | extended | 12 / pipeline        | Stage 4 CI wait `506.5 s` on `#689` with two HAC flows in flight                                        |
| **0830** | extended | 10 / audit script    | second run needed again for the JSON snapshot                                                           |
| **0831** | open     | 11 / COH benchmark   | `41/41`; flow in preparation by another agent (defect beans `0833`-`0837`)                              |
| **0810** | open     | 12 / Stage 4         | v3 `#689` approved and calibrated, waiting for the maintainer                                           |
| **0828** | open     | harness / post-merge | not measured in this window (no post-merge log)                                                         |

_(Completed in window: `0820` via `#683`, `0817` via `#685`, `0824` via `#158`. Slices merged: `0819` slice 1 via
`#684`, `0713` s14 via `#688`, `0826` coherence slice via `#157`.)_

---

## 6. Examined and Found in Order

- Both target `main` branches green on every merge commit that has runs; `0` failed or cancelled runs in `99`.
- `4/4` Stage 4 approvals at iteration `1`, `0` reruns, `0` resolver passes, `0` CI-noise events.
- `0` pre-flight stops, `0` admission refusals, `0` re-plans, `0` touch-set violations, `0` failed `holon-run` steps, no
  parked flow and no stop-to-resume idle time.
- The second concurrent coherence flow is no longer refused: `#157` renamed the config key and `0824` was admitted.
- The one HAC guardrail touch in the window (`3f7b22ee3`, `#685`) pins Prettier in the hygiene workflow; it tightens the
  check and was the bean's stated scope.
- Tokens recorded on all `6` new calibration rows (`HAC` `71/601`, `COH` `16/116`).
- `0` reverts, `0` `--skip-review` mentions, `0` bare `except`, `0` unpinned Actions or Docker `FROM`, `100.0%`
  return-typed, `0` test files over 900 lines, `0` docstring growth, `2` fewer shallow wrappers.
- `CF-0162` and `CF-0163` were written to the ledger within `16 min` of the sweep, each with its preventive rule.

---

## 7. Held-Out pass@1 History (Latest Snapshots)

| Generated at           | Repo                  | Commit      | Pass@1   | Passed / Total |
| ---------------------- | --------------------- | ----------- | -------- | -------------- |
| `2026-12-08T10:08:58Z` | `holon-agentic-coder` | `f238db021` | 0.836735 | 41 / 49        |
| `2026-12-08T10:08:58Z` | `holon-coherence`     | `d64ba5740` | 1.0      | 35 / 35        |
| `2026-12-08T11:41:21Z` | `holon-agentic-coder` | `438fa532e` | 0.836735 | 41 / 49        |
| `2026-12-08T11:41:21Z` | `holon-coherence`     | `a105ef4f2` | 0.97561  | 40 / 41        |
| `2026-12-08T12:40:36Z` | `holon-agentic-coder` | `4aa9dc527` | 0.836735 | 41 / 49        |
| `2026-12-08T12:40:36Z` | `holon-coherence`     | `3d050163d` | **1.0**  | **41 / 41**    |

# Holon Ecosystem Architecture & Source-Code Audit (2026-12-09T21-53-21Z)

**Trigger:** fifth-merge self-improvement audit, run by the maintainer through the ecosystem-audit skill. The brief
named `12:42:32Z` as the last report and HAC `#712`-`#717` as the window. Those five merges were already covered by the
`2026-12-09T14:37:43Z` report
([ecosystem-audit-report-2026-12-09T14-37-43Z.md](ecosystem-audit-report-2026-12-09T14-37-43Z.md), the newest entry in
the audit log). This audit therefore covers what merged after it: **22 merges** in one maintainer sweep at
`20:47:55-20:54:31Z`. HAC: `#716`, `#718`-`#726`, `#728`-`#733`, `#735` (18). Coherence: `#166`-`#169` (4). Scores show
deltas against both the `12:42:32Z` report (as briefed) and the `14:37:43Z` report.\
**Method:** one run of `ecosystem_audit.py --out-dir docs --snapshot-dir todo` with `NPM_CONFIG_OFFLINE=true`, in
script-managed throwaway detached worktrees at `origin/main` (`HAC 024f1f520`, `COH ec459ee17`, re-read with
`git ls-remote`; never `apps/*/main`). JSON snapshot `todo/ecosystem-audit-report-2026-12-09T21-53-21Z.json`, diffed
against the `12-42-32Z` and `14-37-43Z` snapshots. This hand-written report replaces the script's Markdown at the same
timestamp (`0830`). Other sources:

- the 23 window flow logs (`todo/flow-{hac,coh}-<slug>.log`, the 17 merged HAC flows plus open `#727`/`#734`, and the 4
  Coherence flows);
- GitHub check runs and job records on `main` pushes, and `gh run list --event merge_group`;
- PR merge-queue timelines, and both repositories' rulesets;
- `coordinator-failures.jsonl` (`181` rows; `CF-0175`-`CF-0180` reviewed).

Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **macOS hosted-runner capacity was the window's dominant cost.** `14` Stage 4 halts on `PENDING_CI` across `9/17` HAC
  flows. Each came after the full `1,800 s` CI wait budget, with every reviewer `APPROVED (0/0/0)` and "no test failed".
  macOS legs queued up to `3,797 s`. The HAC Stage 4 median rose from `1,195 s` to `3,341 s`. After a second identical
  halt, flows sat `20.8-72.0 min` before a resume (`219 min` in total). `#730` (`0874`) stops charging queue time to the
  budget, but it merged at `20:53Z` and no window flow ran with it (`0829`, `0630` extended).
- **`main` is red on HAC at `024f1f52`.** `unit (macos-latest, shard 2 of 2)` was cancelled twice with no runner and `0`
  steps (`43 min`, then `15 min`). The sweep pushed `18` main commits in `7 min`: about `108` push runs and `54` macOS
  jobs, none cancelled as superseded. Coherence `31bdab10` was red the same way; its tip `ec459ee` is green (`0872`
  extended).
- **The required-checks rule (`0866`) landed at `20:55:48Z`, after the sweep, and has never been exercised.** No
  `merge_group` run exists in either repository. The rule requires every macOS leg (which the gate runs in full on
  `merge_group`) and a `macOS gate` context that two workflows share. With the macOS queue measured above, the next
  sweep risks queue ejections (new **0883**).
- **No merge before its Stage 5 finished.** Every merged flow had ended `9-391 min` before the sweep. `#728` (Stage 4 no
  longer says "ready to merge") and `#729` (PR held on unverified CI) shipped from `0871`. The draft-until-calibrated
  slice `#727` is parked after two Stage 4 scope halts (`CF-0178`, new **0884**).
- **Review quality held:** `16/17` merged HAC PRs and `3/4` Coherence PRs reached `3/3 APPROVED (0/0/0)` at iteration 1.
  The exceptions are `#718` (the `CF-0175` launch) and `#166` (one resolver pass, then approved).
- **Coordinator ledger rules are still broken on the same day they are written:** `CF-0179` repeats `CF-0176` (brief,
  within 4 h) and `CF-0180` repeats `CF-0175` (readiness-check). Both are extended onto the beans that replace rule text
  with checks (`0580`, `0775`).

---

## 1. Metrics (current vs `12-42-32Z` / `14-37-43Z`)

| Metric                               | `holon-agentic-coder@024f1f520`                                               | `holon-coherence@ec459ee17`                           |
| ------------------------------------ | ----------------------------------------------------------------------------- | ----------------------------------------------------- |
| Non-test files / LOC                 | 507 / 74,977 (`+2 / +454` vs 12:42; `+1 / +268` vs 14:37)                     | 119 / 14,457 (`= / +47`)                              |
| Test files / LOC / tests             | 582 / 157,862 / 7,202 (`+16 / +2,421 / +111`; `+13 / +1,970 / +82`)           | 111 / 29,048 / 1,497 (`+1 / +123 / +8`)               |
| Return-typed / typechecker           | 100.0% / mypy                                                                 | 100.0% / mypy                                         |
| Files >200 / >350 / >400 / >900      | 126 / 17 / 15 / 0 (`+3` over 200)                                             | 14 / 0 / 0 / 0 (=)                                    |
| Max CC / max nesting / noqa          | 15 / 4 / 22 (=)                                                               | 14 / 4 / 4 (=)                                        |
| Shallow wrappers (audit AST)         | 221 (4.8%; `+1` vs 12:42, = vs 14:37)                                         | 49 (5.6%, =)                                          |
| Shallow wrappers (target's script)   | 256 / 4,708 (5.44%; was 255 / 4,672, 256 / 4,688; ceiling 310)                | `NOT_MEASURED` (no script)                            |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (=)                                                                 | 0 / 0 / 5 (=)                                         |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                                               | 0 / 5 / 0 (=)                                         |
| Docstrings / `# why:` / other prose  | 9 / 1,016 / 3 (`+10` / `+5` `# why:`)                                         | 0 / 43 / 0 (=)                                        |
| `sys.exit` / direct env reads        | 61 / 75 (=)                                                                   | 11 / 5 (=)                                            |
| Import SCCs / unimported             | 1 / 0 (=)                                                                     | 0 / 0 (=)                                             |
| Unpinned Actions / Docker FROM       | 0 / 0                                                                         | 0 / 0                                                 |
| Required status checks on `main`     | 14 contexts (ruleset `29140381`, `20:55:48Z`); `0` merge_group runs           | 11 contexts (`29140384`); `0` merge_group runs        |
| Pending fragments files/rows; chrono | 1,176 / 12,529 (`+66f / +478r`; `+51f / +360r`); 0                            | 312 / 2,775 (`+12f / +67r`); 16                       |
| Reverts / guardrail touches (w=50)   | 0 / 4 (`+1`: `#721` workflows)                                                | 0 / 2 (`#166` replaced an older one)                  |
| Touch-set precision / recall         | 0.950 / 0.918 (`0.948 / 0.914`)                                               | 0.991 / 0.993                                         |
| EV error median / bug drag           | 11.535 / 23 (`11.77 -> 11.72 -> 11.535`)                                      | 0.55 / 0 (`0.56`)                                     |
| Diff lines median                    | 439 (`465 -> 454 -> 439`)                                                     | 311 (`319`)                                           |
| Held-out pass@1 / open tasks         | 0.836735 (41/49) / 8 (=)                                                      | **0.907407 (49/54)** / 5 (= floor `5`; `#169` refill) |
| Duration median / tokens median      | 990.0 s / 219,077 (`n=117/647`; was 990.9 s / 170,879 and 982.35 s / 182,310) | 240.75 s / 107,878 (`254.95 s / 84,217`)              |
| Tool-call failure rate               | 0.0 (`0/525` calls; `10/614` executions)                                      | 0.0 (`0/152`; `6/134`)                                |
| Coordinator failures                 | 181 (`+6` vs 12:42: `CF-0175`-`CF-0180`; `+4` vs 14:37)                       | (shared harness ledger)                               |
| `main` CI                            | **red** at `024f1f520` (macOS capacity cancel x2); `ba1733ec` red             | green at `ec459ee`; `31bdab10` red (capacity)         |

_(The script's auto-discovery also scanned `apps/local-llm-eval@11b72c782`: unchanged, out of scope for beans.)_

Explicit `NOT_MEASURED` entries:

- `context_compaction_loss`.
- `test_flakiness_rate` and `patch_to_verdict_latency_seconds` (`0759`).
- Coherence `target_shallow_wrapper_ratchet` (no script in the repository).
- The Stage 3 split between agent and test time (`#734` in flight).
- macOS queue time on `main` pushes and in the merge queue, read by hand here (`0872`, `0883`).

**Done well vs could be better:**

- **Done well:**
  - 22 merges, `0` reverts, `0` `--skip-review`.
  - Six resilience fixes merged: `#725` (cancelled CI is not a finding), `#730` (queue time is not budget),
    `#731`/`#732` (Stage 5 push retry), and `#733`/`#735` (resolver and agent turns watch the worktree).
  - Two long-standing timing gaps closed: `#720` (review log streams live, `0867`) and `#724` (resolver pass timing,
    `0412`).
  - Required checks now exist in both repositories.
  - Coherence's held-out set grew by five real open defects (`#169`, `0876`) and two defect fixes shipped (`#167`,
    `#168`).
  - Stage 5 median fell to `205.5 s`: there was no `main` sync, because merges waited for the sweep.
- **Could be better:**
  - macOS capacity cost `14` halts and `219 min` idle (`0829`, `0630`).
  - `main` is red from capacity (`0872`).
  - The queue's required checks have not been tested and depend on the same capacity (`0883`).
  - Stage 3 doubled under concurrency (`0867`).
  - Ledger rules repeat (`0580`, `0775`), and the scope halts come from unchecked callers (`0884`).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (vs 12:42 / vs 14:37) | gap | COH (vs 12:42 / vs 14:37) | gap | Bean that closes the gap                                                                         |
| --- | ----------------------------- | ------------------------- | --- | ------------------------- | --- | ------------------------------------------------------------------------------------------------ |
| 1   | Architecture & boundaries     | 9.0 (= / =)               | 0.5 | **9.6** (= / =)           | —   | HAC: **0531** (1 SCC), **0685**.                                                                 |
| 2   | Modularity & sizing           | 8.6 (= / =)               | 0.9 | **9.5** (= / =)           | —   | HAC: **0713** (256 by its own script, ceiling 310), **0812**, **0746**, **0537**. COH: **0637**. |
| 3   | Complexity & control flow     | **9.5** (= / =)           | —   | **9.6** (= / =)           | —   | HAC: 22 `noqa` remain.                                                                           |
| 4   | Clean code & idiomatic Python | 8.9 (= / =)               | 0.6 | 9.4 (= / =)               | 0.1 | HAC: **0533**, **0223**. COH: `11` `sys.exit`.                                                   |
| 5   | Self-documenting code         | **9.8** (= / =)           | —   | **9.6** (= / =)           | —   | Both at bar.                                                                                     |
| 6   | Extensibility & seams         | 9.0 (= / =)               | 0.5 | 9.4 (= / =)               | 0.1 | HAC: **0270**, **0794**.                                                                         |
| 7   | Verification & determinism    | 9.4 (= / =)               | 0.1 | **9.5** (= / =)           | —   | HAC: **0759**, **0864**, **0883**.                                                               |
| 8   | Resilience & failure modes    | **9.6** (= / =)           | —   | **9.6** (= / =)           | —   | HAC: **0630**, **0829**, **0872** (fixes merged, not yet observed).                              |
| 9   | Security & guardrails         | **9.5** (+0.1 / +0.1)     | —   | **9.7** (+0.1 / +0.1)     | —   | Both: **0883** (queue required set untested; shared `macOS gate` context).                       |
| 10  | Observability & knowledge     | 8.8 (+0.1 / +0.1)         | 0.7 | 8.0 (= / =)               | 1.5 | **0636** (`1,176` / `312` pending), **0412**, **0867**.                                          |
| 11  | Self-improvement efficacy     | 9.4 (+0.1 / =)            | 0.1 | **9.5** (+0.1 / +0.1)     | —   | HAC: **0580** (CF-0179 repeat), **0775** (CF-0180 repeat), **0884** (CF-0178).                   |
| 12  | Loop efficiency & economics   | 7.5 (-0.3 / -0.3)         | 2.0 | 8.4 (-0.2 / -0.2)         | 1.1 | HAC: **0829**, **0630**, **0867**, **0872**, **0883**. COH: **0829** (macOS legs).               |
|     | **Mean (12 aspects)**         | **9.08** (= / -0.01)      |     | **9.32** (= / =)          |     | At or above 9.5: HAC 3, 5, 8, 9; COH 1, 2, 3, 5, 7, 8, 9, 11.                                    |

The scores for aspects 6, 8, 9, 10, 11 and 12 are the auditor's reading of the measured signals:

- **HAC 6 (=):** the new code reuses existing seams. The resolver and agent turns reuse the executor's worktree watch
  (`#733`/`#735`), `resolver_timing.py` is a small private module, and the queue allowance is one policy field in
  `ci_wait.py`. No new registry and no duplication.
- **HAC 7 (=):** `+82` tests, and Stage 3 measured tests on every window flow. `main` red from capacity is not a test
  failure. Flakiness is still `NOT_MEASURED` (`0759`).
- **HAC 8 (=):** six resilience PRs merged. But the window ran on engines without them: `14` `PENDING_CI` halts, and
  Coherence Stage 5 failed twice on macOS capacity cancels (`coh-workflows-run-on-merge-queue`, `51 min` lost). The
  score rises when the next window shows `0` such halts.
- **HAC/COH 9 (+0.1):** `main` now requires checks in both repositories (`0866`), and `0` guardrails were loosened
  without authority. `#721`/`#166` set `HOLON_ALLOW_MODULE_BUDGET_CHANGE=1` on `merge_group` only. Each has a `# why:`
  line: the queue admits only a PR whose own run passed the label-gated check, and the `main` push still enforces it.
  Not higher, because the rule is untested and shares a context name across two jobs (`0883`).
- **HAC 10 (+0.1):** review and resolver timings are now recorded (`#720`, `#724`). Pending fragments `+51` files
  (`0636`).
- **HAC 11 (+0.1 vs 12:42, = vs 14:37):** EV error `11.72 -> 11.535`. `0874` was found and fixed the same day, and
  `0871` shipped two of three slices. Against that, two ledger rules were broken again within hours (`CF-0179`,
  `CF-0180`). **COH 11 (+0.1):** five real open defects were added to the held-out set, and pass@1 moved
  `0.898 -> 0.907` with the open count held at the floor.
- **HAC 12 (-0.3):** Stage 4 median `1,195 -> 3,341 s`, Stage 3 median `678 -> 1,368 s`, tokens median
  `182,310 -> 219,077`, and `219 min` idle after repeat halts. Against that, Stage 5 median `655 -> 206 s`. **COH 12
  (-0.2):** Stage 4 on `#167` took `3,236 s` (macOS queued `3,004 s`), the Stage 5 capacity failures cost `51 min`, and
  tokens median `84,217 -> 107,878`.

HAC mean `109.0 / 12 = 9.083` (12:42: `109.0`; 14:37: `109.1`). COH `111.8 / 12 = 9.317` (= both).

---

## 3. Per-step timing (window flows; seconds unless stated)

17 merged HAC flows (count / median / longest):

| Step                            | Count / median / longest | Notes                                                                     |
| ------------------------------- | ------------------------ | ------------------------------------------------------------------------- |
| Pre-flight (first run)          | 17 / 21.0 / 130.3        | `preflight:base-ci` waited `110-112 s` on 3 launches at `14:32-14:34Z`    |
| `preflight:runner-image`        | 35 checks / 0.1 / 12.9   | `0` rebuilds, `0` waits, `0` refusals after `14:32:30Z`                   |
| S1 intent                       | 17 / 19.8 / 171.3        | `#722`: intent stage failed once, resumed after `8.5 min`                 |
| S2 plan (opus 5.5)              | 17 / 141.8 / 458.8       |                                                                           |
| S3 execute (incl. failed runs)  | 17 / 1,367.8 / 3,386.3   | was `677.7`; `#718` lost `2,897 s` (`CF-0175`)                            |
| S4 review (stage, all runs)     | 17 / 3,340.9 / 8,863.0   | was `1,195.1`; `14` `PENDING_CI` halts at `1,800 s` each                  |
| S4 first review iteration (min) | 17 / 7.6 / 12.2          | `16/17` approved `0/0/0` at iteration 1                                   |
| Idle after a Stage 4 halt (min) | 16 / 0.3 / 72.0          | first halt resumed in `0.2-0.9 min`; repeats `20.8-72.0` (`219.4` total)  |
| S5 calibrate                    | 17 / 205.5 / 2,762.4     | final-head CI `98-131 s`; `#716` capacity failure was counted last window |
| Flow end to merge (min)         | 17 / 152 / 391           | all 17 merged in one sweep, `20:47:55-20:53:51Z`                          |

4 Coherence flows (`3/4` approved at iteration 1): S3 `158-256 s`; S4 `929-3,236 s`; S5 `268-2,891 s`.
`coh-workflows-run-on-merge-queue` Stage 5 failed twice on `unit (macos-latest)` and `make (macos-latest)` capacity
cancels (`974 s`, `1,778 s`) before `#725` existed. Flow end to merge `71-297 min`.

Wall time in each stage, split by cause:

- **Working (agent turns):** S1-S3 and the review iterations. Stage 3 time doubled while about 9 window flows were in
  flight at `14:35-16:45Z` (`1,344-1,862 s`), against `729-804 s` with 4 or fewer at `18:20-20:24Z` (`0867`).
- **Waiting on CI:** `14 x 1,800 s` of Stage 4 budget on queued macOS legs. Settled waits were up to `1,423 s`.
- **Waiting on another flow:** `0`. Admission found no overlap.
- **Waiting on a human:** flow end to merge, median `152 min` (one sweep).
- **Idle:** `219 min` after repeat `PENDING_CI` halts. `#727` has been parked since `17:16Z`.

## 4. Churn against the two gates (pipeline passes, consensus passes)

- **Review iterations:** `17` merged HAC PRs needed `18` ensemble iterations. The one extra, on `#718`, came from a
  defect: nits plus a scope halt. Another `14` iterations were DiffGate-held, CI-only re-entries after `PENDING_CI`
  halts. All were churn: they re-entered only to wait for the same queued macOS legs.
- **CI:** `7` flows saw a macOS leg settle as `1 failed` (a capacity cancel) and then waited on a rerun. `main` ran `18`
  full push pipelines in `7 min` for trees whose PR heads had passed. Only the tip matters, and it is the one that
  stayed red.

## 5. Pipeline and coordination review (brief items)

- **`CF-0175` onwards:** six rows.
  - `CF-0175`/`CF-0180` (readiness-check): launched without the drafter's full suite, and without the wrapper's coverage
    check. `0775` is extended to run both in `launch_readiness`.
  - `CF-0176`/`CF-0179` (brief): main-CI preconditions the wrapper already handles. A repeat within 4 h; `0580` is
    extended and recommended next.
  - `CF-0177` (an unawaited wrapper launch): a single occurrence. The rule is followable, and no launch died the same
    way in the window.
  - `CF-0178` (shared-helper callers): new **0884**.
- **Runner-image wrapper step:** since `14:32:30Z` (`0449`'s `55.7 s` rebuild, counted last window), `35` checks across
  `20` window flows all matched (`0.1-12.9 s`). No launch rebuilt or waited. The two `11-13 s` checks were slow label
  reads under load.
- **Required checks / merge_group:**
  - `#721` and `#166` added `merge_group` triggers to every PR workflow.
  - `0866` created the required-checks rulesets at `20:55:48Z`, after the sweep, so no queue entry has yet waited on a
    check (`0` merge_group runs).
  - The required sets include every macOS leg and a duplicated `macOS gate` name (**0883**).
  - `0869` and `0870` are still `in-progress`, although their PRs merged; post-merge closes them.
- **`#713` merged before Stage 5:** not repeated. `#728` and `#729` (`0871`) merged. The draft-until-calibrated slice
  (`#727`) is parked on a scope halt (`CF-0178`).
- **macOS build cancelled before a runner on `main`:** it recurred. HAC `024f1f52` (twice) and `ba1733ec`, and Coherence
  `31bdab10`. `0872` is extended with the sweep load.

## 6. Remediation matrix

| Rank | Bean     | Kind           | Change                                                                                                                                   | Expected gain                           |
| ---- | -------- | -------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------- |
| 1    | **0883** | **new** (high) | Exercise one merge_group entry before the next sweep; unique gate names; capacity-cancel rerun or gate in the queue                      | Sweep not ejected by capacity           |
| 2    | **0829** | extended       | macOS legs once per change (queue or calibrated head), not on every PR head; check the Stage 5 merged-head gate gets the queue allowance | `14` halts / `~7 h` of budget waits     |
| 3    | **0872** | extended       | Cancel superseded main-push runs, or skip push runs the queue already tested; rerun no-runner cancels                                    | Red `main`, `54` macOS jobs per sweep   |
| 4    | **0580** | extended       | Brief preconditions derived from the wrapper (`CF-0179` repeats `CF-0176`)                                                               | Driver runs and slot time               |
| 5    | **0775** | extended       | `launch_readiness` runs `coverage_refusal` and requires a full-suite verdict (`CF-0180`, `CF-0175`)                                      | Refused launches, `~90 min` on `#718`   |
| 6    | **0884** | **new**        | `launch_readiness` lists callers of a changed helper outside the touch set (`CF-0178`)                                                   | `~55 min` + a re-cut (`#727`)           |
| 7    | **0630** | extended       | A `PENDING_CI`-only halt is waited through or auto-resumed by the engine                                                                 | `219 min` idle                          |
| 8    | **0867** | extended       | Stage 3 contention data; decide a heavy-stage cap after `#734`                                                                           | Up to `~15 min` per flow at 8 in flight |

## 7. Examined and Found in Order

- All 22 merged PRs carry their calibration in the PR diff, and no PR merged while its flow was still running.
- `0696` holds: `0` stale-image refusals in the window.
- `#721`/`#166` (guardrail touches) relax only the trailer check (reports success on `merge_group`; the PR's own commits
  were checked on the PR) and the budget label (granted on `merge_group`; the `main` push still enforces it). Both carry
  `# why:` lines.
- Coherence held-out: `49/54`, open `5` at floor `5` (`0847`), not saturated.
- Shallow wrappers by the target's script: `256` (=), ratio down to `5.44%` as functions grew.
- `#734` (Stage 3 test time logged) is running. Its Stage 5 was refused at `21:28Z` on pending merged-head CI after the
  sweep, and it resumed at `21:39Z`. Not touched.

## 8. Held-Out pass@1 History (latest snapshots)

| Audit (UTC)          | Repo                | pass@1 | Passed / Total | Plot (0 to 1)          |
| -------------------- | ------------------- | -----: | -------------: | ---------------------- |
| 2026-12-09T12:42:32Z | holon-agentic-coder |  0.837 |          41/49 | `#################...` |
| 2026-12-09T12:42:32Z | holon-coherence     |  0.898 |          44/49 | `##################..` |
| 2026-12-09T14:37:43Z | holon-agentic-coder |  0.837 |          41/49 | `#################...` |
| 2026-12-09T14:37:43Z | holon-coherence     |  0.898 |          44/49 | `##################..` |
| 2026-12-09T21:53:21Z | holon-agentic-coder |  0.837 |          41/49 | `#################...` |
| 2026-12-09T21:53:21Z | holon-coherence     |  0.907 |          49/54 | `##################..` |

The full series is in the JSON snapshots (`todo/ecosystem-audit-report-*.json`).
